# Только чтение: все анкеты в Discord Support (с 30.12.2026) одним файлом в личку Mambyx. ИИ и его лимиты не использует.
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
    h = {"Authorization": "Bot " + T, "User-Agent": "VertexBot (supscan, 1.0)"}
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
def history(ch):
    out, before = [], ""
    for _ in range(5):
        ms = req("GET", f"/channels/{ch}/messages?limit=100{before}") or []; out += ms
        if len(ms) < 100: break
        before = "&before=" + ms[-1]["id"]
    return out[::-1]
def body(m):
    t = [m.get("content") or ""]
    for e in m.get("embeds") or []: t += [e.get("title") or "", e.get("description") or ""] + [f"{f['name']}: {f['value']}" for f in e.get("fields") or []]
    t += [f"[файл: {x['filename']}]" for x in m.get("attachments") or []]
    return "\n".join(x for x in t if x)
def main():
    chans = req("GET", f"/guilds/{GUILD}/channels") or sys.exit("Discord не ответил"); roles = {r["id"]: r["name"] for r in req("GET", f"/guilds/{GUILD}/roles") or []}
    th = (req("GET", f"/guilds/{GUILD}/threads/active") or {}).get("threads", []); pun = [t for t in th if t.get("parent_id") == PUN]; before = ""
    for _ in range(10):
        d = req("GET", f"/channels/{PUN}/threads/archived/public?limit=100{before}") or {}; x = d.get("threads", []); pun += x
        if not x or not d.get("has_more"): break
        before = "&before=" + x[-1]["thread_metadata"]["archive_timestamp"].replace("+", "%2B")
    out, n, other = [], 0, []
    for c in sorted(chans, key=lambda c: int(c["id"])):
        if c.get("type") != 0 or not re.match(r"(ticket|closed)-", c["name"]) or "Анкета" not in (c.get("topic") or "") or when(c["id"]) < SINCE: continue
        ms = history(c["id"]); uid = re.search(r"\((\d{15,21})\)", c["topic"]); uid = uid[1] if uid else None; num = re.search(r"#(\d+)", c["topic"])
        mine = "\n".join(body(m) for m in ms[:1]) + "\n".join(body(m) for m in ms if m["author"]["id"] == uid)
        sup = bool(re.search(r"support|суппорт|сапп?орт|поддержк|саппот", mine, re.I))
        if not sup: other.append(c["name"])
        n += 1; mem = req("GET", f"/guilds/{GUILD}/members/{uid}") if uid else None
        nick = re.search(r"(?:ник[^:\n]*)[:\n]\s*`?([A-Za-z0-9_]{3,16})", mine, re.I); nick = nick[1] if nick else ""
        head = [f"#{num[1] if num else '?'} {c['name']} | подана {day(when(c['id']))} | " + ("В DISCORD SUPPORT" if sup else "роль Support в тексте НЕ найдена"), f"https://discord.com/channels/{GUILD}/{c['id']}"]
        if mem:
            u = mem["user"]; head.append(f"Discord: {u['username']} ({mem.get('nick') or u.get('global_name') or '-'}), аккаунт с {day(when(uid))[:10]}, на сервере с {day(datetime.fromisoformat(mem['joined_at']))[:10]}")
            head.append("Роли: " + (", ".join(roles.get(r, r) for r in mem["roles"]) or "нет"))
            if mem.get("communication_disabled_until"): head.append("Тайм-аут до: " + mem["communication_disabled_until"])
        else: head.append("Сейчас НЕ на Discord-сервере")
        cnt = req("GET", f"/guilds/{GUILD}/messages/search?author_id={uid}&limit=1") if uid else None
        if cnt and "total_results" in cnt: head.append(f"Сообщений в Discord всего: {cnt['total_results']}")
        keys = {k.lower() for k in (nick, (mem or {}).get("user", {}).get("username", "")) if len(k) > 2}; p = [t for t in pun if any(k in t["name"].lower() for k in keys)]
        head.append("Наказания (по нику в заголовке): " + ("; ".join(f"{t['name']} от {day(when(t['id']))[:10]}" for t in p) or "не нашёл"))
        out += ["=" * 70] + head + ["-" * 30]
        for m in ms: out.append(f"[{day(when(m['id']))}] " + ("КАНДИДАТ " if m["author"]["id"] == uid else "БОТ " if m["author"].get("bot") else "") + f"{m['author']['username']}:\n{body(m)}\n")
        for t in [t for t in th if t.get("parent_id") == c["id"]]:
            out.append(f"--- ветка «{t['name']}» ---")
            for m in history(t["id"]): out.append(f"[{day(when(m['id']))}] {m['author']['username']}:\n{body(m)}\n")
        print(f"  #{num[1] if num else '?'} {nick or (mem or {}).get('user', {}).get('username', '?')}: сообщений {len(ms)}" + ("" if sup else " (роль не указана)"))
    if not n: sys.exit("Анкет с 30 декабря не нашёл")
    data = "\n".join(out).encode(); dm = req("POST", "/users/@me/channels", json.dumps({"recipient_id": OWNER}).encode(), "application/json"); ok = 0; size = 8_000_000
    for i in range(0, len(data), size):
        b = uuid.uuid4().hex; raw = (f'--{b}\r\nContent-Disposition: form-data; name="payload_json"\r\nContent-Type: application/json\r\n\r\n' + json.dumps({"content": f"Анкеты в Discord Support: {n}. Скачай файл и отправь Claude."}) + f'\r\n--{b}\r\nContent-Disposition: form-data; name="files[0]"; filename="ankety_support_{i // size + 1}.txt"\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n').encode() + data[i:i + size] + f"\r\n--{b}--\r\n".encode()
        ok += bool(dm and req("POST", f"/channels/{dm['id']}/messages", raw, "multipart/form-data; boundary=" + b))
    print(f"ГОТОВО: {n} анкет, файл у тебя в личке от бота VertexSMP" if ok else "Собрал, но в личку отправить не вышло: открой личные сообщения для сервера и запусти ещё раз")
main()
