# Объявление о перестройке администрации для всех — в публичный ⟨📝⟩-объявления с @everyone. preview — в канал бота.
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
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (adminnews, 1.0)"})
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
A1 = 'Мы полностью перестраиваем администрацию Vertex. Все хелперы и модераторы снимаются с должностей.\n\nХотим сказать сразу: **это не из-за вашей работы или активности.** У нас сильно поменялись правила, порядок работы и сама структура команды. Поэтому мы хотим, чтобы каждый начал с нуля, спокойно разобрался во всём новом и был в равных условиях с остальными.\n\n**Куратор администрации**\nНовых сотрудников теперь принимает только Куратор администрации. Он же их обучает и ведёт дальше. Обучение проходит в Академии.\n\n**Как попасть в администрацию**\n**1.** Подайте заявку: ⟨📖⟩-подать-заявку → «Создать обращение» → «Анкета в команду».\n**2.** Мы просмотрим все заявки.\n**3.** Потом объявим общий обзвон. В назначенное время все заходят в голосовой канал, и мы по очереди собеседуем каждого.\n**4.** После обзвона решаем, кого берём.\n\nЕсли не получается прийти на обзвон, напишите Куратору в личку минимум за 5 часов и предложите своё время.\n\nПодать заявку может любой игрок, не только бывшая администрация.\n\nСпасибо всем, кто помогал серверу всё это время. Будем рады видеть вас снова в команде.\n\nРуководство Vertex SMP\n'
mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
PUBLIC = "1504506223243038883"
if mode == "preview":
    ch_id, content, am = PREVIEW, "(предпросмотр, без @everyone)", {"parse": []}
else:
    ch_id, content, am = PUBLIC, "@everyone", {"parse": ["everyone"]}
req("POST", f"/channels/{ch_id}/messages", {"content": content, "allowed_mentions": am,
    "embeds": [{"title": "Изменения в администрации Vertex SMP", "description": A1, "color": 0x7B5CFF}]})
print("отправлено в", ch_id)
