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
TEXT = """✏️ **Что изменилось в Discord:**

- **Обращения:**
  - Первым отвечает ИИ-помощник, обычно за пару минут. Он тегнет вас, когда ответит.
  - Помощник понимает скриншоты. Можно дописывать несколькими сообщениями, он дождётся и прочитает всё.
  - Не помогло — нажмите **«Позвать администратора»**. Он придёт и уже увидит краткую суть.
  - Вопрос решён — закройте обращение кнопкой **«Помогло, закрыть»**.
  - Закрытые обращения удаляются через **12 часов**.
- **Анкеты в команду:**
  - Помощник сразу задаёт вопросы по анкете. Отвечайте подробно: ваши ответы увидит старшая администрация.
  - Пустую или несерьёзную анкету он может отклонить. Не согласны — позовите администратора кнопкой.
  - В команду по-прежнему принимают только люди.
- **Вопрос-ответ:**
  - Помощник знает новый сезон, все 12 сил, каналы и состав администрации.
  - Отвечает только на вопросы о Vertex SMP.
- **Чат:**
  - Спам, скам-ссылки, приглашения на чужие серверы и массовые упоминания блокируются автоматически.
  - За грубые оскорбления (пункт 2.7) теперь **мут на 1 час** вместо бана.
- **Сезон Strength:**
  - **Ад** откроется **3 января** в **18:00 МСК**, **Энд** — **9 января** в **18:00 МСК**.

@everyone"""
if sys.argv[1:] != ["post"]: print(TEXT + "\n\nЭто просмотр. Опубликовать: seasonpost post"); sys.exit()
me = req("GET", "/users/@me")["id"]
ch = next(c for c in req("GET", f"/guilds/{GUILD}/channels") if c["type"] in (0, 5) and "changelog" in c["name"].lower())
if any(m["author"]["id"] == me and "Что изменилось в Discord:" in (m.get("content") or "") for m in req("GET", f"/channels/{ch['id']}/messages?limit=20")): sys.exit("Этот пост уже опубликован")
req("POST", f"/channels/{ch['id']}/messages", {"content": TEXT, "allowed_mentions": {"parse": ["everyone"]}})
print("ГОТОВО: новый пост с @everyone в", ch["name"])
