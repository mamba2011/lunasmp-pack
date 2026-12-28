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
GAME = """✏️ **Обновление Vertex SMP:**

**Игра:**

- **Новый сезон Strength:**
  - У каждой силы есть пассивный навык и ультимейт. Чтобы их открыть, копите единицы силы.
- **Открытие измерений:**
  - **Ад** — **3 января**, воскресенье, **18:00 МСК**.
  - **Энд** — **9 января**, суббота, **18:00 МСК**.
- **Добавлены 3 новые силы:**
  - **Кирка:** Спешка, пока кирка в руке. Ультимейт копает сразу целую область.
  - **Зачарователь:** выше шанс на максимальные чары и Починку.
  - **Маг:** полезные зелья действуют дольше, вредные меньше. Ультимейт создаёт облако, которое усиливает вас и иссушает врагов.
- **Переработаны прежние силы:**
  - **Трезубец:** отключает щиты, в ультимейте криты призывают молнию.
  - **Меч:** комбо делает следующие удары критическими, в ультимейте вы берёте второй меч.
  - **Топор:** серия критов оглушает врага.
  - **Щит:** ультимейт даёт временное бессмертие и отбрасывает врагов.
  - **Лук:** стрелы накладывают дебаффы, ультимейт создаёт паутину.
  - **Арбалет:** стрелы пробивают щиты и могут поджечь.
  - **Булава:** быстрее перезаряжается, в ультимейте бьёт без задержки.
  - **Копьё:** бьёт со скоростью меча, ультимейт — мощный рывок вперёд.
  - **Броня:** алмазная становится незеритовой, в ультимейте вас не отбросить."""
TEXT = """**Discord:**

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

@everyone"""
cmd = " ".join(sys.argv[1:])
PARTS = {"post": [GAME, TEXT], "game": [GAME + "\n\n@everyone"], "discord": ["✏️ " + TEXT]}
if cmd not in PARTS: print(GAME + "\n\n" + TEXT + "\n\nЭто просмотр. Опубликовать: seasonpost game (только игра) | discord (только Discord) | post (всё)"); sys.exit()
me = req("GET", "/users/@me")["id"]
ch = next(c for c in req("GET", f"/guilds/{GUILD}/channels") if c["type"] in (0, 5) and "changelog" in c["name"].lower())
old = [m.get("content") or "" for m in req("GET", f"/channels/{ch['id']}/messages?limit=20")]
for mark, name in (("Новый сезон Strength:", "про игру"), ("Анкеты в команду:", "про Discord")):
    if any(mark in t for t in old) and any(mark in t for t in PARTS[cmd]): sys.exit(f"Пост {name} уже есть в changelog, второй раз не публикую")
for t in PARTS[cmd]:
    req("POST", f"/channels/{ch['id']}/messages", {"content": t, "allowed_mentions": {"parse": ["everyone"] if "@everyone" in t else []}})
print("ГОТОВО: опубликовано в", ch["name"])
