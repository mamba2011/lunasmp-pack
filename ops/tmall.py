# Проставляет ™ у названия Vertex / Vertex SMP по всему Discord и в боте.
# Без аргументов: предпросмотр, ничего не меняет. С аргументом apply: меняет.
# Что делает:
#   1. название и описание сервера;
#   2. профиль бота: имя, описание (bio), ник на сервере;
#   3. названия ролей и темы (описания) каналов;
#   4. все сообщения нашего бота (последние 300 в каждом канале и в активных ветках): текст, заголовки, описания, поля, подписи эмбедов;
#   5. тексты внутри кода бота и config.json (приветствие и т.п.), с резервной копией и проверкой; бот перезапускается;
#   6. сообщения ДРУГИХ ботов изменить нельзя — выводит список, где их поправить вручную.
# Ссылки, домены (vertex-smp.ru, discord.gg/vertex-smp), IP и служебные строки не трогаются. ™ ставится один раз на каждый кусок текста.
import json, os, re, sys, time, tarfile, subprocess, tokenize, io, urllib.request, urllib.error
GUILD = "1485717760544870484"
BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
APPLY = len(sys.argv) > 1 and sys.argv[1] == "apply"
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
                               headers={"Authorization": "Bot " + T, "User-Agent": "VertexBot (tm, 1.0)", "Content-Type": "application/json"})
    for a in range(6):
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); time.sleep(0.35); return json.loads(t) if t else {}
        except urllib.error.HTTPError as e:
            txt = e.read()
            if e.code == 429 and a < 5:
                try: ra = float(json.loads(txt).get("retry_after", 2))
                except Exception: ra = 3
                if ra > 120: print(f"    лимит Discord на {method} {path}: {int(ra)} сек, пропускаю"); return None
                time.sleep(ra + 0.5); continue
            if e.code in (400, 403, 404, 50013):
                print(f"    не получилось: {method} {path} ({e.code}) {txt[:150].decode('utf-8','ignore')}"); return None
            raise

BR = re.compile(r"(?<![\w/.\-@:#=])(vertex[  ]?smp|vertex)(?![\w\-/]|\.\w|[  ]?(™|\(tm\)))", re.I)
def mark(s):
    """Ставит ™ после первого упоминания бренда, если в строке ещё нет ™."""
    if not s or "™" in s or not isinstance(s, str): return s
    m = BR.search(s)
    if not m: return s
    return s[:m.end()] + "™" + s[m.end():]

stats = {}
def note(k, n=1): stats[k] = stats.get(k, 0) + n
def show(kind, old, new):
    print(f"  [{kind}] {old[:70]!r} -> {new[:75]!r}")

# ---------- 1. Сервер ----------
print("== Сервер ==")
g = req("GET", f"/guilds/{GUILD}")
patch = {}
for k in ("name", "description"):
    if g.get(k) and mark(g[k]) != g[k]:
        show(k, g[k], mark(g[k])); patch[k] = mark(g[k])
if not patch: print("  уже в порядке")
elif APPLY: req("PATCH", f"/guilds/{GUILD}", patch) and note("сервер")

# ---------- 2. Бот ----------
print("== Профиль бота ==")
me = req("GET", "/users/@me"); BOT = me["id"]
nu = mark(me.get("username", ""))
if nu != me.get("username"):
    show("имя бота", me["username"], nu)
    if APPLY and req("PATCH", "/users/@me", {"username": nu}): note("бот: имя")
app = req("GET", "/applications/@me") or {}
if app.get("description") and mark(app["description"]) != app["description"]:
    show("описание бота", app["description"], mark(app["description"]))
    if APPLY and req("PATCH", "/applications/@me", {"description": mark(app["description"])}): note("бот: описание")
mem = req("GET", f"/guilds/{GUILD}/members/{BOT}") or {}
if mem.get("nick") and mark(mem["nick"]) != mem["nick"]:
    show("ник бота", mem["nick"], mark(mem["nick"]))
    if APPLY and req("PATCH", f"/guilds/{GUILD}/members/@me", {"nick": mark(mem["nick"])}): note("бот: ник")

# ---------- 3. Роли и каналы ----------
print("== Роли ==")
for r in req("GET", f"/guilds/{GUILD}/roles") or []:
    if r["name"] != "@everyone" and mark(r["name"]) != r["name"]:
        show("роль", r["name"], mark(r["name"]))
        if APPLY and req("PATCH", f"/guilds/{GUILD}/roles/{r['id']}", {"name": mark(r["name"])}): note("роли")
print("== Описания каналов ==")
chans = req("GET", f"/guilds/{GUILD}/channels") or []
for c in chans:
    if c.get("topic") and mark(c["topic"]) != c["topic"]:
        show("#" + c["name"], c["topic"], mark(c["topic"]))
        if APPLY and req("PATCH", f"/channels/{c['id']}", {"topic": mark(c["topic"])}): note("описания каналов")

# ---------- 4. Сообщения ----------
def clean_embed(e):
    keep = {}
    for k in ("title", "description", "url", "color", "timestamp"):
        if k in e: keep[k] = e[k]
    if "footer" in e: keep["footer"] = {k: v for k, v in e["footer"].items() if k in ("text", "icon_url")}
    if "author" in e: keep["author"] = {k: v for k, v in e["author"].items() if k in ("name", "url", "icon_url")}
    for k in ("image", "thumbnail"):
        if e.get(k, {}).get("url"): keep[k] = {"url": e[k]["url"]}
    if "fields" in e: keep["fields"] = [dict(f) for f in e["fields"]]
    return keep
def fix_message(m):
    body = {}
    if m.get("content") and mark(m["content"]) != m["content"]: body["content"] = mark(m["content"])
    embs = m.get("embeds") or []
    if embs and all(e.get("type", "rich") == "rich" for e in embs):
        new, changed = [], False
        for e in embs:
            ce = clean_embed(e)
            for k in ("title", "description"):
                if ce.get(k) and mark(ce[k]) != ce[k]: ce[k] = mark(ce[k]); changed = True
            if ce.get("footer", {}).get("text") and mark(ce["footer"]["text"]) != ce["footer"]["text"]:
                ce["footer"]["text"] = mark(ce["footer"]["text"]); changed = True
            if ce.get("author", {}).get("name") and mark(ce["author"]["name"]) != ce["author"]["name"]:
                ce["author"]["name"] = mark(ce["author"]["name"]); changed = True
            for f in ce.get("fields", []):
                for k in ("name", "value"):
                    if mark(f.get(k, "")) != f.get(k, ""): f[k] = mark(f[k]); changed = True
            new.append(ce)
        if changed: body["embeds"] = new
    return body
def brand_text(m):
    parts = [m.get("content") or ""]
    for e in m.get("embeds") or []:
        parts += [e.get("title") or "", e.get("description") or "", (e.get("footer") or {}).get("text") or ""]
        parts += [f.get("name", "") + " " + f.get("value", "") for f in e.get("fields") or []]
    t = " ".join(parts)
    return "™" not in t and BR.search(t)

print("== Сообщения ==")
targets = [c for c in chans if c.get("type") in (0, 5)]
th = req("GET", f"/guilds/{GUILD}/threads/active") or {}
targets += th.get("threads", [])
cname = {c["id"]: c.get("name", c["id"]) for c in targets}
others = {}
for c in targets:
    before, seen = None, 0
    while seen < 300:
        q = f"/channels/{c['id']}/messages?limit=100" + (f"&before={before}" if before else "")
        ms = req("GET", q)
        if not ms: break
        for m in ms:
            if m["author"]["id"] == BOT:
                body = fix_message(m)
                if body:
                    note("сообщений бота")
                    if stats["сообщений бота"] <= 15:
                        show("#" + cname[c["id"]], (body.get("content") or json.dumps(body.get("embeds", ""), ensure_ascii=False))[:70], "…™")
                    if APPLY and not req("PATCH", f"/channels/{c['id']}/messages/{m['id']}", body): note("не удалось изменить")
            elif (m["author"].get("bot") or m.get("webhook_id")) and brand_text(m):
                key = m["author"].get("username", "?")
                others.setdefault(key, []).append(f"https://discord.com/channels/{GUILD}/{c['id']}/{m['id']}")
        seen += len(ms); before = ms[-1]["id"]
        if len(ms) < 100: break
print(f"  сообщений нашего бота с исправлением: {stats.get('сообщений бота', 0)}")

# ---------- 5. Код и конфиг бота ----------
print("== Тексты в коде и конфиге бота ==")
def ok_text(s): return (" " in s or re.search("[а-яё]", s, re.I)) and "http" not in s and ".ru" not in s and "discord.gg" not in s
def patch_py(src):
    lines = src.splitlines(keepends=True); starts = [0]
    for l in lines: starts.append(starts[-1] + len(l))
    reps = []
    try: toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except Exception: return src, 0
    FM = getattr(tokenize, "FSTRING_MIDDLE", -1)
    for t in toks:
        if t.type not in (tokenize.STRING, FM): continue
        s = t.string
        if t.type == tokenize.STRING and re.match(r"(?i)[rf]*b", s): continue
        if not ok_text(s): continue
        ns = mark(s)
        if ns != s:
            a = starts[t.start[0] - 1] + t.start[1]; b = starts[t.end[0] - 1] + t.end[1]
            reps.append((a, b, ns))
    for a, b, ns in sorted(reps, reverse=True): src = src[:a] + ns + src[b:]
    return src, len(reps)
def patch_json(o):
    n = 0
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and ok_text(v) and mark(v) != v: o[k] = mark(v); n += 1
            else: n += patch_json(v)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str) and ok_text(v) and mark(v) != v: o[i] = mark(v); n += 1
            else: n += patch_json(v)
    return n
pkg = os.path.join(BASE, "lunasmp")
changes = {}
for fn in sorted(os.listdir(pkg)):
    if fn.endswith(".py"):
        p = os.path.join(pkg, fn); src = open(p, encoding="utf-8").read()
        new, n = patch_py(src)
        if n: changes[p] = new; print(f"  {fn}: {n} строк(и) текста")
cfgp = os.path.join(BASE, "config.json")
if os.path.exists(cfgp):
    cfg = json.load(open(cfgp, encoding="utf-8")); n = patch_json(cfg)
    if n: changes[cfgp] = json.dumps(cfg, ensure_ascii=False, indent=2); print(f"  config.json: {n} строк(и) текста")
if not changes: print("  менять нечего")
if APPLY and changes:
    bk = os.path.join(BASE, "backup-tm-" + time.strftime("%Y%m%d%H%M%S") + ".tar.gz")
    with tarfile.open(bk, "w:gz") as tf:
        tf.add(pkg, "lunasmp", filter=lambda x: None if "__pycache__" in x.name else x)
        if os.path.exists(cfgp): tf.add(cfgp, "config.json")
    old = {p: open(p, encoding="utf-8").read() for p in changes}
    for p, s in changes.items(): open(p, "w", encoding="utf-8").write(s)
    chk = subprocess.run([os.path.join(BASE, ".venv/bin/python"), "-c", "import lunasmp.bot"], cwd=BASE, capture_output=True, text=True)
    if chk.returncode != 0:
        for p, s in old.items(): open(p, "w", encoding="utf-8").write(s)
        print("  ОШИБКА проверки, всё возвращено как было:\n" + chk.stderr[-600:])
    else:
        uid = os.getuid(); env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{uid}", DBUS_SESSION_BUS_ADDRESS=f"unix:path=/run/user/{uid}/bus")
        subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=env)
        time.sleep(4)
        st = subprocess.run(["systemctl", "--user", "is-active", "lunasmp.service"], env=env, capture_output=True, text=True).stdout.strip()
        print(f"  тексты в боте обновлены, резервная копия: {bk}\n  бот перезапущен: {st}")
        note("файлов бота", len(changes))

# ---------- 6. Чужие боты ----------
print("== Сообщения других ботов (их правят в настройках этих ботов) ==")
if not others: print("  нет")
for name, links in others.items():
    print(f"  {name}: {len(links)} сообщ.")
    for l in links[:5]: print("    " + l)

print("\n== Итог ==")
print("  " + (", ".join(f"{k}: {v}" for k, v in stats.items()) or "изменений нет"))
if not APPLY: print("Это предпросмотр. Чтобы применить, запусти с аргументом apply.")
