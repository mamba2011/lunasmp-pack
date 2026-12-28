# Пост «Обновление Vertex SMP» (сезон Strength, ИИ в обращениях) в changelog. Без post — только показать.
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
H = {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (seasonpost, 1.0)", "Content-Type": "application/json"}
def req(method, path, body=None):
    for _ in range(5):
        r = urllib.request.Request(API + path, method=method, headers=H, data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            raise
TEXT = """✏️ **Обновление Vertex SMP:**

- **Сезон Strength:**
  - **12 сил:** трезубец, меч, топор, щит, лук, арбалет, булава, копьё, броня, кирка, зачарователь и маг. У каждой свой пассивный навык и ультимейт.
  - **Ад** откроется **3 января**, в воскресенье, в **18:00 МСК**.
  - **Энд** откроется **9 января**, в субботу, в **18:00 МСК**.
- **Обращения:**
  - Первым теперь отвечает ИИ-помощник, ждать администратора ради простого вопроса не нужно.
  - Не помогло — нажмите «Позвать администратора».
  - Можно дописывать и присылать скриншоты, помощник их учитывает.
  - Закрытые обращения удаляются через 12 часов.
- **Анкеты в команду:**
  - Помощник сразу задаёт вопросы по анкете и передаёт её старшей администрации.
  - Пустую или несерьёзную анкету он может отклонить. Не согласны — позовите администратора кнопкой.
  - В команду принимает только администрация.
- **Вопрос-ответ:**
  - Помощник знает силы нового сезона и даты открытия Ада и Энда.
  - Отвечает только на вопросы о сервере.

@everyone"""
if sys.argv[1:] != ["post"]: print(TEXT + "\n\nЭто просмотр. Опубликовать: seasonpost post"); sys.exit()
me = req("GET", "/users/@me")["id"]
ch = next(c for c in req("GET", f"/guilds/{GUILD}/channels") if c["type"] in (0, 5) and "changelog" in c["name"].lower())
if any(m["author"]["id"] == me and "Сезон Strength:" in (m.get("content") or "") for m in req("GET", f"/channels/{ch['id']}/messages?limit=20")): sys.exit("Этот пост уже опубликован")
req("POST", f"/channels/{ch['id']}/messages", {"content": TEXT, "allowed_mentions": {"parse": ["everyone"]}})
print("ГОТОВО: новый пост с @everyone в", ch["name"])
