# Готовый config.yml для DiscordSRV под Discord Vertex SMP. Бот кладёт файл в закрытый канал «консоль». Токена в файле нет.
import json, os, re, sys, time, uuid, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot")
TPL = "https://raw.githubusercontent.com/DiscordSRV/DiscordSRV/master/src/main/resources/config/ru.yml"
def token():
    for k in ("DISCORD_TOKEN", "BOT_TOKEN", "TOKEN"):
        if os.environ.get(k): return os.environ[k]
    pat = re.compile(r"^[\w-]{20,}\.[\w-]{5,}\.[\w-]{20,}$")
    for fn in (".env", "config.json"):
        p = os.path.join(BASE, fn)
        if os.path.exists(p):
            for m in re.finditer(r"([A-Za-z0-9_\-\.]{50,})", open(p, encoding="utf-8").read()):
                if pat.match(m.group(1)): return m.group(1)
    sys.exit("token not found")
def req(method, path, body=None):
    for _ in range(6):
        r = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (dsrvconf, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
CMDS = ["ban", "tempban", "unban", "pardon", "mute", "tempmute", "unmute", "kick", "list"]      # только это работает из Discord
def fill(t, con, chat):
    for k, v in {"BotToken": '"СЮДА_ТОКЕН_БОТА_VertexCMD"', "Channels": '{"global": "%s"}' % (chat or "000000000000000000"), "DiscordConsoleChannelId": f'"{con}"',
                 "DiscordInviteLink": '"https://discord.gg/5NVH8aqZG"', "DiscordGameStatus": '["playing vertex-smp.ru"]',
                 "DiscordConsoleChannelBlacklistActsAsWhitelist": "true", "DiscordConsoleChannelBlacklistedCommands": json.dumps(CMDS), "MinecraftDiscordAccountLinkedRoleNameToAddUserTo": '""'}.items():
        t, n = re.subn(rf"^{k}:.*$", lambda m: f"{k}: {v}", t, flags=re.M)
        if n != 1: sys.exit(f"В шаблоне DiscordSRV не нашёл строку {k}, файл не сделал")
    return t
def main():
    ch = req("GET", f"/guilds/{GUILD}/channels"); con = next((c for c in ch if c["type"] == 0 and re.sub(r"^\W+", "", c["name"]) == "консоль"), None)
    if not con: sys.exit("Нет канала «консоль». Сначала запусти privchan")
    chat = next((c for c in ch if c["type"] == 0 and re.search(r"игровой-чат|чат-игры|minecraft-чат|чат-сервера", c["name"], re.I)), None)
    text = fill(urllib.request.urlopen(TPL).read().decode(), con["id"], chat and chat["id"]); b = "x" + uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n" + json.dumps({"content": "Готовый config.yml для DiscordSRV. Осталось вписать токен бота."}) +
            f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"config.yml\"\r\nContent-Type: text/yaml\r\n\r\n" + text + f"\r\n--{b}--\r\n").encode()
    urllib.request.urlopen(urllib.request.Request(f"{API}/channels/{con['id']}/messages", body, {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (dsrvconf, 1.0)", "Content-Type": f"multipart/form-data; boundary={b}"})).close()
    see = {"allow": str(1 << 10 | 1 << 11 | 1 << 16), "deny": "0"}      # писать могут только Mambyx и Создатель
    for i, t in (("1198252682385838220", 1), ("1485727606861988000", 0)): req("PUT", f"/channels/{con['id']}/permissions/{i}", {"type": t, **see})
    print("Консоль:", con["name"], con["id"]); print("Чат игры:", f"{chat['name']} {chat['id']}" if chat else "канала нет, пересылка чата выключена")
    print("Команды из Discord:", ", ".join(CMDS)); print("ГОТОВО: config.yml лежит в канале", con["name"])
main()
