# Пункт 2.7: вместо банов — мут 1 час. Правит embed правил и пишет пост в changelog.
# Без аргументов — только показывает. С "apply" — меняет. "ping" — пост в changelog с @everyone.
import json, os, re, sys, time, urllib.request, urllib.error
RULES = "1493002900954419276"; GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"
BASE = os.path.expanduser("~/apps/lunasmp-bot")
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
H = {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (rule27, 1.0)", "Content-Type": "application/json"}
def req(method, path, body=None):
    for _ in range(5):
        r = urllib.request.Request(API + path, method=method, headers=H, data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            raise
APPLY = "apply" in sys.argv; NEW = "мут 1 час."
me = req("GET", "/users/@me")["id"]; done = False
for m in req("GET", f"/channels/{RULES}/messages?limit=50"):
    if m["author"]["id"] != me: continue
    for i, e in enumerate(m.get("embeds") or []):
        d = e.get("description") or ""
        mm = re.search(r"2\.7(?:(?!\*\*2\.8|\n\s*\*\*2\.\d).)*?Наказание[^\n:]*:\**\s*([^\n]*)", d, re.S)
        if not mm: continue
        old = mm.group(1)
        print("Сообщение:", m["id"], "| было:", old)
        if old.strip().startswith("мут 1 час"):
            print("Уже исправлено."); done = True; break
        nd = d[:mm.start(1)] + NEW + d[mm.end(1):]
        print("станет:", NEW)
        if APPLY:
            embs = m["embeds"]; ne = {k: embs[i][k] for k in ("title", "color", "footer", "image", "thumbnail", "author", "fields") if k in embs[i]}
            ne["description"] = nd; embs = embs[:i] + [ne] + embs[i + 1:]
            req("PATCH", f"/channels/{RULES}/messages/{m['id']}", {"embeds": embs}); print("ГОТОВО: правила обновлены")
        done = True; break
    if done: break
if not done: print("Не нашёл пункт 2.7 в сообщениях бота в канале правил — правила не тронуты.")

ch = next((c for c in req("GET", f"/guilds/{GUILD}/channels") if c["type"] in (0, 5) and "changelog" in c["name"].lower()), None)
POST = ("## Изменение правил: пункт 2.7\n"
        "Грубые оскорбления (в том числе родных и администрации) теперь наказываются **мутом на 1 час** вместо бана.\n"
        "Бан за одно слово — это слишком: хотим, чтобы за сорвавшееся сообщение человек остывал в муте, а не терял игру.\n"
        "-# Систематические оскорбления и травля по-прежнему разбирает администрация.")
if "ping" in sys.argv: POST = "@everyone\n" + POST
print("\nchangelog:", ch["name"] if ch else "НЕ НАЙДЕН"); print(POST)
if APPLY and ch:
    req("POST", f"/channels/{ch['id']}/messages", {"content": POST, "allowed_mentions": {"parse": ["everyone"] if "ping" in sys.argv else []}})
    print("ГОТОВО: пост в changelog отправлен")
if not APPLY: print("\nПредпросмотр. Чтобы применить: rule27 apply  (с пингом всех: rule27 apply ping)")
