# Товарный знак VertexSMP: ™ в названии Discord-сервера и отчёт-доказательство о том, с какого времени существует Vertex.
# Без аргументов: только показывает, что будет сделано, и печатает отчёт. С аргументом apply: меняет название и сохраняет отчёт файлом в лог-канал бота.
import json, os, re, sys, time, uuid, urllib.request, urllib.error
from datetime import datetime, timezone
GUILD = "1485717760544870484"; LOG = "1577076307009863782"
BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
MODE = sys.argv[1] if len(sys.argv) > 1 else "preview"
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
H = {"Authorization": "Bot " + T, "User-Agent": "VertexBot (tm, 1.0)"}
def req(method, path, body=None, ctype="application/json", raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    h = dict(H)
    if data is not None: h["Content-Type"] = ctype
    r = urllib.request.Request(API + path, data=data, method=method, headers=h)
    for a in range(5):
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); time.sleep(0.4); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429 and a < 4: time.sleep(float(json.loads(e.read()).get("retry_after", 2)) + 0.5); continue
            if e.code in (403, 404): print(f"  нет доступа: {method} {path} ({e.code})"); return None
            raise
def when(snow):
    return datetime.fromtimestamp(((int(snow) >> 22) + 1420070400000) / 1000, timezone.utc)
def fmt(d): return d.strftime("%d.%m.%Y %H:%M UTC")

g = req("GET", f"/guilds/{GUILD}?with_counts=true")
if not g: sys.exit("сервер не найден")
name = g["name"]
if "™" in name: new = name
else:
    m = re.search(r"vertex\s?smp|vertex", name, re.I)
    new = name[:m.end()] + "™" + name[m.end():] if m else name + "™"

L = []
L.append("ДОКАЗАТЕЛЬСТВА СУЩЕСТВОВАНИЯ БРЕНДА VertexSMP")
L.append(f"Отчёт составлен: {fmt(datetime.now(timezone.utc))}")
L.append("")
L.append(f"Discord-сервер: {name}")
L.append(f"ID сервера: {GUILD}")
L.append(f"Сервер создан: {fmt(when(GUILD))}")
L.append(f"Участников: {g.get('approximate_member_count', '?')}")
if g.get("owner_id"): L.append(f"Владелец (ID): {g['owner_id']}")
L.append("")
chans = req("GET", f"/guilds/{GUILD}/channels") or []
chans.sort(key=lambda c: int(c["id"]))
L.append("Каналы (по дате создания):")
first_msgs = []
for c in chans:
    L.append(f"  {fmt(when(c['id']))}  #{c.get('name')}")
for c in chans[:40]:
    if c.get("type") in (0, 5):
        m = req("GET", f"/channels/{c['id']}/messages?after=0&limit=1")
        if m:
            x = m[0]; first_msgs.append((int(x["id"]), c["name"], x))
first_msgs.sort()
L.append("")
L.append("Самые ранние сообщения:")
for _, cn, x in first_msgs[:15]:
    txt = (x.get("content") or (x.get("embeds") or [{}])[0].get("title") or "").replace("\n", " ")[:90]
    L.append(f"  {fmt(when(x['id']))}  #{cn}  {x['author'].get('username')}: {txt}")
    L.append(f"    https://discord.com/channels/{GUILD}/{x['channel_id']}/{x['id']}")
L.append("")
L.append("Даты получены из идентификаторов Discord (snowflake): их невозможно изменить задним числом.")
report = "\n".join(L)
print(report)
print("\n== название сервера ==")
print(f"  сейчас: {name}\n  будет:  {new}")

if MODE != "apply":
    print("\nЭто предпросмотр. Чтобы применить, запусти с аргументом apply."); sys.exit()

if new != name:
    r = req("PATCH", f"/guilds/{GUILD}", {"name": new})
    print("  название изменено" if r else "  не получилось изменить название: у бота нет права «Управлять сервером»")
b = "----" + uuid.uuid4().hex
fname = "VertexSMP_dokazatelstva_" + time.strftime("%Y-%m-%d") + ".txt"
payload = json.dumps({"content": "Отчёт-доказательство по бренду VertexSMP™. Скачай и сохрани у себя, он понадобится при регистрации или в споре о названии."})
body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n{payload}\r\n"
        f"--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"{fname}\"\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n").encode() + report.encode("utf-8") + f"\r\n--{b}--\r\n".encode()
msg = req("POST", f"/channels/{LOG}/messages", raw=body, ctype=f"multipart/form-data; boundary={b}")
if msg:
    req("PUT", f"/channels/{LOG}/pins/{msg['id']}")
    print(f"  отчёт сохранён и закреплён в канале бота: https://discord.com/channels/{GUILD}/{LOG}/{msg['id']}")
