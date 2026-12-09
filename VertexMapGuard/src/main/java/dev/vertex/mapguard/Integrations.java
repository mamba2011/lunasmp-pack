package dev.vertex.mapguard;

import org.bukkit.Bukkit;
import org.bukkit.entity.Player;

import java.lang.reflect.Constructor;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

/**
 * Необязательные интеграции с API клиентов. Работают через рефлексию, поэтому плагину не нужны
 * их библиотеки: если Apollo / Feather Server API нет на сервере, шаг просто пропускается.
 *
 * Lunar Client — плагин Apollo-Bukkit: глобально выставляем ModMinimap.ENABLED = false
 *   (com.lunarclient.apollo.mods.impl.ModMinimap, ModSettingModule.getOptions().set(option, value)).
 * Feather — Feather Server API: при входе блокируем моды из списка feather.block-mods
 *   (FeatherAPI.getPlayerService().getPlayer(uuid).blockMods(Collection<FeatherMod>)).
 */
final class Integrations {
    private final VertexMapGuard plugin;
    private String apollo = "нет плагина";
    private String feather = "нет плагина";
    private boolean featherReady = false;
    private final java.util.Set<java.util.UUID> featherDone = new java.util.HashSet<>();

    Integrations(VertexMapGuard plugin) { this.plugin = plugin; }

    String apolloStatus() { return apollo; }
    String featherStatus() { return feather; }

    void setup() {
        setupApollo();
        setupFeather();
    }

    private void setupApollo() {
        if (!plugin.getConfig().getBoolean("lunar.disable-minimap", true)) { apollo = "выключено в конфиге"; return; }
        try {
            Class<?> apolloCls = Class.forName("com.lunarclient.apollo.Apollo");
            Class<?> moduleCls = Class.forName("com.lunarclient.apollo.module.modsetting.ModSettingModule");
            Class<?> minimapCls = Class.forName("com.lunarclient.apollo.mods.impl.ModMinimap");
            Class<?> optionCls = Class.forName("com.lunarclient.apollo.option.Option");
            Object manager = apolloCls.getMethod("getModuleManager").invoke(null);
            Object module = Class.forName("com.lunarclient.apollo.module.ApolloModuleManager").getMethod("getModule", Class.class).invoke(manager, moduleCls);
            Object options = Class.forName("com.lunarclient.apollo.module.ApolloModule").getMethod("getOptions").invoke(module);
            Object enabled = minimapCls.getField("ENABLED").get(null);
            Method set = Class.forName("com.lunarclient.apollo.option.Options").getMethod("set", optionCls, Object.class);
            set.invoke(options, enabled, Boolean.FALSE);
            apollo = "мини-карта Lunar выключена";
            plugin.getLogger().info("Lunar Apollo найден: встроенная мини-карта Lunar Client выключена для всех.");
        } catch (ClassNotFoundException e) {
            apollo = "нет плагина";
        } catch (Throwable t) {
            apollo = "ошибка: " + t.getClass().getSimpleName();
            plugin.getLogger().warning("Не удалось выключить мини-карту Lunar через Apollo: " + t);
        }
    }

    private void setupFeather() {
        try {
            Class.forName("net.digitalingot.feather.serverapi.api.FeatherAPI");
            featherReady = true;
            feather = "моды блокируются: " + plugin.getConfig().getStringList("feather.block-mods");
        } catch (ClassNotFoundException e) {
            featherReady = false;
            feather = "нет плагина";
        }
    }

    /** Feather: при входе блокируем моды. Feather-клиент «здоровается» не сразу — пробуем несколько раз. */
    void onJoin(Player p) {
        if (!featherReady || p.hasPermission("vertex.mapguard.bypass")) return;
        List<String> mods = plugin.getConfig().getStringList("feather.block-mods");
        if (mods.isEmpty()) return;
        for (long delay : new long[]{40L, 100L, 200L}) {
            Bukkit.getScheduler().runTaskLater(plugin, () -> featherBlock(p, mods), delay);
        }
    }

    private void featherBlock(Player p, List<String> mods) {
        if (!p.isOnline()) return;
        try {
            Class<?> api = Class.forName("net.digitalingot.feather.serverapi.api.FeatherAPI");
            Object service = api.getMethod("getPlayerService").invoke(null);
            Object fp = service.getClass().getMethod("getPlayer", java.util.UUID.class).invoke(service, p.getUniqueId());
            if (fp == null) return; // не Feather-клиент (или ещё не поздоровался)
            Class<?> modCls = Class.forName("net.digitalingot.feather.serverapi.api.model.FeatherMod");
            Constructor<?> ctor = modCls.getConstructor(String.class);
            Collection<Object> list = new ArrayList<>();
            for (String m : mods) list.add(ctor.newInstance(m));
            Method block = Class.forName("net.digitalingot.feather.serverapi.api.player.FeatherPlayer")
                    .getMethod("blockMods", Collection.class);
            block.invoke(fp, list);
            if (featherDone.add(p.getUniqueId())) plugin.log(p, "Feather Client", "заблокированы моды Feather " + mods);
        } catch (Throwable t) {
            plugin.getLogger().warning("Feather API: не удалось заблокировать моды для " + p.getName() + ": " + t);
        }
    }
}
