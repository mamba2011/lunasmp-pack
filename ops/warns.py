import json, os, re, shutil, subprocess, sys, urllib.request
BASE = os.path.expanduser("~/apps/lunasmp-bot"); PKG = os.path.join(BASE, "lunasmp")
GUILD = "1485717760544870484"; FORUM = "1505325216384155749"; API = "https://discord.com/api/v10"
SRC = '"""Варны администрации через бота: в канал варнов пишут «@сотрудник причина» или «Ник причина», бот ведёт счёт N/3."""\nimport json, logging, os, re, sqlite3, time\nimport discord\n\nOWNER_ID = 1198252682385838220\nCURATOR_ROLE = 1577241757052047400\nMAX = 3\nCHANNEL_KEY = "варн"\nBASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nDB = os.path.join(BASE, "data", "guard.sqlite3")\nlog = logging.getLogger("staff_warns")\n\n\ndef _db():\n    c = sqlite3.connect(DB)\n    c.execute("create table if not exists staff_warns(id integer primary key autoincrement, key text, name text,"\n              " reason text, issuer integer, created real, active integer default 1, msg integer)")\n    return c\n\n\ndef _senior_ids():\n    try:\n        c = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))\n    except Exception:\n        c = {}\n    return {int(x) for x in c.get("staff_watch", {}).get("senior_role_ids", [])} | {CURATOR_ROLE}\n\n\ndef _can_warn(m):\n    return m.id == OWNER_ID or any(r.id in _senior_ids() for r in m.roles)\n\n\ndef warn_channel(guild):\n    for ch in guild.text_channels:\n        if CHANNEL_KEY in ch.name.lower():\n            return ch\n    return None\n\n\ndef _count(con, key):\n    return con.execute("select count(*) from staff_warns where key=? and active=1", (key,)).fetchone()[0]\n\n\nasync def issue_warn(guild, key, name, reason, issuer_id, mention=None):\n    """Выдать варн. key — \'id:<discord id>\' или \'nick:<ник>\'. Возвращает номер варна."""\n    ch = warn_channel(guild)\n    con = _db()\n    con.execute("insert into staff_warns(key,name,reason,issuer,created) values(?,?,?,?,?)", (key, name, reason, issuer_id, time.time()))\n    wid = con.execute("select last_insert_rowid()").fetchone()[0]\n    n = _count(con, key)\n    con.commit()\n    who = mention or name\n    e = discord.Embed(title=f"Варн {n}/{MAX} — {name}", color=0xE67E22 if n < MAX else 0xE74C3C)\n    e.add_field(name="Сотрудник", value=who, inline=True)\n    e.add_field(name="Выдал", value=f"<@{issuer_id}>" if issuer_id else "Бот (автоматически)", inline=True)\n    e.add_field(name="Дата", value=f"<t:{int(time.time())}:f>", inline=True)\n    e.add_field(name="Причина", value=reason[:1000], inline=False)\n    e.set_footer(text=f"vxwarn:{wid}")\n    content = who if mention else None\n    if n >= MAX:\n        content = (content + " " if content else "") + f"<@&{CURATOR_ROLE}> {n}/{MAX} — решение о снятии с должности."\n    if ch:\n        m = await ch.send(content=content, embed=e, view=WarnView(),\n                          allowed_mentions=discord.AllowedMentions(users=True, roles=True))\n        con.execute("update staff_warns set msg=? where id=?", (m.id, wid)); con.commit()\n    con.close()\n    return n\n\n\nclass WarnView(discord.ui.View):\n    def __init__(self):\n        super().__init__(timeout=None)\n\n    @discord.ui.button(label="Снять варн", style=discord.ButtonStyle.secondary, custom_id="vxwarn:remove")\n    async def remove(self, i, b):\n        if not _can_warn(i.user):\n            return await i.response.send_message("Снять варн может только старшая администрация или Куратор.", ephemeral=True)\n        e = i.message.embeds[0]\n        m = re.search(r"vxwarn:(\\d+)", e.footer.text or "")\n        if not m:\n            return await i.response.send_message("Не нашёл варн.", ephemeral=True)\n        con = _db()\n        row = con.execute("select key from staff_warns where id=?", (int(m.group(1)),)).fetchone()\n        con.execute("update staff_warns set active=0 where id=?", (int(m.group(1)),)); con.commit()\n        left = _count(con, row[0]) if row else 0\n        con.close()\n        e.title = "Снят: " + e.title\n        e.color = 0x95A5A6\n        e.add_field(name="Снял", value=f"{i.user.mention}, <t:{int(time.time())}:f> · активных теперь {left}/{MAX}", inline=False)\n        await i.response.edit_message(embed=e, view=None)\n\n\nasync def _on_message(client, msg):\n    if msg.author.bot or not msg.guild or CHANNEL_KEY not in getattr(msg.channel, "name", "").lower():\n        return\n    if not _can_warn(msg.author):\n        return\n    text = re.sub(r"^\\s*варн\\s+", "", msg.content.strip(), flags=re.I)\n    parts = text.split(None, 1)\n    if len(parts) < 2:\n        await msg.reply("Формат: `@сотрудник причина` или `Ник причина`", delete_after=15)\n        try:\n            await msg.delete(delay=15)\n        except Exception:\n            pass\n        return\n    target, reason = parts\n    mm = re.match(r"<@!?(\\d+)>$", target)\n    if mm:\n        uid = int(mm.group(1))\n        mem = msg.guild.get_member(uid)\n        name = mem.display_name if mem else str(uid)\n        await issue_warn(msg.guild, f"id:{uid}", name, reason, msg.author.id, mention=f"<@{uid}>")\n    elif re.match(r"^[A-Za-z0-9_]{3,16}$", target):\n        await issue_warn(msg.guild, f"nick:{target.lower()}", target, reason, msg.author.id)\n    else:\n        await msg.reply("Первым словом укажи @сотрудника или игровой ник.", delete_after=15)\n        return\n    try:\n        await msg.delete()\n    except Exception:\n        pass\n\n\ndef start_staff_warns(client):\n    if getattr(client, "_staff_warns_started", False):\n        return\n    client._staff_warns_started = True\n    client.add_view(WarnView())\n\n    async def handler(msg):\n        try:\n            await _on_message(client, msg)\n        except Exception:\n            log.exception("staff_warns")\n\n    if hasattr(client, "add_listener"):\n        client.add_listener(handler, "on_message")\n    else:\n        orig = getattr(client, "on_message", None)\n\n        async def wrapped(msg):\n            await handler(msg)\n            if orig:\n                await orig(msg)\n        client.on_message = wrapped\n'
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
    r = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bot " + token(), "Content-Type": "application/json", "User-Agent": "VertexBot (pw, 1.0)"})
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
mod = os.path.join(PKG, "staff_warns.py"); botp = os.path.join(PKG, "bot.py")
if not os.path.exists(botp): botp = os.path.join(BASE, "bot.py")
bak = botp + ".bak-warns"
old_bot = open(botp, encoding="utf-8").read()
had_mod = os.path.exists(mod)
open(mod, "w", encoding="utf-8").write(SRC)
bot = old_bot
if "start_staff_warns" not in bot:
    shutil.copy(botp, bak)
    lines = bot.splitlines(keepends=True)
    imp = next((i for i, l in enumerate(lines) if l.startswith("from .severe_guard import") or l.startswith("from .vertex_support import")), None)
    call = next((i for i, l in enumerate(lines) if "start_support_loop(self)" in l and "import" not in l), None)
    if imp is None or call is None:
        sys.exit("не нашёл места в bot.py для подключения (import=%s call=%s) — ничего не изменено" % (imp, call))
    ind = lines[call][:len(lines[call]) - len(lines[call].lstrip())]
    lines.insert(call + 1, ind + "start_staff_warns(self)\n")
    lines.insert(imp + 1, "from .staff_warns import start_staff_warns\n")
    bot = "".join(lines)
    open(botp, "w", encoding="utf-8").write(bot)
    print("bot.py: подключено (бэкап %s)" % bak)
else:
    print("bot.py: уже подключено")
chk = subprocess.run([os.path.join(BASE, ".venv/bin/python"), "-c", "import lunasmp.staff_warns, lunasmp.bot"], cwd=BASE, capture_output=True, text=True)
if chk.returncode != 0:
    open(botp, "w", encoding="utf-8").write(old_bot)
    if not had_mod: os.remove(mod)
    sys.exit("ОШИБКА импорта, всё откатил:\n" + chk.stderr[-1500:])
uid = os.getuid(); env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{uid}", DBUS_SESSION_BUS_ADDRESS=f"unix:path=/run/user/{uid}/bus")
r = subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=env, capture_output=True, text=True)
print("перезапуск бота:", "OK" if r.returncode == 0 else r.stderr)

def staff_parent_and_ow(chans):
    ins = next((c for c in chans if c["type"] == 0 and "инструктаж" in c["name"].lower()), None)
    parent = ins.get("parent_id") if ins else None
    cat = next((c for c in chans if c["id"] == parent), None) if parent else None
    return parent, (cat.get("permission_overwrites", []) if cat else [])
def ensure_panel(ch_id, title, desc, components):
    me = req("GET", "/users/@me")["id"]
    for m in req("GET", f"/channels/{ch_id}/messages?limit=50"):
        if m["author"]["id"] == me and any(e.get("title") == title for e in m.get("embeds", [])):
            req("PATCH", f"/channels/{ch_id}/messages/{m['id']}", {"embeds": [{"title": title, "description": desc, "color": 0x7B5CFF}], "components": components})
            print("панель обновлена"); return
    m = req("POST", f"/channels/{ch_id}/messages", {"embeds": [{"title": title, "description": desc, "color": 0x7B5CFF}], "components": components})
    try: req("PUT", f"/channels/{ch_id}/pins/{m['id']}")
    except Exception: pass
    print("панель отправлена и закреплена")
chans = req("GET", f"/guilds/{GUILD}/channels")
ch = next((c for c in chans if c["type"] in (0, 5) and "варн" in c["name"].lower()), None)
if not ch: sys.exit("канал варнов не найден")
ensure_panel(ch["id"], "Варны администрации",
    "Варны выдаёт старшая администрация и Куратор. Напиши сюда одно сообщение:\n`@сотрудник причина` или `Ник причина`\n\n"
    "Бот сам посчитает варн (**1/3, 2/3, 3/3**), укажет, кто выдал и когда. На **3/3** бот тегает Куратора — решение о снятии.\n"
    "Варн можно снять кнопкой «Снять варн» под ним.\n\n"
    "За наказание без 2 скриншотов в логах наказаний бот выдаёт варн сам через 12 часов.",
    [])
