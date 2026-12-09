package dev.vertex.mapguard;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer;
import org.bukkit.Bukkit;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabCompleter;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerChangedWorldEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerRegisterChannelEvent;
import org.bukkit.event.player.PlayerRespawnEvent;
import org.bukkit.event.server.PluginEnableEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;

import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;

/**
 * VertexMapGuard — запрет мини-карт и карт мира на Vertex SMP.
 *
 * Как работает:
 * 1. Каждому игроку при входе (и при смене мира) невидимо отправляются официальные сигналы модов:
 *    коды Xaero (выключить мини-карту + честный режим) и настройки VoxelMap по его каналу voxelmap:settings.
 * 2. Через ~40 тиков после входа (и после каждой регистрации каналов) проверяется список plugin channels
 *    игрока. Если найдено пространство имён запрещённого мода, который нельзя выключить сигналом, —
 *    игрок кикается (action: kick) или только получает сигналы (action: disable-only).
 * 3. Lunar Client (через плагин Apollo) и Feather (через Feather Server API) — встроенная мини-карта
 *    выключается через их API, если такой плагин стоит на сервере. Иначе этот шаг пропускается.
 */
public final class VertexMapGuard extends JavaPlugin implements Listener, TabCompleter {

    /** Официальные коды Xaero (проверены в байткоде Xaero's Minimap 26.6.2 и World Map 1.47.2 для 1.21.11). */
    static final String XAERO_FAIR = "§f§a§i§r§x§a§e§r§o";        // честный режим: без пещер и радара (мини-карта и карта мира)
    static final String XAERO_NO_MINIMAP = "§n§o§m§i§n§i§m§a§p";  // полностью скрыть мини-карту Xaero
    static final String VOXELMAP_CHANNEL = "voxelmap:settings";     // серверные настройки VoxelMap (VoxelMap Updated 1.17+)

    record ModRule(String namespace, String name, String disable) { }

    private final Map<String, ModRule> rules = new LinkedHashMap<>();
    private final Map<UUID, BukkitTask> pending = new HashMap<>();
    private final Set<UUID> kicked = new HashSet<>();
    private final Map<UUID, Set<String>> reported = new HashMap<>();
    private boolean debug;
    private Integrations integrations;
    private static final DateTimeFormatter TS = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");

    @Override
    public void onEnable() {
        saveDefaultConfig();
        loadRules();
        getServer().getMessenger().registerOutgoingPluginChannel(this, VOXELMAP_CHANNEL);
        getServer().getPluginManager().registerEvents(this, this);
        var cmd = getCommand("mapguard");
        if (cmd != null) { cmd.setExecutor(this); cmd.setTabCompleter(this); }
        integrations = new Integrations(this);
        // Apollo/Feather могут включиться позже нас — пробуем через тик и при включении любого плагина
        Bukkit.getScheduler().runTask(this, integrations::setup);
        getLogger().info("VertexMapGuard включён. Режим: " + action() + ", правил: " + rules.size());
    }

    @Override
    public void onDisable() {
        pending.values().forEach(BukkitTask::cancel);
        pending.clear();
    }

    // ------------------------------------------------------------------ настройки

    void loadRules() {
        reloadConfig();
        rules.clear();
        ConfigurationSection mods = getConfig().getConfigurationSection("mods");
        if (mods != null) {
            for (String ns : mods.getKeys(false)) {
                ConfigurationSection m = mods.getConfigurationSection(ns);
                if (m == null) continue;
                rules.put(ns.toLowerCase(Locale.ROOT), new ModRule(ns.toLowerCase(Locale.ROOT),
                        m.getString("name", ns), m.getString("disable", "none").toLowerCase(Locale.ROOT)));
            }
        }
        debug = getConfig().getBoolean("debug", false);
    }

    String action() { return getConfig().getString("action", "kick").toLowerCase(Locale.ROOT); }

    // ------------------------------------------------------------------ события

    @EventHandler(priority = EventPriority.MONITOR)
    public void onJoin(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        // сигналы — сразу и ещё раз чуть позже (клиент мог ещё не догрузить мир)
        Bukkit.getScheduler().runTaskLater(this, () -> sendSignals(p, false), 10L);
        schedule(p, "вход");
        integrations.onJoin(p);
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void onRegister(PlayerRegisterChannelEvent e) {
        // событие может прийти и до, и после PlayerJoinEvent — проверка всё равно одна (дебаунс)
        schedule(e.getPlayer(), "канал " + e.getChannel());
    }

    @EventHandler
    public void onWorld(PlayerChangedWorldEvent e) {
        Bukkit.getScheduler().runTaskLater(this, () -> sendSignals(e.getPlayer(), false), 5L);
    }

    @EventHandler
    public void onRespawn(PlayerRespawnEvent e) {
        Bukkit.getScheduler().runTaskLater(this, () -> sendSignals(e.getPlayer(), false), 5L);
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        UUID id = e.getPlayer().getUniqueId();
        BukkitTask t = pending.remove(id);
        if (t != null) t.cancel();
        kicked.remove(id);
        reported.remove(id);
    }

    @EventHandler
    public void onPluginEnable(PluginEnableEvent e) {
        String n = e.getPlugin().getName().toLowerCase(Locale.ROOT);
        if (n.contains("apollo") || n.contains("feather")) Bukkit.getScheduler().runTask(this, integrations::setup);
    }

    private void schedule(Player p, String reason) {
        UUID id = p.getUniqueId();
        BukkitTask old = pending.remove(id);
        if (old != null) old.cancel();
        long delay = Math.max(1, getConfig().getLong("check-delay-ticks", 40));
        pending.put(id, Bukkit.getScheduler().runTaskLater(this, () -> {
            pending.remove(id);
            if (p.isOnline()) check(p);
        }, delay));
    }

    // ------------------------------------------------------------------ проверка

    /** Какие запрещённые моды видны по каналам игрока: имя мода -> найденные каналы. */
    Map<ModRule, List<String>> detect(Player p) {
        Map<ModRule, List<String>> found = new LinkedHashMap<>();
        for (String ch : p.getListeningPluginChannels()) {
            String ns = ch.contains(":") ? ch.substring(0, ch.indexOf(':')) : ch;
            ModRule r = rules.get(ns.toLowerCase(Locale.ROOT));
            if (r != null) found.computeIfAbsent(r, k -> new ArrayList<>()).add(ch);
        }
        return found;
    }

    void check(Player p) {
        if (debug) {
            getLogger().info("[debug] " + p.getName() + " brand=" + p.getClientBrandName()
                    + " каналы=" + new TreeSet<>(p.getListeningPluginChannels()));
        }
        if (kicked.contains(p.getUniqueId())) return;
        Map<ModRule, List<String>> found = detect(p);
        if (found.isEmpty()) return;

        // сигналы отключения — даже тем, кого потом кикнем (на случай disable-only или обхода)
        sendSignals(p, true);

        Set<String> already = reported.computeIfAbsent(p.getUniqueId(), k -> new HashSet<>());
        boolean bypass = p.hasPermission("vertex.mapguard.bypass");
        boolean kickMode = action().equals("kick");
        List<String> cannotDisable = new ArrayList<>();
        for (Map.Entry<ModRule, List<String>> en : found.entrySet()) {
            ModRule r = en.getKey();
            boolean disablable = !r.disable().equals("none");
            if (!disablable) cannotDisable.add(r.name());
            if (already.add(r.namespace())) {
                String what;
                if (bypass) what = "обход (vertex.mapguard.bypass), ничего не сделано";
                else if (disablable) what = "выключено сигналом (" + r.disable() + ")";
                else what = kickMode ? "нельзя выключить — кик" : "нельзя выключить сигналом, режим disable-only — пропущен";
                log(p, r.name() + " " + en.getValue(), what);
            }
        }
        if (bypass || !kickMode || cannotDisable.isEmpty()) return;

        kicked.add(p.getUniqueId());
        String mods = String.join(", ", cannotDisable);
        String msg = getConfig().getString("kick-message",
                "&cМини-карты запрещены на Vertex SMP (правило 5.6).\n&fУдалите мод &e{mod} &fи зайдите снова.");
        Component reason = LegacyComponentSerializer.legacyAmpersand().deserialize(msg.replace("{mod}", mods));
        p.kick(reason);
    }

    // ------------------------------------------------------------------ сигналы модам

    /** Невидимые сигналы Xaero (через строку действий) и настройки VoxelMap. */
    void sendSignals(Player p, boolean force) {
        if (!p.isOnline() || p.hasPermission("vertex.mapguard.bypass")) return;
        var cfg = getConfig();
        if (force || cfg.getBoolean("signals.xaero-to-everyone", true)) {
            String codes = "";
            if (cfg.getBoolean("signals.xaero-fair-play", true)) codes += XAERO_FAIR;
            if (cfg.getBoolean("signals.xaero-hide-minimap", true)) codes += XAERO_NO_MINIMAP;
            // Xaero читает системные сообщения, включая строку над хотбаром — в чате ничего не появляется
            if (!codes.isEmpty()) p.sendActionBar(Component.text(codes));
        }
        if (cfg.getBoolean("signals.voxelmap", true) && p.getListeningPluginChannels().contains(VOXELMAP_CHANNEL)) {
            p.sendPluginMessage(this, VOXELMAP_CHANNEL, voxelmapPayload());
        }
    }

    /** Формат пакета voxelmap:settings: байт 0, затем строка (VarInt длина + UTF-8) с JSON настроек. */
    static byte[] voxelmapPayload() {
        String json = "{\"minimapAllowed\":false,\"worldmapAllowed\":false,\"radarAllowed\":false,"
                + "\"radarMobsAllowed\":false,\"radarPlayersAllowed\":false,\"cavesAllowed\":false,"
                + "\"caveViewAllowed\":false,\"map3dAllowed\":false}";
        byte[] s = json.getBytes(StandardCharsets.UTF_8);
        java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream(s.length + 6);
        out.write(0);
        int v = s.length;
        while ((v & ~0x7F) != 0) { out.write((v & 0x7F) | 0x80); v >>>= 7; }
        out.write(v);
        out.writeBytes(s);
        return out.toByteArray();
    }

    // ------------------------------------------------------------------ лог

    void log(Player p, String found, String action) {
        String line = "[" + LocalDateTime.now().format(TS) + "] " + p.getName() + " — найдено: " + found + " — " + action;
        if (getConfig().getBoolean("log.console", true)) getLogger().info(line);
        if (getConfig().getBoolean("log.file", true)) {
            File f = new File(getDataFolder(), "log.txt");
            try (PrintWriter w = new PrintWriter(new FileWriter(f, StandardCharsets.UTF_8, true))) {
                w.println(line);
            } catch (IOException ex) {
                getLogger().warning("Не удалось записать log.txt: " + ex.getMessage());
            }
        }
    }

    // ------------------------------------------------------------------ команды

    @Override
    public boolean onCommand(CommandSender s, Command c, String label, String[] a) {
        if (a.length == 0) { help(s); return true; }
        switch (a[0].toLowerCase(Locale.ROOT)) {
            case "reload" -> {
                loadRules();
                integrations.setup();
                s.sendMessage(Component.text("VertexMapGuard: конфиг перезагружен. Режим: " + action() + ", правил: " + rules.size(), NamedTextColor.GREEN));
            }
            case "check" -> {
                if (a.length < 2) { s.sendMessage(Component.text("/mapguard check <ник>", NamedTextColor.YELLOW)); return true; }
                Player p = Bukkit.getPlayerExact(a[1]);
                if (p == null) { s.sendMessage(Component.text("Игрок не в сети.", NamedTextColor.RED)); return true; }
                s.sendMessage(Component.text("— " + p.getName() + " —", NamedTextColor.GOLD));
                s.sendMessage(Component.text("Клиент (brand): " + p.getClientBrandName(), NamedTextColor.WHITE));
                Set<String> chans = new TreeSet<>(p.getListeningPluginChannels());
                s.sendMessage(Component.text("Каналы (" + chans.size() + "): " + (chans.isEmpty() ? "нет" : String.join(", ", chans)), NamedTextColor.GRAY));
                Map<ModRule, List<String>> f = detect(p);
                if (f.isEmpty()) s.sendMessage(Component.text("Запрещённых карт не найдено.", NamedTextColor.GREEN));
                else f.forEach((r, ch) -> s.sendMessage(Component.text("Найдено: " + r.name() + " " + ch
                        + (r.disable().equals("none") ? " — выключить нельзя" : " — выключается сигналом"), NamedTextColor.RED)));
                s.sendMessage(Component.text("Обход: " + (p.hasPermission("vertex.mapguard.bypass") ? "да" : "нет")
                        + " | Lunar Apollo: " + integrations.apolloStatus() + " | Feather API: " + integrations.featherStatus(), NamedTextColor.DARK_GRAY));
            }
            case "debug" -> {
                if (a.length < 2 || !(a[1].equalsIgnoreCase("on") || a[1].equalsIgnoreCase("off"))) {
                    s.sendMessage(Component.text("/mapguard debug on|off", NamedTextColor.YELLOW));
                    return true;
                }
                debug = a[1].equalsIgnoreCase("on");
                getConfig().set("debug", debug);
                saveConfig();
                s.sendMessage(Component.text("Отладка " + (debug ? "включена: в консоль пишутся каналы каждого входящего игрока." : "выключена."), NamedTextColor.GREEN));
            }
            default -> help(s);
        }
        return true;
    }

    private void help(CommandSender s) {
        s.sendMessage(Component.text("VertexMapGuard: /mapguard reload | check <ник> | debug on|off", NamedTextColor.GOLD));
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command c, String l, String[] a) {
        if (a.length == 1) return filter(List.of("reload", "check", "debug"), a[0]);
        if (a.length == 2 && a[0].equalsIgnoreCase("check"))
            return filter(Bukkit.getOnlinePlayers().stream().map(Player::getName).toList(), a[1]);
        if (a.length == 2 && a[0].equalsIgnoreCase("debug")) return filter(List.of("on", "off"), a[1]);
        return List.of();
    }

    private static List<String> filter(List<String> l, String p) {
        return l.stream().filter(x -> x.toLowerCase(Locale.ROOT).startsWith(p.toLowerCase(Locale.ROOT))).toList();
    }
}
