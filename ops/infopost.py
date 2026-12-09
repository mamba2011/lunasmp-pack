# Обновляет сообщение бота в канале «информация»: полная информация о сервере, сайт, вики, соцсети.
# Ссылки на соцсети передаются аргументами: tt=… yt=… tg=… (что не передано — не показывается).
# Без apply — предпросмотр в «логи-бота». С apply — правит сообщение в «информации».
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; LOG = "1577076307009863782"
BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
ARGS = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
APPLY = "apply" in sys.argv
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
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (info, 1.0)"})
    for a in range(5):
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); return json.loads(t) if t else {}
        except urllib.error.HTTPError as e:
            txt = e.read()
            if e.code == 429: time.sleep(float(json.loads(txt).get("retry_after", 2)) + 0.5); continue
            print("ошибка", e.code, txt[:200]); return None
chans = req("GET", f"/guilds/{GUILD}/channels")
emo = {e["name"]: e for e in req("GET", f"/guilds/{GUILD}/emojis") or []}
def E(n):
    e = emo.get(n)
    return f"<{'a' if e.get('animated') else ''}:{n}:{e['id']}> " if e else ""
def ch(word):
    c = next((c for c in chans if c["type"] in (0, 5, 15) and word in c["name"]), None)
    return f"<#{c['id']}>" if c else None
SITE = "https://vertex-smp.ru"; WIKI = SITE + "/wiki.html"
DISC = ARGS.get("ds", "https://discord.gg/vertex-smp")
social = []
if ARGS.get("tt"): social.append(f"{E('vxs_video')}**TikTok** — {ARGS['tt']}")
if ARGS.get("yt"): social.append(f"{E('vxs_live')}**YouTube** — {ARGS['yt']}")
if ARGS.get("tg"): social.append(f"{E('vxs_news')}**Telegram** — {ARGS['tg']}")
social.append(f"{E('vxs_chat')}**Discord** — {DISC}")
links = [x for x in [
    ("Правила игры", ch("правила-игры")), ("Правила Discord", ch("правила-дискорда")), ("Объявления", ch("объявления")),
    ("Роли", ch("роли")), ("Подать заявку или жалобу", ch("подать-заявку")), ("Вопрос — ответ", ch("вопрос-ответ")), ("Главный чат", ch("главный-чат"))] if x[1]]
fields = [
 {"name": f"{E('vx_pyramid')}Как начать играть", "value": "**IP:** `vertex-smp.ru`\n**Версия:** Java Edition 1.21.11\n**Режим:** ванильное выживание (SMP)\nЗайди с любого лаунчера, никаких модпаков не нужно.", "inline": False},
 {"name": f"{E('vxs_site')}Сайт и вики", "value": f"**[vertex-smp.ru]({SITE})** — всё о сервере в одном месте\n**[Вики]({WIKI})** — правила, команды, разрешённые и запрещённые моды, ответы на частые вопросы\n**[Форум]({SITE}/forum.html)** — жалобы, апелляции, баги и идеи", "inline": False},
 {"name": f"{E('vxs_follow')}Мы в соцсетях", "value": "\n".join(social), "inline": False},
 {"name": f"{E('vxs_link')}Полезные каналы", "value": "\n".join(f"› {n}: {c}" for n, c in links) or "—", "inline": False},
 {"name": f"{E('vx_shield')}Нужна помощь?", "value": f"Нарушение, баг или вопрос к администрации — создай обращение в {ch('подать-заявку') or 'канале заявок'}.\nНаказание можно обжаловать в течение 72 часов.\nАдминистрация **никогда** не просит пароли, коды и оплату в личных сообщениях.", "inline": False},
]
emb = {"title": "Добро пожаловать на Vertex SMP™!", "color": 0x7B5CFF,
       "description": "Ванильный SMP-сервер с честной игрой, живым сообществом и активной администрацией. Ниже — всё, что нужно, чтобы начать.",
       "fields": fields, "footer": {"text": "Vertex SMP™ · vertex-smp.ru · актуальная информация всегда на сайте"}}
info = next((c for c in chans if c["type"] == 0 and "информация" in c["name"]), None)
me = req("GET", "/users/@me")["id"]
msg = None
if info:
    for m in req("GET", f"/channels/{info['id']}/messages?limit=50") or []:
        if m["author"]["id"] == me and m.get("embeds") and "Добро пожаловать" in (m["embeds"][0].get("title") or ""): msg = m; break
if msg and msg["embeds"][0].get("image", {}).get("url"): emb["image"] = {"url": msg["embeds"][0]["image"]["url"]}
if not APPLY:
    req("POST", f"/channels/{LOG}/messages", {"content": "Предпросмотр сообщения для «информации»:", "embeds": [emb]})
    print("Предпросмотр отправлен в логи-бота.", "Найдено сообщение для замены." if msg else "Старое сообщение бота не найдено — при apply будет новое.")
    print("Соцсети:", ", ".join(k for k in ("tt", "yt", "tg") if ARGS.get(k)) or "не переданы (tt=… yt=… tg=…)")
    sys.exit()
if msg: req("PATCH", f"/channels/{info['id']}/messages/{msg['id']}", {"embeds": [emb]}); print("Сообщение в «информации» обновлено.")
else: req("POST", f"/channels/{info['id']}/messages", {"embeds": [emb]}); print("Сообщение в «информации» опубликовано.")
