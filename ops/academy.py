import json, os, re, sys, urllib.request, urllib.error
GUILD = "1485717760544870484"; MOD = "1504525453208060015"; CURATOR = "1577241757052047400"
BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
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
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (acad, 1.0)",
                 "X-Audit-Log-Reason": "Academy setup"})
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
cfg = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
# видят раздел только: Академик + Создатель, Совладелец, Главный админ, Куратор (обычные админы и модераторы — нет)
senior = {"1485727606861988000", "1561367338085912597", "1485727212920635512", CURATOR}
_dep = next((r for r in req("GET", f"/guilds/{GUILD}/roles") if r["name"].lower() in ("зам. куратора", "заместитель руководителя администрации")), None)
if _dep: senior.add(_dep["id"])
VIEW, SEND, HIST, EMBED, ATTACH, MANAGE, MENTION, REACT = 1024, 2048, 65536, 16384, 32768, 8192, 131072, 64
THREADS = 34359738368 | 68719476736 | 274877906944
CONNECT, SPEAK, VAD, STREAM, MOVE, MUTE, DEAF, PRIO = 1048576, 2097152, 33554432, 512, 16777216, 4194304, 8388608, 256
TXT_FULL = VIEW | SEND | HIST | EMBED | ATTACH | MANAGE | MENTION | REACT | THREADS
VOICE_BASE = VIEW | CONNECT | SPEAK | VAD | STREAM | SEND | HIST
VOICE_FULL = VOICE_BASE | MOVE | MUTE | DEAF | PRIO | MANAGE
me = req("GET", "/users/@me")["id"]

roles = req("GET", f"/guilds/{GUILD}/roles")
acad = next((r for r in roles if r["name"].lower() in ("академик", "академия")), None)
if not acad:
    acad = req("POST", f"/guilds/{GUILD}/roles", {"name": "Академик", "color": 0x9B87F5, "hoist": False, "mentionable": True, "permissions": "0"})
    print("ROLE created: Академик", acad["id"])
else:
    if acad["name"] != "Академик":
        req("PATCH", f"/guilds/{GUILD}/roles/{acad['id']}", {"name": "Академик"})
    print("ROLE ready: Академик", acad["id"])
A = acad["id"]
mod = next((r for r in roles if r["id"] == MOD), None)
if mod:
    try:
        req("PATCH", f"/guilds/{GUILD}/roles", [{"id": A, "position": max(1, mod["position"])}])
        print("role placed right under Модератор")
    except urllib.error.HTTPError as e:
        print("role position not changed (bot role is lower):", e.code)

def ow(acad_allow, acad_deny, full):
    o = [{"id": GUILD, "type": 0, "allow": "0", "deny": str(VIEW)},
         {"id": me, "type": 1, "allow": str(full), "deny": "0"},
         {"id": A, "type": 0, "allow": str(acad_allow), "deny": str(acad_deny)}]
    o += [{"id": r, "type": 0, "allow": str(full), "deny": "0"} for r in senior]
    return o

chans = req("GET", f"/guilds/{GUILD}/channels")
cat = next((c for c in chans if c["type"] == 4 and "академ" in c["name"].lower()), None)
if not cat:
    cat = req("POST", f"/guilds/{GUILD}/channels", {"name": "|| - Академия - ||", "type": 4,
        "permission_overwrites": ow(VIEW | HIST | CONNECT, 0, TXT_FULL | VOICE_FULL)})
    print("CATEGORY created:", cat["name"], cat["id"])
else:
    req("PATCH", f"/channels/{cat['id']}", {"permission_overwrites": ow(VIEW | HIST | CONNECT, 0, TXT_FULL | VOICE_FULL)})
    print("CATEGORY exists, права обновлены:", cat["name"], cat["id"])
RO = (VIEW | HIST | REACT, SEND | THREADS)
RW = (VIEW | SEND | HIST | EMBED | ATTACH | REACT | THREADS, 0)
spec = [
    ("⟨📢⟩-новости-академии", 0, "Объявления куратора для академиков", *RO, TXT_FULL),
    ("⟨📌⟩-памятки", 0, "Главные памятки: как проверять, наказывать и вести обращения", *RO, TXT_FULL),
    ("⟨📈⟩-система-повышения", 0, "Как академик становится модератором и как растёт дальше", *RO, TXT_FULL),
    ("⟨📚⟩-обучение", 0, "Материалы и уроки от куратора", *RO, TXT_FULL),
    ("⟨🎯⟩-задания", 0, "Задания на неделю от куратора", *RO, TXT_FULL),
    ("⟨📝⟩-отчёты-академиков", 0, "Отчёты академиков о проделанной работе", *RW, TXT_FULL),
    ("⟨❓⟩-вопросы-куратору", 0, "Вопросы куратору по работе и правилам", *RW, TXT_FULL),
    ("⟨💬⟩-чат-академии", 0, "Общение академиков", *RW, TXT_FULL),
    ("⟨🔊⟩ Академия", 2, None, VOICE_BASE, 0, VOICE_FULL),
    ("⟨🎓⟩ Обучение и обзвоны", 2, None, VOICE_BASE, 0, VOICE_FULL),
]
have = {c["name"]: c for c in chans if c.get("parent_id") == cat["id"]}
for name, typ, topic, allow, deny, full in spec:
    if name in have:
        req("PATCH", f"/channels/{have[name]['id']}", {"permission_overwrites": ow(allow, deny, full)})
        print("exists, права обновлены:", name); continue
    body = {"name": name, "type": typ, "parent_id": cat["id"], "permission_overwrites": ow(allow, deny, full)}
    if topic: body["topic"] = topic
    c = req("POST", f"/guilds/{GUILD}/channels", body)
    print("CREATED:", c["name"], c["id"])
print("DONE. Академик:", A, "| раздел видят: Академик, Создатель, Совладелец, Главный админ, Куратор")
