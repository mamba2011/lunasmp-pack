# Объявление об изменениях для администрации — в стафф-канал «объявления» (раздел с инструктажем). Аргумент preview — в канал бота.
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
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (news, 1.0)"})
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
A1 = 'Уважаемая администрация! Мы перестраиваем работу команды. Ниже всё, что меняется, прочитайте внимательно.\n\n## Состав\n• Все хелперы и модераторы снимаются с должностей. **Это не связано с вашей работой или активностью:** правила и порядок работы сильно изменились, и мы хотим, чтобы каждый начал с полного ознакомления, на равных условиях.\n• Новых сотрудников принимает только **Куратор администрации**. Он обучает, ведёт и руководит ими.\n• Новички получают роль Модератора с пометкой **Академик** и проходят обучение в **Академии**. Повышение — только после одобрения Куратора, ни одного варна и устного экзамена.\n\n## Как вернуться в команду\n**1.** Подайте заявку: ⟨📖⟩-подать-заявку → «Создать обращение» → «Анкета в команду».\n**2.** Мы проверяем заявки.\n**3.** Общий обзвон: в назначенное время все приходят в голосовой канал, собеседуем по очереди.\n**4.** После обзвона решаем, кого принимаем.\nНе можете прийти — напишите Куратору лично **минимум за 5 часов** и предложите своё время.\n\n## Общение с игроками\n• Мат и грубая лексика запрещены **всегда**.\n• «Ты» или «вы» — на ваш выбор. Обязательного «вы» больше нет.\n'
A2 = '## Новые правила работы\n• **Наказание = доказательства.** После каждого бана или мута бот создаёт пост в ⟨♦️⟩-логи-наказаний. За **12 часов** прикрепите 2 скриншота: нарушение и доказательство. Без них — автоматический варн.\n• **Варны** теперь ведёт бот в ⟨⚠️⟩-варны: счёт 1/3, 2/3, 3/3. На 3/3 — решение о снятии.\n• **Контроль.** Все команды, наказания, выдача вещей, креатив и время в игре записываются. Каждое воскресенье старшие получают отчёт по каждому.\n• Админ-команды не для себя: креатив, godmode, /enchant, /give себе и PvP с правами запрещены.\n\n## Новые инструменты\n• ⟨🔍⟩-на-проверку — кнопка «Создать проверку» или сообщение `Ник подозрение`. Модераторы и выше получают пинг, свободный берёт проверку и отмечает итог.\n• ⟨🤖⟩-ии-помощник — личный канал с ИИ: правила, сроки, разбор скриншотов с проверок.\n• Обращения: «Забрать» — пишешь только ты, закрываешь через «Проблема решена», игрок ставит оценку.\n\n## Изменения в правилах сервера\n• 3.8 — защита новичка: нельзя лезть в чужие бои и подбирать вещи погибших.\n• Читы: использование **7 суток** (при признании 5), хранение **3** (при признании 1), отказ от проверки **7**.\n• Новый список запрещённых модов — в ⟨❗⟩-правила.\n\nСпасибо каждому за работу. Вопросы — Куратору или в ⟨💬⟩-обсуждения.\n\nС уважением,\nРуководство Vertex SMP\n'
mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
chans = req("GET", f"/guilds/{GUILD}/channels")
if mode == "preview":
    ch_id = PREVIEW; ping = "(предпросмотр, без пингов)"
else:
    ins = next((c for c in chans if c["type"] == 0 and "инструктаж" in c["name"].lower()), None)
    ch = next((c for c in chans if "объявлен" in c["name"].lower() and ins and c.get("parent_id") == ins.get("parent_id")), None)
    if not ch: sys.exit("стафф-канал объявлений не найден")
    ch_id = ch["id"]
    cfg = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
    sw = cfg.get("staff_watch", {})
    roles = sorted({str(x) for x in sw.get("staff_role_ids", []) + sw.get("senior_role_ids", [])})
    ping = " ".join(f"<@&{r}>" for r in roles)
req("POST", f"/channels/{ch_id}/messages", {"content": ping, "allowed_mentions": {"parse": ["roles"]},
    "embeds": [{"title": "Изменения в администрации Vertex SMP", "description": A1, "color": 0x7B5CFF}]})
req("POST", f"/channels/{ch_id}/messages", {"embeds": [{"description": A2, "color": 0x7B5CFF, "footer": {"text": "Vertex SMP · 05.12.2026"}}]})
print("отправлено в", ch_id)
