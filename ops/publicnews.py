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
A1 = 'Ребята, за последние дни мы сильно переделали сервер и Discord. Рассказываем, что поменялось.\n\n**Ад открыт**\nМожно идти за обломками и крепостями. Энд откроем 12 декабря в 17:00 по МСК, так что готовьте снаряжение заранее.\n\n**Правила**\nМы обновили правила, они уже лежат в ⟨❗⟩-правила. Самое важное:\n• появился новый список запрещённых модов;\n• за читы теперь бан на 7 суток, за хранение чита на компьютере на 3 суток, а если уйти с проверки, тоже 7;\n• защита новичка нужна, чтобы спокойно освоиться. Лезть с ней в чужие драки и собирать чужие вещи нельзя;\n• если не согласен с наказанием, у тебя есть 72 часа на апелляцию. Проверки на читы мы записываем, так что спорный случай всегда можно пересмотреть.\n'
A2 = '**Тикеты**\nСтарые тикеты убрали, вместо них в ⟨📖⟩-подать-заявку теперь новая система. Там есть ответы на частые вопросы, а если нужен живой человек, бот проведёт тебя по форме: жалоба, баг, возврат вещей или предложение. Когда кто-то из администрации возьмёт твоё обращение, придёт уведомление. В конце ты сам подтверждаешь, что вопрос решён, и можешь поставить оценку.\nЕсли вопрос простой, спроси бота Vertex в ⟨❓⟩-вопрос-ответ, он отвечает в любое время.\n\n**Набор в администрацию**\nМы собираем администрацию заново и открываем набор. Заполни «Анкету в команду» в ⟨📖⟩-подать-заявку. Потом будет обзвон, а тех, кого возьмём, ждёт обучение в Академии.\n\n**По мелочи**\n• урон булавы ограничен 19 HP за удар;\n• фарленды начинаются на 25 000 блоков и идут до 36 000;\n• свои крафты можно посмотреть командой /recipes;\n• все технические изменения теперь пишем в ⟨🔧⟩-changelog;\n• бот сам удаляет спам, рекламу, скам-ссылки и слив личных данных.\n\nВсем хорошей игры, ждём на сервере.\n**Vertex-smp.ru**\n'
mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
PUBLIC = "1504506223243038883"
if mode == "preview":
    ch_id, content, am = PREVIEW, "(предпросмотр, без @everyone)", {"parse": []}
else:
    ch_id, content, am = PUBLIC, "@everyone", {"parse": ["everyone"]}
req("POST", f"/channels/{ch_id}/messages", {"content": content, "allowed_mentions": am,
    "embeds": [{"title": "Большое обновление Vertex", "description": A1, "color": 0x7B5CFF}]})
req("POST", f"/channels/{ch_id}/messages", {"embeds": [{"description": A2, "color": 0x7B5CFF, "footer": {"text": "Vertex SMP · 05.12.2026"}}]})
print("отправлено в", ch_id)
