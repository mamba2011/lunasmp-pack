# Только чтение: сколько и каких каналов видит каждая роль. Отчёт файлом в «логи-бота».
import json, os, re, sys, time, uuid, urllib.request, urllib.error
GUILD = "1485717760544870484"; LOG = "1577076307009863782"
BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
ADMIN_ALL = "1562118355626754089"; ACAD = None
PROFILES = [  # (название, роли, которые есть у типичного человека этой должности)
 ("Игрок", []),
 ("Хелпер", ["1504526467747545178", ADMIN_ALL]),
 ("Академик", ["ACAD", ADMIN_ALL]),
 ("Модератор", ["1504525453208060015", ADMIN_ALL]),
 ("Ст. модератор", ["1561321125948952686", ADMIN_ALL]),
 ("Админ", ["1485728166554239149", ADMIN_ALL]),
 ("Куратор", ["1577241757052047400", ADMIN_ALL]),
 ("Главный админ", ["1485727212920635512", ADMIN_ALL]),
 ("Совладелец", ["1561367338085912597", ADMIN_ALL]),
 ("Создатель", ["1485727606861988000", ADMIN_ALL]),
]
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
def req(method, path, raw=None, ctype=None):
    h = {"Authorization": "Bot " + T, "User-Agent": "VertexBot (audit, 1.0)"}
    if ctype: h["Content-Type"] = ctype
    r = urllib.request.Request(API + path, method=method, data=raw, headers=h)
    for a in range(5):
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read()).get("retry_after", 2)) + 0.5); continue
            raise
roles = {r["id"]: r for r in req("GET", f"/guilds/{GUILD}/roles")}
acad = next((r["id"] for r in roles.values() if r["name"].lower() in ("академик", "академия")), None)
chans = req("GET", f"/guilds/{GUILD}/channels")
byid = {c["id"]: c for c in chans}
VIEW, ADMIN = 1024, 8
def visible(c, rl):
    rl = [acad if x == "ACAD" else x for x in rl if (acad if x == "ACAD" else x) in roles]
    base = int(roles[GUILD]["permissions"])
    for r in rl: base |= int(roles[r]["permissions"])
    if base & ADMIN: return True, True
    ow = {o["id"]: o for o in c.get("permission_overwrites", [])}
    p = base
    if GUILD in ow: p = (p & ~int(ow[GUILD]["deny"])) | int(ow[GUILD]["allow"])
    d = a = 0
    for r in rl:
        if r in ow: d |= int(ow[r]["deny"]); a |= int(ow[r]["allow"])
    p = (p & ~d) | a
    return bool(p & VIEW), False
def catname(c):
    return byid.get(c.get("parent_id") or "", {}).get("name", "(без категории)")
items = [c for c in chans if c["type"] != 4]
items.sort(key=lambda c: (byid.get(c.get("parent_id") or "", {}).get("position", -1), c.get("position", 0)))
out = [f"ВИДИМОСТЬ КАНАЛОВ — всего каналов {len(items)}", ""]
summary = []
for name, rl in PROFILES:
    vis = []; adm = False
    for c in items:
        v, a = visible(c, rl); adm = adm or a
        if v: vis.append(c)
    tickets = sum(1 for c in vis if re.match(r"(ticket|closed)-", c["name"]))
    assist = sum(1 for c in vis if c["name"].startswith("помощник-"))
    summary.append(f"{name:<15} видит {len(vis):>3}  (из них тикетов {tickets}, личных помощников {assist}){'  ПРАВО АДМИНИСТРАТОРА: видит всё' if adm else ''}")
    out.append(f"=== {name} — {len(vis)} каналов{' (право Администратор)' if adm else ''}")
    cur = None
    for c in vis:
        if re.match(r"(ticket|closed)-", c["name"]) or c["name"].startswith("помощник-"): continue
        if catname(c) != cur: cur = catname(c); out.append(f"  [{cur}]")
        out.append(f"     {c['name']}")
    out.append("")
report = "\n".join(summary) + "\n\n" + "\n".join(out)
print("\n".join(summary))
b = "----" + uuid.uuid4().hex
payload = json.dumps({"content": "Кто сколько каналов видит."})
body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n{payload}\r\n"
        f"--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"vidimost.txt\"\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n").encode() + report.encode() + f"\r\n--{b}--\r\n".encode()
m = req("POST", f"/channels/{LOG}/messages", raw=body, ctype=f"multipart/form-data; boundary={b}")
print(f"\nПолный список файлом: https://discord.com/channels/{GUILD}/{LOG}/{m['id']}")
