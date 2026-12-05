# Второй пост в changelog (05.12). preview — в канал бота, publish — в ⟨🔧⟩-changelog с @everyone.
import json, os, re, sys, urllib.request
GUILD = "1485717760544870484"; PREVIEW = "1577076307009863782"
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
def req(method, path, body=None):
    r = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (cl2, 1.0)"})
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
TEXT = '## Changelog · 05.12\n\n**Правила:**\n- Правила полностью обновлены, их теперь публикует бот Vertex в ⟨❗⟩-правила.\n- Новый список запрещённых модов для версий 1.21.11–26.3.\n- Новые сроки за читы: использование — 7 суток (при признании 5), хранение — 3 суток (при признании 1), отказ от проверки или выход во время неё — 7 суток.\n- Новый пункт 3.8: под защитой новичка нельзя вмешиваться в чужие бои и подбирать вещи погибших.\n- Новый пункт 1.9: наказание можно обжаловать в течение 72 часов через обращение.\n\n**Игра:**\n- Ад открыт.\n\n**Для администрации:**\n- Академия — отдельный раздел для обучения новых сотрудников.\n- Очередь проверок на читы с кнопками «Взять проверку» и итогом проверки.\n- Личный ИИ-помощник для каждого сотрудника: правила, сроки, разбор скриншотов с проверок.\n- Варны администрации теперь ведёт бот, счёт 1/3, 2/3, 3/3.\n- Проверки на читы записываются, запись хранится 72 часа.\n\n@everyone\n'
mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
chans = req("GET", f"/guilds/{GUILD}/channels")
if mode == "preview":
    ch_id, text, am = PREVIEW, TEXT.replace("@everyone", "(предпросмотр, без @everyone)"), {"parse": []}
else:
    ch = next((c for c in chans if c["type"] in (0, 5) and "changelog" in c["name"].lower()), None)
    if not ch: sys.exit("канал changelog не найден")
    ch_id, text, am = ch["id"], TEXT, {"parse": ["everyone"]}
req("POST", f"/channels/{ch_id}/messages", {"content": text, "allowed_mentions": am})
print("отправлено в", ch_id)
