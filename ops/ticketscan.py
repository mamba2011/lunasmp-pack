# Только чтение: какие каналы видит хелпер (роли Хелпер + Администрация + @everyone) и какие из них похожи на тикеты/обращения/анкеты.
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; HELPER = "1504526467747545178"; ADMIN_ALL = "1562118355626754089"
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
    r = urllib.request.Request(API + path, headers={"Authorization": "Bot " + T, "User-Agent": "VertexBot (scan, 1.0)"})
    for a in range(5):
        try:
            with urllib.request.urlopen(r) as resp: return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read()).get("retry_after", 2)) + 0.5); continue
            raise
VIEW, ADMIN = 1024, 8
roles = {r["id"]: r for r in req(f"/guilds/{GUILD}/roles")}
mine = [GUILD, HELPER, ADMIN_ALL]
base = 0
for rid in mine:
    if rid in roles: base |= int(roles[rid]["permissions"])
print("Роль «Администрация» есть:", ADMIN_ALL in roles, "| Хелпер:", HELPER in roles)
if base & ADMIN: print("ВНИМАНИЕ: у роли Хелпер или Администрация есть право «Администратор» — они видят ВСЁ.")
chans = req(f"/guilds/{GUILD}/channels")
byid = {c["id"]: c for c in chans}
def can_view(c):
    if base & ADMIN: return True
    p = base
    ow = {o["id"]: o for o in c.get("permission_overwrites", [])}
    if GUILD in ow: p &= ~int(ow[GUILD]["deny"]); p |= int(ow[GUILD]["allow"])
    d = a = 0
    for rid in (HELPER, ADMIN_ALL):
        if rid in ow: d |= int(ow[rid]["deny"]); a |= int(ow[rid]["allow"])
    p &= ~d; p |= a
    return bool(p & VIEW)
KEY = re.compile(r"ticket|тикет|обращ|заявк|анкет|transcript|транскрипт|support|поддержк|жалоб|апелляц|лог", re.I)
vis, sus = [], []
for c in sorted(chans, key=lambda c: (c.get("position", 0))):
    if c["type"] == 4: continue
    v = can_view(c)
    parent = byid.get(c.get("parent_id") or "", {})
    if v and parent and parent.get("type") == 4 and not can_view(parent) and not c.get("permission_overwrites"): pass
    name = c.get("name", ""); topic = c.get("topic") or ""; cat = parent.get("name", "")
    if v:
        vis.append(f"#{name}  [{cat}]")
        if KEY.search(name + " " + topic + " " + cat): sus.append(f"#{name}  [{cat}]  id {c['id']}")
print("\n== Похоже на тикеты / обращения / анкеты / логи, и ХЕЛПЕР ЭТО ВИДИТ ==")
print("\n".join(sus) or "  ничего")
print(f"\n== Все каналы, которые видит хелпер ({len(vis)}) ==")
print("\n".join(vis))
