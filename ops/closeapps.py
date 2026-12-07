# Закрывает тикеты «Анкета в команду» с ОТКАЗОМ: пишет кандидату причину отказа, помечает карточку «Закрыто»,
# переименовывает канал ticket-… в closed-…, кандидат может читать, но не писать. Каналы НЕ удаляются.
# Без аргументов: предпросмотр. С аргументом apply: выполнить.
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"
BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
APPLY = len(sys.argv) > 1 and sys.argv[1] == "apply"
OK = ("Здравствуйте! Поздравляем, вы допущены к обзвону в администрацию Vertex SMP. Дата, время и голосовой канал будут в объявлении. "
      "Если не сможете прийти, напишите Куратору администрации в личные сообщения не позднее чем за 5 часов до обзвона. Заявка закрыта, удачи на обзвоне!")
NO = {
 1037: "Здравствуйте! Спасибо за заявку. К сожалению, в этот раз мы не можем допустить вас к обзвону: в анкете не указано, на каких проектах вы работали, а ответы получились очень короткими. Также просим не торопить администрацию частыми упоминаниями, ответ приходит всем одновременно. Будем рады видеть вашу заявку в следующем наборе, если вы заполните анкету подробнее.",
 1043: "Здравствуйте! Спасибо за заявку. В этот раз мы не можем допустить вас к обзвону. Для работы в администрации важна стабильность, а в анкете вы указали, что можете не заходить на сервер, и не смогли назвать причину, почему стоит выбрать именно вас. Будем рады новой заявке в следующем наборе.",
 1045: "Здравствуйте! Спасибо за заявку и за то, что давно играете на сервере. В этот раз мы не можем допустить вас к обзвону: в анкете нет конкретного опыта модерации, а ответы получились общими. Попробуйте подать заявку в следующем наборе и расскажите подробнее, что вы уже умеете.",
 1047: "Здравствуйте. Мы рассмотрели вашу заявку и не можем допустить вас к обзвону. Сотрудники администрации должны общаться вежливо в любой ситуации, а в этом тикете были грубые выражения и оскорбления в адрес другого участника.",
 1070: "Здравствуйте! Спасибо за заявку. В этот раз мы не можем допустить вас к обзвону: анкета заполнена не полностью, на вопрос «почему стоит выбрать именно вас» нет ответа. Если хотите вернуться в команду, пожалуйста, подайте заявку заново в следующем наборе и заполните все пункты.",
 1072: "Здравствуйте! Спасибо за заявку. В этот раз мы не можем допустить вас к обзвону: ответы в анкете очень короткие, и по ним сложно понять ваш опыт и мотивацию. Будем рады новой заявке в следующем наборе, если вы расскажете о себе подробнее.",
}
ADMIT = {1038, 1040, 1046, 1049, 1050, 1051, 1066, 1067, 1071, 1073}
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
                               headers={"Authorization": "Bot " + T, "User-Agent": "VertexBot (close, 1.0)", "Content-Type": "application/json"})
    for a in range(6):
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); time.sleep(0.5); return json.loads(t) if t else {}
        except urllib.error.HTTPError as e:
            txt = e.read()
            if e.code == 429 and a < 5:
                ra = float(json.loads(txt).get("retry_after", 2))
                print(f"    жду {ra:.0f} сек (лимит Discord)"); time.sleep(ra + 0.5); continue
            print(f"    ошибка {e.code} {method} {path}: {txt[:200].decode('utf-8','ignore')}"); return None
me = req("GET", "/users/@me")["id"]
done = 0
for c in sorted(req("GET", f"/guilds/{GUILD}/channels"), key=lambda c: int(c["id"])):
    if c.get("type") != 0 or not re.match(r"(ticket|closed)-", c["name"]): continue
    msgs = req("GET", f"/channels/{c['id']}/messages?after=0&limit=20") or []
    card = next((m for m in sorted(msgs, key=lambda m: int(m["id"])) if m["author"]["id"] == me and m.get("embeds") and re.search(r"Обращение #\d+", m["embeds"][0].get("title") or "")), None)
    if not card: continue
    e = card["embeds"][0]; num = int(re.search(r"#(\d+)", e["title"]).group(1))
    if num not in NO: continue  # закрываем только отказы, допущенные остаются открытыми
    f = {x["name"]: x["value"] for x in e.get("fields", [])}
    uid = re.search(r"<@!?(\d+)>", f.get("Игрок", "")); uid = uid.group(1) if uid else None
    text = OK if num in ADMIT else NO[num]
    verdict = "допущен к обзвону" if num in ADMIT else "отказ"
    newname = re.sub(r"^ticket-", "closed-", c["name"])
    print(f"#{num} {f.get('Ник в Minecraft','?'):<18} {verdict:<18} канал {c['name']} -> {newname}")
    if not APPLY: continue
    req("POST", f"/channels/{c['id']}/messages", {"content": (f"<@{uid}> " if uid else "") + text, "allowed_mentions": {"users": [uid] if uid else []}})
    ne = {k: e[k] for k in ("title", "description", "color", "timestamp") if k in e}
    for k in ("footer", "author", "thumbnail", "image"):
        if e.get(k): ne[k] = {kk: vv for kk, vv in e[k].items() if kk in ("text", "icon_url", "name", "url")}
    fields = []
    for x in e.get("fields", []):
        x = {"name": x["name"], "value": x["value"], "inline": x.get("inline", False)}
        if x["name"] == "Статус": x["value"] = "🔒 Закрыто"
        if x["name"] == "Закрыто": x["value"] = f"<t:{int(time.time())}:f>"
        if x["name"] == "Причина": x["value"] = "Допущен к обзвону" if num in ADMIT else "Отказ, причина в тикете"
        fields.append(x)
    ne["fields"] = fields; ne["color"] = 0x95A5A6
    req("PATCH", f"/channels/{c['id']}/messages/{card['id']}", {"embeds": [ne], "components": []})
    if uid: req("PUT", f"/channels/{c['id']}/permissions/{uid}", {"type": 1, "allow": str(1024 | 65536), "deny": str(2048)})
    if newname != c["name"]: req("PATCH", f"/channels/{c['id']}", {"name": newname})
    done += 1
print(f"\nЗакрыто: {done}" if APPLY else "\nЭто предпросмотр. Чтобы закрыть, запусти с аргументом apply. Каналы не удаляются.")
