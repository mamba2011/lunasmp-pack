# Свой «Xenon»: резервная копия Discord-сервера Vertex.
# srvbackup        — сделать копию сейчас (роли, каналы, права, настройки, эмодзи, AutoMod, сообщения инфо-каналов)
# srvbackup list   — список копий
# srvbackup cron   — включить автокопию каждый день в 04:17 (по времени сервера), хранится 30 последних
import json, os, re, subprocess, sys, time, uuid, urllib.request, urllib.error, glob, shutil
BASE = os.path.expanduser("~/apps/lunasmp-bot"); DIR = os.path.join(BASE, "backups")
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; LOGS = "1577076307009863782"; KEEP = 30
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
TOK = token(); UA = "VertexBot (backup, 1.0)"
def req(path):
    for _ in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, headers={"Authorization": "Bot " + TOK, "User-Agent": UA})) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            if e.code in (403, 404): return None
            raise
os.makedirs(DIR, exist_ok=True)
a = sys.argv[1:]
if a and a[0] == "list":
    fs = sorted(glob.glob(os.path.join(DIR, "backup-*.json")))
    for f in fs: print(f"  {os.path.basename(f)}  {os.path.getsize(f)//1024} КБ")
    print("Всего:", len(fs)); sys.exit()
if a and a[0] == "cron":
    me = os.path.join(BASE, "srvbackup.py"); shutil.copy(os.path.abspath(sys.argv[0]), me)
    line = f"17 4 * * * cd {BASE} && /usr/bin/python3 {me} quiet >> {DIR}/cron.log 2>&1"
    cur = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
    cur = "\n".join(l for l in cur.splitlines() if "srvbackup.py" not in l)
    subprocess.run(["crontab", "-"], input=(cur + "\n" + line + "\n").lstrip(), text=True, check=True)
    print("Автокопия включена: каждый день в 04:17 (время сервера). Хранятся последние", KEEP); sys.exit()

QUIET = "quiet" in a
g = req(f"/guilds/{GUILD}?with_counts=true")
roles = req(f"/guilds/{GUILD}/roles")
chans = req(f"/guilds/{GUILD}/channels")
VIEW, SEND = 1 << 10, 1 << 11
def readonly(c):
    for o in c.get("permission_overwrites", []):
        if o["id"] == GUILD and (int(o["deny"]) & SEND): return True
    return False
msgs = {}
for c in chans:
    if c["type"] in (0, 5) and (readonly(c) or c["type"] == 5) and not c["name"].startswith(("ticket-", "closed-")):
        ms = req(f"/channels/{c['id']}/messages?limit=100") or []
        keep = []
        for m in reversed(ms):
            keep.append({"author": m["author"].get("global_name") or m["author"]["username"],
                         "avatar": (f"https://cdn.discordapp.com/avatars/{m['author']['id']}/{m['author']['avatar']}.png" if m["author"].get("avatar") else None),
                         "content": m.get("content"), "embeds": m.get("embeds"), "components": m.get("components"),
                         "attachments": [x["url"] for x in m.get("attachments", [])], "pinned": m.get("pinned"), "ts": m["timestamp"]})
        if keep: msgs[c["id"]] = keep
data = {"version": 1, "created": time.strftime("%Y-%m-%d %H:%M:%S"), "guild": {k: g.get(k) for k in (
            "id", "name", "description", "icon", "banner", "splash", "verification_level", "default_message_notifications",
            "explicit_content_filter", "afk_channel_id", "afk_timeout", "system_channel_id", "system_channel_flags",
            "rules_channel_id", "public_updates_channel_id", "preferred_locale", "features", "premium_tier",
            "approximate_member_count")},
        "roles": roles, "channels": chans, "messages": msgs,
        "emojis": req(f"/guilds/{GUILD}/emojis"), "stickers": req(f"/guilds/{GUILD}/stickers"),
        "automod": req(f"/guilds/{GUILD}/auto-moderation/rules"), "onboarding": req(f"/guilds/{GUILD}/onboarding"),
        "welcome": req(f"/guilds/{GUILD}/welcome-screen")}
fn = os.path.join(DIR, "backup-" + time.strftime("%Y%m%d-%H%M") + ".json")
txt = json.dumps(data, ensure_ascii=False)
open(fn, "w", encoding="utf-8").write(txt)
for old in sorted(glob.glob(os.path.join(DIR, "backup-*.json")))[:-KEEP]: os.remove(old)
summary = (f"Копия сервера: ролей {len(roles)}, каналов {len(chans)}, каналов с сохранёнными сообщениями {len(msgs)}, "
           f"эмодзи {len(data['emojis'] or [])}, правил AutoMod {len(data['automod'] or [])} · {len(txt)//1024} КБ")
print(summary); print("Файл:", fn)
if not QUIET:
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n"
            + json.dumps({"content": "**Резервная копия сервера** · " + summary}) +
            f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"{os.path.basename(fn)}\"\r\nContent-Type: application/json\r\n\r\n").encode() \
           + txt.encode() + f"\r\n--{b}--\r\n".encode()
    try:
        urllib.request.urlopen(urllib.request.Request(API + f"/channels/{LOGS}/messages", method="POST", data=body,
            headers={"Authorization": "Bot " + TOK, "User-Agent": UA, "Content-Type": "multipart/form-data; boundary=" + b})).read()
        print("Копия отправлена файлом в logs-bota")
    except Exception as e: print("в Discord не отправил:", e)
