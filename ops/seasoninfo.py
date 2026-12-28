# Сбор всего о новом сезоне (сервер не меняет): объявления, упоминания сил в чатах, состав, устаревшие места базы знаний.
# seasoninfo [since=2026-12-26]  → файл sezon_ДАТА.txt в logs-bota
import datetime as dt, json, os, re, sys, time, urllib.request, urllib.error, uuid
BASE = os.path.expanduser("~/apps/lunasmp-bot"); GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"
OUT = "1577076307009863782"; KB = os.path.join(BASE, "assets", "luna-knowledge.md"); UA = "VertexBot (seasoninfo, 1.0)"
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
TOK = token()
def req(path):
    for _ in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, headers={"Authorization": "Bot " + TOK, "User-Agent": UA})) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            if e.code in (403, 404): return None
            raise
    return None
args = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
MSK = dt.timezone(dt.timedelta(hours=3))
since = dt.datetime.strptime(args.get("since", "2026-12-26"), "%Y-%m-%d").replace(tzinfo=MSK)
snow = (int(since.timestamp() * 1000) - 1420070400000) << 22
KEY = re.compile(r"\bсил[аыуео]?\b|\bсилой\b|\bсилам[и]?\b|способност|strength|реролл|reroll|бутыл|пузыр|\bлуч|спирал|абилк|ресурспак|новый сезон|нового сезона|новом сезоне|\bвайп|\bэнд[аеу]?\b|\bад[ауе]?\b|граница мира", re.I)
NEWS = re.compile(r"объявлен|changelog|информац|ивент|правил|роли", re.I)
def text(m):
    t = m.get("content") or ""
    for e in m.get("embeds") or []:
        t += "\n" + "\n".join(x for x in [e.get("title"), e.get("description")] + [f"{f['name']}: {f['value']}" for f in e.get("fields") or []] if x)
    for a in m.get("attachments") or []: t += f"\n[файл] {a['filename']}"
    return t.strip()
def when(m): return dt.datetime.fromisoformat(m["timestamp"]).astimezone(MSK).strftime("%d.%m %H:%M")
chans = [c for c in req(f"/guilds/{GUILD}/channels") or [] if c["type"] in (0, 5) and not re.match(r"ticket-|closed-|помощник-", c["name"])]
news, chat = [], []
for c in sorted(chans, key=lambda c: c.get("position", 0)):
    if c["id"] == OUT: continue
    after, got, isnews = str(snow), [], bool(NEWS.search(c["name"]))
    for _ in range(40):
        b = req(f"/channels/{c['id']}/messages?limit=100&after={after}")
        if not b: break
        got += b; after = max(b, key=lambda m: int(m["id"]))["id"]
        if len(b) < 100: break
    got.sort(key=lambda m: int(m["id"])); n = 0
    for m in got:
        t = text(m)
        if not t: continue
        line = f"[{when(m)}] #{c['name']} · {m['author'].get('global_name') or m['author']['username']}: {t}"
        if isnews: news.append(line); n += 1
        elif KEY.search(t): chat.append(line[:700]); n += 1
    if n: print(f"  #{c['name']}: {n}")
roles = {r["id"]: r for r in req(f"/guilds/{GUILD}/roles") or []}
ROLE = re.compile(r"админ|модер|хелпер|куратор|создател|совладел|академи", re.I)
want = {i: r for i, r in roles.items() if ROLE.search(r["name"]) and "Администрация" not in r["name"] and not r.get("managed")}
mem, after = [], "0"
while True:
    b = req(f"/guilds/{GUILD}/members?limit=1000&after={after}")
    if not b: break
    mem += b; after = b[-1]["user"]["id"]
    if len(b) < 1000: break
staff = []
for i, r in sorted(want.items(), key=lambda x: -x[1]["position"]):
    who = [f"{m.get('nick') or m['user'].get('global_name') or m['user']['username']} (@{m['user']['username']})" for m in mem if i in m["roles"]]
    staff.append(f"{r['name']}: " + (", ".join(who) or "никого"))
kb = open(KB, encoding="utf-8").read() if os.path.exists(KB) else ""
txt = "\n".join([f"НОВЫЙ СЕЗОН: сбор с {since:%d.%m.%Y}", "", "=== СОСТАВ ПО РОЛЯМ ==="] + (staff if mem else ["список участников недоступен"]) +
    ["", f"=== ОБЪЯВЛЕНИЯ И ИНФО-КАНАЛЫ ({len(news)}) ==="] + news + ["", f"=== УПОМИНАНИЯ В ЧАТАХ ({len(chat)}) ==="] + chat[-1500:] +
    ["", "=== ТЕКУЩАЯ БАЗА ЗНАНИЙ БОТА ===", kb or "файл не найден"])
fn = f"sezon_{dt.datetime.now(MSK):%Y-%m-%d}.txt"; b = uuid.uuid4().hex
body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n"
        + json.dumps({"content": f"**Сбор по новому сезону**: объявлений {len(news)}, упоминаний в чатах {len(chat)}", "allowed_mentions": {"parse": []}})
        + f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"{fn}\"\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n").encode() + txt.encode() + f"\r\n--{b}--\r\n".encode()
urllib.request.urlopen(urllib.request.Request(API + f"/channels/{OUT}/messages", method="POST", data=body,
    headers={"Authorization": "Bot " + TOK, "User-Agent": UA, "Content-Type": "multipart/form-data; boundary=" + b})).read()
print(f"\nОбъявлений: {len(news)} · упоминаний в чатах: {len(chat)} · база знаний: {len(kb)} символов")
print("Файл отправлен в logs-bota:", fn)
