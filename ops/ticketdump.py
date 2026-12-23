# Выгрузка открытых тикетов для разбора (только чтение).
# Запуск: ticketdump            — все открытые ticket-*
#         ticketdump closed     — плюс закрытые closed-* (последние 30)
# Итог: файл tikety_ДАТА.txt в logs-bota + сводка в консоль.
import json, os, re, sys, time, urllib.request, urllib.error, uuid
BASE = os.path.expanduser("~/apps/lunasmp-bot"); GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"
OUT = "1577076307009863782"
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
TOK = token(); UA = "VertexBot (ticketdump, 1.0)"
def req(path):
    for _ in range(8):
        r = urllib.request.Request(API + path, headers={"Authorization": "Bot " + TOK, "User-Agent": UA})
        try:
            with urllib.request.urlopen(r) as resp: return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            if e.code in (403, 404): return None
            raise
def msk(iso):
    t = time.mktime(time.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone
    return time.strftime("%d.%m %H:%M", time.gmtime(t + 3 * 3600)), t

roles = {r["id"]: r["name"] for r in req(f"/guilds/{GUILD}/roles") or []}
STAFF_RE = re.compile(r"админ|модер|хелпер|куратор|создател|совладел|администрац|владел", re.I)
staff_roles = {rid for rid, n in roles.items() if STAFF_RE.search(n)}
mcache = {}
def member(uid):
    if uid not in mcache: mcache[uid] = req(f"/guilds/{GUILD}/members/{uid}") or {}
    return mcache[uid]
def who(a):
    if a.get("bot"): return "БОТ", "bot"
    m = member(a["id"]); rs = [roles.get(r, "") for r in m.get("roles", []) if r in staff_roles]
    name = m.get("nick") or a.get("global_name") or a["username"]
    if rs: return f"{name} [{rs[0]}]", "staff"
    return name, "player"
def text_of(m):
    t = m.get("content") or ""
    for e in m.get("embeds") or []:
        parts = [e.get("title"), e.get("description")] + [f"{f.get('name')}: {f.get('value')}" for f in e.get("fields") or []]
        t += "\n  [карточка] " + " | ".join(p for p in parts if p)
    for at in m.get("attachments") or []:
        t += f"\n  [файл] {at.get('filename')} {at.get('url')}"
    return t.strip()

chans = req(f"/guilds/{GUILD}/channels") or []
want_closed = "closed" in sys.argv
tick = [c for c in chans if c["type"] == 0 and (c["name"].startswith("ticket-") or (want_closed and c["name"].startswith("closed-")))]
tick.sort(key=lambda c: int(c["id"]))
if want_closed:
    op = [c for c in tick if c["name"].startswith("ticket-")]; cl = [c for c in tick if c["name"].startswith("closed-")][-30:]
    tick = op + cl
now = time.time(); out = []; summ = []
for c in tick:
    msgs, before = [], None
    while True:
        b = req(f"/channels/{c['id']}/messages?limit=100" + (f"&before={before}" if before else "")) or []
        msgs += b
        if len(b) < 100: break
        before = b[-1]["id"]
    msgs.reverse()
    lines = []; last_kind = None; last_t = None; owner = None
    for m in msgs:
        name, kind = who(m["author"]); d, t = msk(m["timestamp"])
        if kind == "player" and owner is None: owner = name
        tx = text_of(m)
        if not tx: continue
        lines.append(f"  [{d}] {name}: {tx}")
        if kind != "bot": last_kind, last_t = kind, t
    created = ((int(c["id"]) >> 22) + 1420070400000) / 1000
    if last_kind == "player": status = "ЖДЁТ ОТВЕТА"
    elif last_kind == "staff": status = "ответили, ждём игрока"
    else: status = "НИКТО НЕ ОТВЕТИЛ"
    age = f"{int((now - (last_t or created)) // 3600)} ч назад"
    head = f"#{c['name']} · {c.get('topic') or ''}\nСоздан: {time.strftime('%d.%m %H:%M', time.gmtime(created + 3*3600))} МСК · статус: {status} · последнее сообщение {age}\nСсылка: https://discord.com/channels/{GUILD}/{c['id']}"
    out.append("=" * 70 + "\n" + head + "\n" + ("\n".join(lines) or "  (пусто)") + "\n")
    summ.append(f"{c['name']}: {status} ({age})")
txt = f"Тикеты на {time.strftime('%d.%m.%Y %H:%M', time.gmtime(now + 3*3600))} МСК · всего {len(tick)}\n\n" + "\n".join(out)
print("\n".join(summ)); print(f"\nВсего: {len(tick)}")
waiting = sum(1 for s in summ if "ЖДЁТ" in s or "НИКТО" in s)
fn = "tikety_" + time.strftime("%Y-%m-%d", time.gmtime(now + 3*3600)) + ".txt"
b = uuid.uuid4().hex
body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n"
        + json.dumps({"content": f"**Выгрузка тикетов:** {len(tick)}, ждут ответа: {waiting}", "allowed_mentions": {"parse": []}})
        + f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"{fn}\"\r\nContent-Type: text/plain\r\n\r\n").encode() \
       + txt.encode() + f"\r\n--{b}--\r\n".encode()
urllib.request.urlopen(urllib.request.Request(API + f"/channels/{OUT}/messages", method="POST", data=body,
    headers={"Authorization": "Bot " + TOK, "User-Agent": UA, "Content-Type": "multipart/form-data; boundary=" + b})).read()
print("Файл отправлен в logs-bota:", fn)
