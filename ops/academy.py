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
senior = {str(x) for x in cfg.get("staff_watch", {}).get("senior_role_ids", [])} | {CURATOR}
VIEW, SEND, HIST, EMBED, ATTACH, MANAGE, MENTION, REACT = 1024, 2048, 65536, 16384, 32768, 8192, 131072, 64
THREADS = 34359738368 | 68719476736 | 274877906944
CONNECT, SPEAK, VAD, STREAM, MOVE, MUTE, DEAF, PRIO = 1048576, 2097152, 33554432, 512, 16777216, 4194304, 8388608, 256
TXT_FULL = VIEW | SEND | HIST | EMBED | ATTACH | MANAGE | MENTION | REACT | THREADS
VOICE_BASE = VIEW | CONNECT | SPEAK | VAD | STREAM | SEND | HIST
VOICE_FULL = VOICE_BASE | MOVE | MUTE | DEAF | PRIO | MANAGE
me = req("GET", "/users/@me")["id"]

roles = req("GET", f"/guilds/{GUILD}/roles")
acad = next((r for r in roles if r["name"].lower() == "академия"), None)
if not acad:
    acad = req("POST", f"/guilds/{GUILD}/roles", {"name": "Академия", "color": 0x9B87F5, "hoist": False, "mentionable": True, "permissions": "0"})
    print("ROLE created: Академия", acad["id"])
else:
    print("ROLE exists: Академия", acad["id"])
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
    print("CATEGORY exists:", cat["name"], cat["id"])
spec = [
    ("⟨📌⟩-памятки", 0, "Главные памятки для академиков: как проверять, наказывать и вести обращения", VIEW | HIST | REACT, SEND | THREADS, TXT_FULL),
    ("⟨📝⟩-отчёты-академиков", 0, "Отчёты академиков о проделанной работе", VIEW | SEND | HIST | EMBED | ATTACH | REACT, 0, TXT_FULL),
    ("⟨💬⟩-чат-академии", 0, "Общение академиков с кураторами", VIEW | SEND | HIST | EMBED | ATTACH | REACT | THREADS, 0, TXT_FULL),
    ("⟨🔊⟩ Академия", 2, None, VOICE_BASE, 0, VOICE_FULL),
]
have = {c["name"]: c for c in chans if c.get("parent_id") == cat["id"]}
for name, typ, topic, allow, deny, full in spec:
    if name in have:
        print("exists:", name, have[name]["id"]); continue
    body = {"name": name, "type": typ, "parent_id": cat["id"], "permission_overwrites": ow(allow, deny, full)}
    if topic: body["topic"] = topic
    c = req("POST", f"/guilds/{GUILD}/channels", body)
    print("CREATED:", c["name"], c["id"])
print("DONE. Academy role id:", A, "| visible to: Академия + senior roles:", len(senior))
