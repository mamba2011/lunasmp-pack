# Перевыпуск поста про пункт 2.7 в changelog в стиле GTA5RP с @everyone (старый пост бота удаляется).
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot")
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
H = {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (rule27post, 1.0)", "Content-Type": "application/json"}
def req(method, path, body=None):
    for _ in range(5):
        r = urllib.request.Request(API + path, method=method, headers=H, data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            raise
TEXT = """✏️ **Изменения в правилах:**

- **Пункт 2.7 — грубые оскорбления:**
  - Наказание смягчено: вместо бана на 1–3 суток теперь **мут на 1 час**.
  - Касается грубых оскорблений игроков, администрации и родственников.
  - Систематические оскорбления и травлю по-прежнему разбирает администрация.
- Полный текст правил — в канале правил и на vertex-smp.ru.

@everyone"""
me = req("GET", "/users/@me")["id"]
ch = next(c for c in req("GET", f"/guilds/{GUILD}/channels") if c["type"] in (0, 5) and "changelog" in c["name"].lower())
for m in req("GET", f"/channels/{ch['id']}/messages?limit=20"):
    if m["author"]["id"] == me and "пункт 2.7" in (m.get("content") or "") and "Изменения в правилах" not in m["content"]:
        req("DELETE", f"/channels/{ch['id']}/messages/{m['id']}"); print("старый пост удалён")
req("POST", f"/channels/{ch['id']}/messages", {"content": TEXT, "allowed_mentions": {"parse": ["everyone"]}})
print("ГОТОВО: новый пост с @everyone в", ch["name"])
