# Заново создаёт канал еженедельного отчёта администрации и вебхук для плагина VertexStaffReport.
# Канал видят только Создатель, Совладелец, Главный админ и Куратор. Ссылка вебхука печатается ТОЛЬКО здесь, в консоли.
import json, os, re, sys, urllib.request
GUILD = "1485717760544870484"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
TOP = ["1485727606861988000", "1561367338085912597", "1485727212920635512", "1577241757052047400"]
VIEW, SEND, HIST, EMBED, ATTACH, WEBHOOKS = 1024, 2048, 65536, 16384, 32768, 536870912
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
T = token()
def req(method, path, body=None):
    r = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (rep, 1.0)"})
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
me = req("GET", "/users/@me")["id"]
chans = req("GET", f"/guilds/{GUILD}/channels")
ch = next((c for c in chans if c["type"] == 0 and "отчёт-администрации" in c["name"]), None)
if not ch:
    ins = next((c for c in chans if c["type"] == 0 and "инструктаж" in c["name"]), None)
    ow = [{"id": GUILD, "type": 0, "allow": "0", "deny": str(VIEW)}, {"id": me, "type": 1, "allow": str(VIEW | SEND | HIST | EMBED | ATTACH | WEBHOOKS), "deny": "0"}]
    ow += [{"id": r, "type": 0, "allow": str(VIEW | HIST), "deny": str(SEND)} for r in TOP]
    ch = req("POST", f"/guilds/{GUILD}/channels", {"name": "⟨📊⟩-отчёт-администрации", "type": 0, "parent_id": ins.get("parent_id") if ins else None,
        "permission_overwrites": ow, "topic": "Еженедельный отчёт о работе администрации: воскресенье 20:00 МСК"})
    print("Создан канал:", ch["name"], ch["id"])
else:
    print("Канал уже есть:", ch["name"], ch["id"])
wh = next((w for w in req("GET", f"/channels/{ch['id']}/webhooks") or [] if w.get("name") == "Vertex — отчёт администрации"), None)
if not wh: wh = req("POST", f"/channels/{ch['id']}/webhooks", {"name": "Vertex — отчёт администрации"})
print("\nВставь эту ссылку в plugins/VertexStaffReport/config.yml в строку webhook-url (никому не показывай):")
print(f"https://discord.com/api/webhooks/{wh['id']}/{wh['token']}")
print("\nПотом в консоли сервера: vreport reload, затем vreport test")
