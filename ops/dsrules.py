# Раздел «Наказания в Discord» в канале правил Discord.
# dsrules - показать; dsrules apply - добавить (повторно - обновить); dsrules post - пост в changelog с @everyone
import json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.error
RULES = "1577253574252167269"; GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); KB = os.path.join(BASE, "assets", "luna-knowledge.md")
NAME = "Наказания в Discord"
ITEMS = [("Общение", [("Флуд, спам, капс, лишние упоминания", "предупреждение → 30 минут → 3 часа"), ("Сообщения не по теме канала", "предупреждение → 15 минут → 1 час"), ("Оскорбление участника", "30 минут → 3 часа → 1 день"),
                      ("Оскорбление родителей и родных", "1 час → 12 часов → 3 дня"), ("Травля и разжигание конфликтов", "2 часа → 1 день → 7 дней"), ("Помехи в голосовых каналах", "предупреждение → 30 минут → 3 часа")]),
         ("Реклама и материалы", [("Реклама сторонних серверов", "6 часов → 3 дня → бан"), ("Материалы 18+ и шок-контент", "1 день → 7 дней → бан"), ("Оскорбления по национальности или вере", "1 день → 7 дней → бан")]),
         ("Грубые нарушения", [("Угрозы и разглашение личных данных", "бан на 14 дней → бан навсегда"), ("Мошеннические ссылки, взломанный аккаунт", "бан до восстановления доступа"), ("Обход наказания со второго аккаунта", "бан второго аккаунта, срок на основном начинается заново")])]
END = ["Каждое наказание выдаётся с указанием пункта и скриншотом нарушения.", "Обжаловать наказание можно в течение 72 часов через обращение. Жалобу рассматривает не тот, кто его выдал."]
def build(n):
    t = ["Сроки указаны по порядку: первое нарушение → второе → третье. Если тип не указан, это тайм-аут. Счёт обнуляется через 30 дней без нарушений."]; k = 0
    for head, items in ITEMS:
        t.append(f"\n**{head.upper()}**")
        for a, b in items: k += 1; t.append(f"**{n}.{k}** · {a}\n> {b}")
    t.append("\n**ПОРЯДОК**")
    for a in END: k += 1; t.append(f"**{n}.{k}** · {a}")
    return "\n".join(t)
POST = f"""✏️ **Изменения в правилах Discord:**
- Добавлен раздел **«{NAME}»** в <#{RULES}>
  - Теперь у каждого нарушения есть понятный срок
  - Первое нарушение наказывается мягче, за повторные срок растёт
  - Через 30 дней без нарушений счёт обнуляется
- Что наказывается:
  - спам, флуд и сообщения не по теме
  - оскорбления, в том числе родителей и родных
  - реклама, материалы 18+, угрозы и мошеннические ссылки
- Каждое наказание выдаётся с пунктом правил и скриншотом
- Не согласны? Подайте обращение в течение 72 часов, его рассмотрит другой сотрудник

@everyone"""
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
def req(method, path, body=None):
    for _ in range(6):
        r = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (dsrules, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "show"; me = req("GET", "/users/@me")["id"]
    if mode == "post":
        ch = next((c for c in req("GET", f"/guilds/{GUILD}/channels") if c["type"] in (0, 5) and "changelog" in c["name"].lower()), None) or sys.exit("Не нашёл канал changelog")
        if any(m["author"]["id"] == me and "Изменения в правилах Discord" in (m.get("content") or "") for m in req("GET", f"/channels/{ch['id']}/messages?limit=30")): sys.exit("Этот пост уже есть в changelog")
        req("POST", f"/channels/{ch['id']}/messages", {"content": POST, "allowed_mentions": {"parse": ["everyone"]}}); print("ГОТОВО: пост в", ch["name"]); return
    ms = req("GET", f"/channels/{RULES}/messages?limit=100"); own = None; nums = [0]; color = 0x5865F2
    for m in reversed(ms):
        es = m.get("embeds") or []
        if m["author"]["id"] == me and any(NAME in (e.get("title") or "") for e in es): own = m; continue
        for e in es: color = e.get("color") or color
        for t in [m.get("content") or ""] + [x or "" for e in es for x in (e.get("title"), e.get("description"))]: nums += [int(x) for x in re.findall(r"(?m)^[\s#*_>]*(\d{1,2})\.(?=[\d\s])", t)]
    n = max(nums) + 1; d = build(n)
    if mode != "apply":
        print("=== СЕЙЧАС В КАНАЛЕ ===")
        for m in reversed(ms):
            if m is not own: print("\n".join(x for x in [m.get("content") or ""] + [y for e in m.get("embeds") or [] for y in (e.get("title") or "", e.get("description") or "")] if x))
        print(f"\n=== НОВЫЙ РАЗДЕЛ ===\n{n}. {NAME}\n{d}\n\n=== CHANGELOG ===\n{POST}\n\nЭто просмотр, ничего не изменено"); return
    body = {"embeds": [{"title": f"{n}. {NAME}", "description": d, "color": color}]}
    if own: req("PATCH", f"/channels/{RULES}/messages/{own['id']}", body)
    else: req("POST", f"/channels/{RULES}/messages", body)
    k = open(KB, encoding="utf-8").read(); A, B = "<!-- ds-punish -->", "<!-- /ds-punish -->"
    k2 = f"{A}\n# ПРАВИЛА DISCORD, РАЗДЕЛ {n}: {NAME.upper()} (только Discord, в игре свои сроки)\n{d}\n{B}\n\n" + re.sub(re.escape(A) + ".*?" + re.escape(B) + r"\s*", "", k, flags=re.S)
    if k2 != k:
        shutil.copy2(KB, KB + ".before-dspunish")
        with open(KB, "w", encoding="utf-8") as f: f.write(k2)
        subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}"), check=True)
    print(f"ГОТОВО: раздел {n} " + ("обновлён" if own else "добавлен") + " в правила Discord, бот его знает. Пост в changelog: dsrules post")
main()
