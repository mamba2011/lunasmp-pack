# В «объявлениях» можно публиковать только с картинкой или видео. Пост без них бот удаляет, а текст возвращает автору.
# photonews - включить; photonews off - выключить (перезапуск не нужен)
import json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.error
BASE = os.path.expanduser("~/apps/lunasmp-bot"); PKG = os.path.join(BASE, "lunasmp"); CFGP = os.path.join(BASE, "config.json"); GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"
CHAN = "1504506223243038883"
SRC = '"""Объявления только с картинкой: пост без фото или видео удаляется, текст возвращается автору."""\nimport asyncio, json, logging, os, time\nimport discord\n\nlog = logging.getLogger("lunasmp")\nCFG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")\nLOGS = 1577076307009863782\nCONT = 600          # столько секунд после поста с картинкой можно дописать продолжение текстом\nMEDIA = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov", ".webm")\n_last = {}\n\n\ndef cfg():\n    try:\n        with open(CFG, encoding="utf-8") as f: c = json.load(f).get("photo_news", {})\n    except (OSError, ValueError): c = {}\n    return bool(c.get("enabled")), {int(x) for x in c.get("channels", [])}\n\n\ndef has_media(m):\n    atts = list(m.attachments)\n    for s in getattr(m, "message_snapshots", None) or []: atts += list(s.attachments)\n    return any((a.content_type or "").startswith(("image/", "video/")) or a.filename.lower().endswith(MEDIA) for a in atts)\n\n\nasync def check(client, m):\n    on, chans = cfg()\n    if not on or m.guild is None or m.channel.id not in chans: return\n    if m.author.bot or m.webhook_id or m.type not in (discord.MessageType.default, discord.MessageType.reply): return\n    k = (m.channel.id, m.author.id)\n    if has_media(m): _last[k] = time.time(); return\n    if time.time() - _last.get(k, 0) < CONT: return\n    text = m.content or ""; body = text if len(text) <= 4000 else text[:4000] + "…"\n    # сначала сохраняем текст, потом удаляем: объявление не должно пропасть\n    sent = saved = False; none = discord.AllowedMentions.none()\n    e = discord.Embed(title="Ваш текст", description=body or "без текста", color=0x7A3CFF)\n    try:\n        await m.author.send(f"Ваш пост в канале {m.channel.mention} удалён: объявления публикуются только с картинкой. Прикрепите фото и отправьте ещё раз, текст ниже.", embed=e, allowed_mentions=none); sent = True\n    except discord.HTTPException: pass\n    ch = client.get_channel(LOGS)\n    if ch is not None:\n        try:\n            await ch.send(f"Объявление без картинки удалено. Автор: {m.author.mention}, канал: {m.channel.mention}." + ("" if sent else " Личка у автора закрыта, передайте ему текст."), embed=e, allowed_mentions=none); saved = True\n        except discord.HTTPException: pass\n    if not (sent or saved): log.warning("photo_news: негде сохранить текст, пост %s не тронут", m.id); return\n    try: await m.delete()\n    except discord.NotFound: pass\n\n\ndef start_photo_news(client):\n    if getattr(client, "_vx_photo", None): return\n    client._vx_photo = True; old = getattr(client, "on_message", None)\n\n    async def on_message(m):\n        try: await check(client, m)\n        except Exception: log.exception("photo_news")\n        if old: await old(m)\n    client.on_message = on_message\n'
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
            with urllib.request.urlopen(urllib.request.Request(API + path, headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (photonews, 1.0)"})) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            return None
def load():
    with open(CFGP, encoding="utf-8") as f: return json.load(f)
def save(c):
    t = CFGP + ".tmp"
    with open(t, "w", encoding="utf-8") as f: json.dump(c, f, ensure_ascii=False, indent=2)
    shutil.copymode(CFGP, t); os.replace(t, CFGP)
def restart(): return subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}")).returncode == 0
cmd = (sys.argv[1:] or ["apply"])[0]
if cmd == "off":
    c = load(); c.setdefault("photo_news", {})["enabled"] = False; save(c); print("Выключено: публиковать можно и без картинки"); sys.exit()
if cmd != "apply": sys.exit("Не знаю такой команды")
ch = req(f"/channels/{CHAN}") or sys.exit("Бот не видит канал объявлений, ничего не изменил")
mod, botp = os.path.join(PKG, "photo_news.py"), os.path.join(PKG, "bot.py")
oldm = open(mod, encoding="utf-8").read() if os.path.exists(mod) else None; oldb = open(botp, encoding="utf-8").read(); bot = oldb
if "start_photo_news" not in bot:
    L = bot.splitlines(keepends=True)
    im = next((i for i, l in enumerate(L) if l.startswith("from .vertex_support import")), None); ca = next((i for i, l in enumerate(L) if "start_support_loop(self)" in l and "import" not in l), None)
    if im is None or ca is None: sys.exit("Не нашёл место подключения в bot.py, ничего не изменил")
    L.insert(ca + 1, L[ca][:len(L[ca]) - len(L[ca].lstrip())] + "start_photo_news(self)\n"); L.insert(im + 1, "from .photo_news import start_photo_news\n"); bot = "".join(L)
def write(p, t):
    with open(p, "w", encoding="utf-8") as f: f.write(t)
write(mod, SRC); write(botp, bot)
r = subprocess.run([os.path.join(BASE, ".venv/bin/python"), "-c", "import lunasmp.photo_news, lunasmp.bot"], cwd=BASE, capture_output=True, text=True)
if r.returncode:
    write(botp, oldb); write(mod, oldm) if oldm is not None else os.remove(mod)
    sys.exit("Проверка не прошла, вернул как было:\n" + r.stderr[-1000:])
c = load(); c["photo_news"] = {"enabled": True, "channels": [CHAN]}; save(c)
if not restart(): sys.exit("Записал, но бот не перезапустился")
me = req("/users/@me")["id"]; mem = req(f"/guilds/{GUILD}/members/{me}"); mine = set(mem["roles"]) | {GUILD}
p = 0
for r in req(f"/guilds/{GUILD}/roles"):
    if r["id"] in mine: p |= int(r["permissions"])
if not p & 8:
    ow = {o["id"]: o for o in ch.get("permission_overwrites", [])}
    if GUILD in ow: p = p & ~int(ow[GUILD]["deny"]) | int(ow[GUILD]["allow"])
    rs = [ow[i] for i in mine if i in ow and i != GUILD]; d = al = 0
    for x in rs: d |= int(x["deny"]); al |= int(x["allow"])
    p = p & ~d | al
    if me in ow: p = p & ~int(ow[me]["deny"]) | int(ow[me]["allow"])
    if not p & 1 << 13: print("ВНИМАНИЕ: у бота нет Manage Messages в этом канале, удалять он не сможет")
print("ГОТОВО: в канале", ch["name"], "остаются только посты с картинкой или видео")
