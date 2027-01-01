# Только чтение: последние сообщения кандидатов в Discord Support из открытых чатов, одним файлом в личку Mambyx.
import json, os, re, sys, time, uuid, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
GUILD = "1485717760544870484"; OWNER = "1198252682385838220"; PUN = "1505325216384155749"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
SINCE = datetime(2026, 12, 30, 17, 0, tzinfo=timezone.utc)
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
    h = {"Authorization": "Bot " + T, "User-Agent": "VertexBot (supchat, 1.0)"}
    if ctype: h["Content-Type"] = ctype
    for _ in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, method=method, data=raw, headers=h)) as r:
                t = r.read(); time.sleep(0.25); return json.loads(t) if t else {}
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.5); continue
            return None
RIGA = timezone(timedelta(hours=2)); when = lambda i: datetime.fromtimestamp(((int(i) >> 22) + 1420070400000) / 1000, timezone.utc)
day = lambda d: d.astimezone(RIGA).strftime("%d.%m.%Y %H:%M")
WHO = {"ItzW1ntezzz": "1442064691219140608", "_Targaryen__": "1213222628660084768", "BurmaIda": "1484186682029772811", "6rooty_": "1475128215377809459", "ensuhn_333": "1537849235490218147",
       "QuitTester": "1047017731293192222", "Linq00": "1433428645833216072", "JasminCar": "923970635774959636", "Vol3t": "839513815921328188"}
def main():
    chans = req("GET", f"/guilds/{GUILD}/channels") or sys.exit("Discord не ответил"); base = next(int(r["permissions"]) for r in req("GET", f"/guilds/{GUILD}/roles") if r["id"] == GUILD); opened = {}
    for c in chans:      # только чаты, которые видят все игроки
        o = next((o for o in c.get("permission_overwrites", []) if o["id"] == GUILD), None); p = base & ~int(o["deny"]) | int(o["allow"]) if o else base
        if p & 1 << 10 and not re.match(r"(ticket|closed)-", c["name"]): opened[c["id"]] = c["name"]
    out = []
    for name, uid in WHO.items():
        got, total = [], 0
        for off in range(0, 200, 25):
            d = req("GET", f"/guilds/{GUILD}/messages/search?author_id={uid}&limit=25&offset={off}") or {}; total = d.get("total_results", total); ms = [m for g in d.get("messages", []) for m in (g if isinstance(g, list) else [g]) if m["author"]["id"] == uid]
            if not ms: break
            got += [m for m in ms if m["channel_id"] in opened and (m.get("content") or "").strip()]
        got = sorted({m["id"]: m for m in got}.values(), key=lambda m: int(m["id"])); out += ["=" * 60, f"{name}: всего сообщений {total}, здесь {len(got)}"]
        out += [f"[{day(when(m['id']))}] #{opened[m['channel_id']]}: {m['content']}" for m in got]; print(f"  {name}: {len(got)}")
    if not any(l.startswith("[") for l in out): sys.exit("Поиск сообщений ничего не вернул, пришли это Claude")
    dm = req("POST", "/users/@me/channels", json.dumps({"recipient_id": OWNER}).encode(), "application/json"); b = uuid.uuid4().hex
    raw = (f'--{b}\r\nContent-Disposition: form-data; name="payload_json"\r\nContent-Type: application/json\r\n\r\n' + json.dumps({"content": "Сообщения кандидатов в Discord Support. Скачай файл и отправь Claude."}) + f'\r\n--{b}\r\nContent-Disposition: form-data; name="files[0]"; filename="kandidaty_chat.txt"\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n').encode() + "\n".join(out).encode() + f"\r\n--{b}--\r\n".encode()
    print("ГОТОВО: файл у тебя в личке от бота VertexSMP" if dm and req("POST", f"/channels/{dm['id']}/messages", raw, "multipart/form-data; boundary=" + b) else "Собрал, но отправить в личку не вышло")
main()
