# Всё о Discord-сервере — в базу знаний помощника. Берёт данные с сервера, только то, что видят обычные игроки.
# dsinfo show — только показать; dsinfo — записать и перезапустить бота. Запускать заново после смены каналов или состава.
import json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot")
KB = os.path.join(BASE, "assets", "luna-knowledge.md"); A, B = "<!-- discord-info -->", "<!-- /discord-info -->"
STAFF = [("1485727606861988000", "Создатель"), ("1561367338085912597", "Совладелец"), ("1485727212920635512", "Главный админ"), ("1577241757052047400", "Куратор"),
         ("1485728166554239149", "Админ"), ("1561321125948952686", "Старший модератор"), ("1504525453208060015", "Модератор"), ("1504526467747545178", "Хелпер")]
NOTEXT = {"1493002900954419276", "1577253574252167269", "1504506223243038883"}   # правила и объявления помощник читает отдельно
VIEW, SEND, ADM = 1 << 10, 1 << 11, 1 << 3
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
def req(path):
    for _ in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (dsinfo, 1.0)"})) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            return None
def perms(ch, roles, held):
    """Права обычного игрока: @everyone и роли, которые есть почти у всех."""
    p = 0
    for r in held: p |= int(roles[r]["permissions"])
    ow = {o["id"]: o for o in ch.get("permission_overwrites", [])}
    if GUILD in ow: p = p & ~int(ow[GUILD]["deny"]) | int(ow[GUILD]["allow"])
    d = a = 0
    for r in held - {GUILD}:
        if r in ow: d |= int(ow[r]["deny"]); a |= int(ow[r]["allow"])
    return p & ~d | a
def text(m):
    p = [m.get("content") or ""]
    for e in m.get("embeds") or []: p += [e.get("title") or "", e.get("description") or ""] + [f"{f['name']}: {f['value']}" for f in e.get("fields") or []]
    return re.sub(r"\n{2,}", "\n", "\n".join(x for x in p if x.strip("\u200b \n"))).strip()
def build():
    g = req(f"/guilds/{GUILD}?with_counts=true"); chans = req(f"/guilds/{GUILD}/channels")
    if not g or not chans: sys.exit("Discord не ответил, ничего не изменено")
    roles = {r["id"]: r for r in g["roles"]}; mem, after = [], "0"
    while x := req(f"/guilds/{GUILD}/members?limit=1000&after={after}"):
        mem += x; after = x[-1]["user"]["id"]
        if len(x) < 1000: break
    if not mem: sys.exit("Не получил список участников, ничего не изменено")
    ppl = [m for m in mem if not m["user"].get("bot")]
    held = {GUILD} | {r for r in roles if r not in dict(STAFF) and not int(roles[r]["permissions"]) & ADM and sum(r in m["roles"] for m in ppl) > len(ppl) * .5}
    L = [A, f"# DISCORD-СЕРВЕР (данные на {time.strftime('%d.%m.%Y')})",
         f"Название: {g['name']}. Приглашение: https://discord.gg/5NVH8aqZG. Участников: около {len(ppl) // 10 * 10}. Бустов: {g.get('premium_subscription_count', 0)}, уровень {g.get('premium_tier', 0)}.",
         "Сайт и адрес сервера: vertex-smp.ru. Telegram: @Vertex_SMP.", "",
         "## Как получить помощь", "- Быстрый вопрос: канал <#1545789620871233656>, отвечает помощник.",
         "- Жалоба, баг, возврат вещей, обжалование, предложение, другой вопрос: канал <#1504538935987011807>, кнопка «Создать обращение». Там же «Готовые решения» с частыми вопросами. Создаётся закрытый канал, его видят только игрок и администрация.",
         "- Первым в обращении отвечает ИИ-помощник. Если он не помог, есть кнопка «Позвать администратора». Можно дописывать и прикладывать скриншоты.",
         "- Закрыть обращение может его автор. Закрытый канал удаляется примерно через 12 часов.",
         "- В команду администрации: там же, тема «Анкета в команду». Помощник задаёт вопросы, затем анкету смотрит старшая администрация. Пустую анкету помощник может отклонить, тогда можно позвать администратора кнопкой. Сроков ответа и приёма не называй.",
         "- Если нужного канала нет в списке ниже, не выдумывай его.", "", "## Каналы, которые видят игроки (пиши их именно так, со скобками: Discord сделает ссылку)"]
    kinds = {0: "текст", 5: "новости", 2: "голос", 13: "трибуна", 15: "форум"}; cats = {c["id"]: c for c in chans if c["type"] == 4}; info = []
    see = [c for c in chans if c["type"] in kinds and perms(c, roles, held) & VIEW and not re.match(r"(ticket|closed)-", c["name"]) and "Обращение #" not in (c.get("topic") or "")]
    see.sort(key=lambda c: (cats.get(c.get("parent_id"), {}).get("position", -1), c["type"] in (2, 13), c["position"])); last = 0
    for c in see:
        if c.get("parent_id") != last: last = c.get("parent_id"); L.append("Раздел «" + cats.get(last, {}).get("name", "без раздела").strip(" |-") + "»:")
        ro = c["type"] in (0, 5) and not perms(c, roles, held) & SEND
        L.append(f"- <#{c['id']}> ({c['name']}, {kinds[c['type']]}{', только чтение' if ro else ''})" + (": " + re.sub(r"\s+", " ", c["topic"])[:200] if c.get("topic") else ""))
        if ro and c["id"] not in NOTEXT and not re.search(r"changelog|объявл|новост|наруш|наказ|варн|лог", c["name"], re.I): info.append(c)
    L += ["", "## Администрация (от старших к младшим)"]
    used = set()
    for i, n in STAFF:
        who = [m for m in ppl if i in m["roles"] and m["user"]["id"] not in used]; used |= {m["user"]["id"] for m in who}
        names = [re.sub(r"[<>@`*_~|\[\]\n]+", " ", m.get("nick") or m["user"].get("global_name") or m["user"]["username"]).strip() for m in who]
        L.append(f"- {n}: " + (", ".join(names[:30]) or "сейчас никого"))
    L.append("Чтобы связаться с администрацией, создай обращение.")
    if info: L += ["", "## Что написано в каналах с информацией"]
    total = 0
    for c in info:
        ms = req(f"/channels/{c['id']}/messages?limit=8") or []
        t = "\n".join(x for x in (text(m) for m in reversed(ms)) if x)[:1500]
        if len(t) < 20 or total + len(t) > 12000: continue
        total += len(t); L += [f"Канал <#{c['id']}>:"] + ["> " + x for x in t.splitlines()]
    return "\n".join(L).replace("@everyone", "everyone").replace("@here", "here") + "\n" + B + "\n\n"
if __name__ == "__main__":
    new = build(); print(new)
    old = open(KB, encoding="utf-8").read(); s = re.sub(re.escape(A) + r".*?" + re.escape(B) + r"\s*", "", old, flags=re.S)
    e = "<!-- /season-strength -->"; i = s.index(e) + len(e) if e in s else 0
    s = (s[:i] + "\n\n" if i else "") + new + s[i:].lstrip("\n")
    print(f"База знаний: было {len(old)} символов, станет {len(s)}" + (". ВНИМАНИЕ: больше 60000, ИИ в тикетах увидит не всё, скажи Клоду" if len(s) > 60000 else ""))
    if sys.argv[1:] == ["show"]: print("Это просмотр, ничего не изменено. Записать: dsinfo"); sys.exit()
    if not os.path.exists(KB + ".before-dsinfo"): shutil.copy2(KB, KB + ".before-dsinfo")
    with open(KB, "w", encoding="utf-8") as f: f.write(s)
    r = subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}"))
    print("ГОТОВО: помощник знает всё о Discord" if not r.returncode else "Записано, но бот не перезапустился")
