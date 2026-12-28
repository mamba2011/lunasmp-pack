# Проверка перед правкой (только чтение): где в боте адвент и как закрываются тикеты.
import json, os, re, sys, glob, time, urllib.request, urllib.error
BASE = os.path.expanduser("~/apps/lunasmp-bot"); PKG = os.path.join(BASE, "lunasmp")
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"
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
H = {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (advtick, 1.0)"}
def req(path):
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, headers=H)) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            return None

print("== Модули бота ==")
files = sorted(glob.glob(os.path.join(PKG, "*.py")))
for f in files:
    s = open(f, encoding="utf-8", errors="ignore").read()
    a = len(re.findall(r"advent|адвент", s, re.I)); t = len(re.findall(r"ticket|тикет|обращени", s, re.I))
    if a or t: print(f"  {os.path.basename(f)}: адвент {a}, тикеты {t}, строк {s.count(chr(10))}")
print("\n== bot.py: что запускается ==")
bot = open(os.path.join(PKG, "bot.py"), encoding="utf-8").read()
for l in bot.splitlines():
    if re.search(r"^\s*(from \.|start_|setup_|add_cog|tree\.add)", l) or re.search(r"start_\w+\(self\)", l): print("  " + l.strip())
print("\n== Закрытие тикета (удаление канала?) ==")
for f in files:
    lines = open(f, encoding="utf-8", errors="ignore").read().splitlines()
    for i, l in enumerate(lines):
        if re.search(r"closed-|\.delete\(|delete_after|Закрыто|close_ticket|def .*close", l):
            if re.search(r"ticket|support|обращ", os.path.basename(f) + " ".join(lines[max(0, i-30):i+5]), re.I):
                print(f"  {os.path.basename(f)}:{i+1}: {l.strip()[:150]}")
print("\n== Адвент: функции и запуск ==")
for f in files:
    lines = open(f, encoding="utf-8", errors="ignore").read().splitlines()
    for i, l in enumerate(lines):
        if re.search(r"advent|адвент", l, re.I) and re.search(r"def |start_|create_(text_channel|category|thread)|enabled|loop", l):
            print(f"  {os.path.basename(f)}:{i+1}: {l.strip()[:150]}")
print("\n== config.json: ключи про адвент и тикеты ==")
try:
    cfg = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
    def walk(d, p=""):
        if isinstance(d, dict):
            for k, v in d.items():
                q = f"{p}.{k}" if p else k
                if re.search(r"advent|адвент|ticket|support|тикет", q, re.I) and not isinstance(v, (dict, list)): print(f"  {q} = {v}")
                walk(v, q)
    walk(cfg)
except Exception as e: print("  нет:", e)
print("\n== Discord ==")
ch = req(f"/guilds/{GUILD}/channels") or []
adv = [c for c in ch if re.search(r"адвент|advent", c["name"], re.I)]
for c in adv: print(f"  {'категория' if c['type']==4 else 'канал'}: {c['name']} ({c['id']})")
inside = [c for c in ch if any(c.get("parent_id") == a["id"] for a in adv if a["type"] == 4)]
for c in inside: print(f"    └ {c['name']} ({c['id']})")
th = (req(f"/guilds/{GUILD}/threads/active") or {}).get("threads", [])
advids = {c["id"] for c in adv + inside}
print("  активных веток адвента:", sum(1 for t in th if t.get("parent_id") in advids))
print("  открытых тикетов:", sum(1 for c in ch if c["name"].startswith("ticket-")), "· закрытых каналов closed-*:", sum(1 for c in ch if c["name"].startswith("closed-")))
