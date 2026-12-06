# Только чтение: собирает все анкеты в команду из тикетов и сохраняет одним файлом в канал бота (для разбора).
import json, os, re, sys, time, uuid, urllib.request, urllib.error
from datetime import datetime, timezone
GUILD = "1485717760544870484"; LOG = "1577076307009863782"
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
def req(method, path, raw=None, ctype=None):
    h = {"Authorization": "Bot " + T, "User-Agent": "VertexBot (apps, 1.0)"}
    if ctype: h["Content-Type"] = ctype
    r = urllib.request.Request(API + path, method=method, data=raw, headers=h)
    for a in range(5):
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); time.sleep(0.3); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read()).get("retry_after", 2)) + 0.5); continue
            if e.code in (403, 404): return None
            raise
def when(s): return datetime.fromtimestamp(((int(s) >> 22) + 1420070400000) / 1000, timezone.utc)
me = req("GET", "/users/@me")["id"]
chans = req("GET", f"/guilds/{GUILD}/channels")
out, n = [], 0
cats = {c["id"] for c in chans if c.get("type") == 4 and re.search(r"заявк|тикет|ticket", c.get("name", ""), re.I)}
skipped = []
for c in sorted(chans, key=lambda c: int(c["id"])):
    if c.get("type") != 0: continue
    topic = c.get("topic") or ""
    in_cat = c.get("parent_id") in cats and not re.search(r"подать|заявку$|правил|инфо", c["name"], re.I)
    if not (re.match(r"(ticket|closed)-", c["name"]) or "Обращение #" in topic or in_cat): continue
    msgs = []; before = None
    for _ in range(3):
        ms = req("GET", f"/channels/{c['id']}/messages?limit=100" + (f"&before={before}" if before else "")) or []
        msgs += ms
        if len(ms) < 100: break
        before = ms[-1]["id"]
    msgs.reverse()
    card = next((m for m in msgs if m.get("embeds") and (m["embeds"][0].get("fields") or m["embeds"][0].get("description"))), None)
    if not card:
        if msgs:
            n += 1
            out.append("=" * 60)
            out.append(f"#{c['name']} (без карточки бота)  |  создан {when(c['id']).strftime('%d.%m.%Y %H:%M')} UTC  |  https://discord.com/channels/{GUILD}/{c['id']}")
            for m in msgs[:30]:
                out.append(f"  {m['author'].get('username')}: {(m.get('content') or '').replace(chr(10), ' ')[:500]}")
        else: skipped.append(c["name"])
        continue
    e = card["embeds"][0]; f = {x["name"]: x["value"] for x in e.get("fields", [])}
    if e.get("description") and not f: f = {"Текст": e["description"][:1500]}
    theme = f.get("Тема", "") + " " + topic + " " + (e.get("title") or "")
    if not re.search(r"анкет|в команду|заявк|роль|хелпер|модер", theme + " " + json.dumps(f, ensure_ascii=False), re.I):
        skipped.append(f"{c['name']} (тема: {f.get('Тема', '?')})"); continue
    n += 1
    uid = (re.search(r"User ID:\s*(\d+)", e.get("footer", {}).get("text", "") + " " + (e.get("description") or "") + " " + json.dumps(f, ensure_ascii=False)) or re.search(r"\((\d{15,})\)", topic))
    uid = uid.group(1) if uid else "?"
    out.append("=" * 60)
    out.append(f"{e.get('title')}  |  канал #{c['name']}  |  создан {when(c['id']).strftime('%d.%m.%Y %H:%M')} UTC")
    out.append(f"User ID: {uid}  |  https://discord.com/channels/{GUILD}/{c['id']}")
    for k, v in f.items():
        if k in ("Закрыто", "Причина", "Создано"): continue
        out.append(f"{k}: {v}")
    extra = [m for m in msgs if m["id"] != card["id"] and not m["author"].get("bot") and (m.get("content") or m.get("attachments"))]
    if extra:
        out.append("-- Переписка в тикете --")
        for m in extra[:25]:
            txt = (m.get("content") or "").replace("\n", " ")[:400]
            att = f" [вложений: {len(m['attachments'])}]" if m.get("attachments") else ""
            out.append(f"  {m['author'].get('username')}: {txt}{att}")
out.append("=" * 60); out.append("Пропущены (не анкеты или пустые): " + ", ".join(skipped))
report = f"АНКЕТЫ В КОМАНДУ VERTEX SMP — {n} шт., собрано {datetime.now(timezone.utc).strftime('%d.%m.%Y %H:%M')} UTC\n" + "\n".join(out)
print(report[:3000] + ("\n... (полностью — в файле)" if len(report) > 3000 else ""))
b = "----" + uuid.uuid4().hex
payload = json.dumps({"content": f"Анкеты в команду: {n} шт. Файл для разбора."})
body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n{payload}\r\n"
        f"--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"ankety_{time.strftime('%Y-%m-%d')}.txt\"\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n").encode() + report.encode("utf-8") + f"\r\n--{b}--\r\n".encode()
m = req("POST", f"/channels/{LOG}/messages", raw=body, ctype=f"multipart/form-data; boundary={b}")
print(f"\nНайдено анкет: {n}. Файл: https://discord.com/channels/{GUILD}/{LOG}/{m['id']}" if m else "\nНе удалось отправить файл")
