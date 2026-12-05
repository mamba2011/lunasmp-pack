# Только чтение: показывает права в разделе Академии и роли, которые видят всё (Администратор).
import json, os, re, sys, urllib.request
GUILD = "1485717760544870484"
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
def req(path):
    r = urllib.request.Request(API + path, headers={"Authorization": "Bot " + T, "User-Agent": "VertexBot (check, 1.0)"})
    with urllib.request.urlopen(r) as resp: return json.loads(resp.read())
VIEW, SEND, CONNECT, SPEAK, ADMIN = 1024, 2048, 1048576, 2097152, 8
roles = {r["id"]: r for r in req(f"/guilds/{GUILD}/roles")}
chans = req(f"/guilds/{GUILD}/channels")
cat = next((c for c in chans if c["type"] == 4 and "академ" in c["name"].lower()), None)
if not cat: sys.exit("раздел Академии не найден")
print("== Роли с правом «Администратор» (видят ВСЁ, обходят любые запреты) ==")
for r in sorted(roles.values(), key=lambda r: -r["position"]):
    if int(r["permissions"]) & ADMIN and not r.get("managed"):
        print("  ", r["name"])
def show(c):
    kind = "голос" if c["type"] == 2 else ("раздел" if c["type"] == 4 else "текст")
    print(f"\n[{kind}] {c['name']}")
    for o in c.get("permission_overwrites", []):
        name = "@everyone" if o["id"] == GUILD else (roles[o["id"]]["name"] if o["id"] in roles else f"участник/бот {o['id']}")
        a, d = int(o["allow"]), int(o["deny"])
        v = "видит" if a & VIEW else ("НЕ видит" if d & VIEW else "видимость не задана")
        if c["type"] == 2:
            w = "говорит" if a & SPEAK else ("молчит" if d & SPEAK else "")
        else:
            w = "пишет" if a & SEND else ("НЕ пишет" if d & SEND else "")
        print(f"   {name}: {v}{', ' + w if w else ''}")
show(cat)
for c in sorted((c for c in chans if c.get("parent_id") == cat["id"]), key=lambda c: (c["type"], c["position"])):
    show(c)
