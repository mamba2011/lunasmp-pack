# Общее объявление об изменениях для всех игроков — в публичный ⟨📝⟩-объявления с @everyone. preview — в канал бота.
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
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (pubnews, 1.0)"})
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
A1 = 'Мы много поработали над сервером и Discord. Вот всё, что изменилось для каждого игрока.\n\n## Правила\nПравила полностью обновлены — прочитайте их в ⟨❗⟩-правила. Главное:\n• **Новый список запрещённых модов** для версий 1.21.11–26.3.\n• **Читы:** использование — 7 суток (при признании 5), хранение — 3 суток (при признании 1), отказ от проверки или выход с сервера во время неё — 7 суток.\n• **Защита новичка (3.8):** под защитой нельзя вмешиваться в чужие бои и подбирать вещи погибших.\n• **Обжалование (1.9):** любое наказание можно обжаловать в течение **72 часов** через обращение. Проверки на читы записываются.\n\n## Игра\n• **Ад открыт.** **Энд** откроется **12 декабря в 17:00 МСК**.\n• Урон булавы ограничен — не больше 19 HP за удар.\n• «Заговор огня» запрещён до открытия Ада.\n• Фарленды — на расстоянии 25 000–36 000 блоков.\n• Кастомные крафты — команда /recipes.\n'
A2 = '## Поддержка\n• **Новая система обращений** в ⟨📖⟩-подать-заявку: готовые ответы на частые вопросы и пошаговая форма — жалоба, баг или возврат ресурсов, предложение, анкета в команду.\n• Когда ваше обращение берёт специалист, вы получите уведомление. После решения вы сами подтверждаете, что вопрос закрыт, и оцениваете работу администрации.\n• Помощник **Vertex** в ⟨❓⟩-вопрос-ответ отвечает по правилам, крафтам и серверу.\n\n## Администрация\n• Мы полностью перестраиваем администрацию и **открываем набор**. Хотите в команду — подайте «Анкету в команду» в ⟨📖⟩-подать-заявку. После отбора — общий обзвон и обучение в Академии.\n• Работа администрации теперь под строгим контролем: каждое наказание — только с доказательствами, все действия записываются.\n\n## Discord\n• Канал ⟨🔧⟩-changelog — все технические изменения.\n• Автоматическая защита чата от спама, рекламы, скам-ссылок и слива личных данных.\n\nСпасибо, что играете с нами. Увидимся на Vertex!\n\n**Vertex-smp.ru**\n'
mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
PUBLIC = "1504506223243038883"
if mode == "preview":
    ch_id, content, am = PREVIEW, "(предпросмотр, без @everyone)", {"parse": []}
else:
    ch_id, content, am = PUBLIC, "@everyone", {"parse": ["everyone"]}
req("POST", f"/channels/{ch_id}/messages", {"content": content, "allowed_mentions": am,
    "embeds": [{"title": "Большое обновление Vertex SMP", "description": A1, "color": 0x7B5CFF}]})
req("POST", f"/channels/{ch_id}/messages", {"embeds": [{"description": A2, "color": 0x7B5CFF, "footer": {"text": "Vertex SMP · 05.12.2026"}}]})
print("отправлено в", ch_id)
