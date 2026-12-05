# Роль «Заместитель руководителя администрации»: полный доступ к Академии, отдельный канал замов, выдача роли указанным людям.
# Аргументы: ники или ID участников (по умолчанию searchinterpoll и Tr4fikk).
import json, os, re, sys, time, urllib.request, urllib.parse, urllib.error
GUILD = "1485717760544870484"; CURATOR = "1577241757052047400"
TOP = ["1485727606861988000", "1561367338085912597", "1485727212920635512", CURATOR]
NAME = "Заместитель руководителя администрации"
OLD_NAMES = ("зам. куратора",)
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
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (dep, 1.0)", "X-Audit-Log-Reason": "Deputies setup"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); time.sleep(0.4); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 4: raise
            time.sleep(float(json.loads(e.read()).get("retry_after", 2)) + 0.5)
VIEW, SEND, HIST, EMBED, ATTACH, MANAGE, MENTION, REACT = 1024, 2048, 65536, 16384, 32768, 8192, 131072, 64
THREADS = 34359738368 | 68719476736 | 274877906944
CONNECT, SPEAK, VAD, STREAM, MOVE, MUTE = 1048576, 2097152, 33554432, 512, 16777216, 4194304
FULL = VIEW | SEND | HIST | EMBED | ATTACH | MANAGE | MENTION | REACT | THREADS | CONNECT | SPEAK | VAD | STREAM | MOVE | MUTE
me = req("GET", "/users/@me")["id"]
roles = req("GET", f"/guilds/{GUILD}/roles")
role = next((r for r in roles if r["name"].lower() == NAME.lower()), None)
old = next((r for r in roles if r["name"].lower() in OLD_NAMES), None)
if not role and old:
    role = req("PATCH", f"/guilds/{GUILD}/roles/{old['id']}", {"name": NAME}); print("роль переименована в", NAME)
if not role:
    role = req("POST", f"/guilds/{GUILD}/roles", {"name": NAME, "color": 0xB39DFF, "hoist": True, "mentionable": True, "permissions": "0"})
    print("роль создана:", NAME, role["id"])
else:
    print("роль уже есть:", NAME, role["id"])
R = role["id"]
cur = next((r for r in roles if r["id"] == CURATOR), None)
if cur:
    try:
        req("PATCH", f"/guilds/{GUILD}/roles", [{"id": R, "position": max(1, cur["position"] - 1)}]); print("роль поставлена сразу под ролью Куратора")
    except Exception as e:
        print("позицию роли не поменял (роль бота ниже):", e)
chans = req("GET", f"/guilds/{GUILD}/channels")
cat = next((c for c in chans if c["type"] == 4 and "академ" in c["name"].lower()), None)
if not cat: sys.exit("раздел Академии не найден")
for c in [cat] + [c for c in chans if c.get("parent_id") == cat["id"]]:
    req("PUT", f"/channels/{c['id']}/permissions/{R}", {"type": 0, "allow": str(FULL), "deny": "0"})
print("замам открыт весь раздел Академии с правами старших")
name = "⟨🎖️⟩-замы-академии"
if not any(c.get("parent_id") == cat["id"] and c["name"] == name for c in chans):
    ow = [{"id": GUILD, "type": 0, "allow": "0", "deny": str(VIEW)}, {"id": me, "type": 1, "allow": str(FULL), "deny": "0"},
          {"id": R, "type": 0, "allow": str(FULL & ~(MOVE | MUTE)), "deny": "0"}] + [{"id": t, "type": 0, "allow": str(FULL), "deny": "0"} for t in TOP]
    c = req("POST", f"/guilds/{GUILD}/channels", {"name": name, "type": 0, "parent_id": cat["id"], "permission_overwrites": ow,
        "topic": "Закрытый канал Куратора и его заместителей: план обучения, кандидаты, решения по академикам"})
    print("создан канал:", c["name"])
who = sys.argv[1:] or ["searchinterpoll", "Tr4fikk"]
for q in who:
    if q.isdigit():
        found = [req("GET", f"/guilds/{GUILD}/members/{q}")]
    else:
        res = req("GET", f"/guilds/{GUILD}/members/search?limit=10&query=" + urllib.parse.quote(q))
        found = [m for m in res if q.lower() in (m["user"]["username"] + " " + (m.get("nick") or "") + " " + (m["user"].get("global_name") or "")).lower()]
    if len(found) != 1:
        print(f"«{q}»: найдено {len(found)} — роль НЕ выдана, укажи ID"); continue
    m = found[0]
    req("PUT", f"/guilds/{GUILD}/members/{m['user']['id']}/roles/{R}")
    print(f"роль выдана: {m.get('nick') or m['user']['username']}")
print("DONE")
