import json, os, re, shutil, subprocess, sys, urllib.request
BASE = os.path.expanduser("~/apps/lunasmp-bot"); PKG = os.path.join(BASE, "lunasmp")
GUILD = "1485717760544870484"; FORUM = "1505325216384155749"; API = "https://discord.com/api/v10"
SRC = '"""Очередь проверок на читы: сотрудник пишет «ник подозрение» в канал проверок, бот делает карточку с кнопками."""\nimport json, logging, os, re, time\nimport discord\n\nOWNER_ID = 1198252682385838220\nCHANNEL_KEY = "на-проверку"\nBASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nlog = logging.getLogger("staff_checks")\nHELPER_ROLE = 1504526467747545178\nADMIN_ALL_ROLE = 1562118355626754089  # роль «Администрация»\nNICK = re.compile(r"^[A-Za-z0-9_]{3,16}$")\n\n\ndef _roles():\n    try:\n        c = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))\n    except Exception:\n        c = {}\n    sw = c.get("staff_watch", {})\n    return {int(x) for x in sw.get("staff_role_ids", [])}, {int(x) for x in sw.get("senior_role_ids", [])}\n\n\ndef _is_staff(m):\n    staff, senior = _roles()\n    return m.id == OWNER_ID or any(r.id in staff | senior or r.name.lower() in ("академия", "академик") for r in m.roles)\n\n\ndef _is_academic(m):\n    return any(r.name.lower() in ("академик", "академия") for r in m.roles)\n\n\ndef _can_approve(m):\n    """Одобрять проверки академиков: модератор и выше (не академик) или старшие."""\n    return _is_senior(m) or (_is_staff(m) and not _is_academic(m))\n\n\ndef _is_senior(m):\n    _, senior = _roles()\n    return m.id == OWNER_ID or any(r.id in senior for r in m.roles)\n\n\ndef _field(e, name):\n    for f in e.fields:\n        if f.name == name:\n            return f.value\n    return None\n\n\ndef _set(e, name, value):\n    for i, f in enumerate(e.fields):\n        if f.name == name:\n            e.set_field_at(i, name=name, value=value, inline=f.inline)\n            return\n    e.add_field(name=name, value=value, inline=True)\n\n\ndef _uid(v):\n    m = re.search(r"<@!?(\\d+)>", v or "")\n    return int(m.group(1)) if m else 0\n\n\nclass WaitView(discord.ui.View):\n    def __init__(self):\n        super().__init__(timeout=None)\n\n    @discord.ui.button(label="Взять проверку", style=discord.ButtonStyle.primary, custom_id="vxchk:take")\n    async def take(self, i, b):\n        if not _is_staff(i.user):\n            return await i.response.send_message("Только для администрации.", ephemeral=True)\n        e = i.message.embeds[0]\n        if _uid(_field(e, "Проверяющий")):\n            return await i.response.send_message("Проверку уже взяли.", ephemeral=True)\n        _set(e, "Проверяющий", i.user.mention)\n        _set(e, "Статус", "В работе")\n        _set(e, "Взята", f"<t:{int(time.time())}:t>")\n        e.color = 0xF1C40F\n        await i.response.edit_message(embed=e, view=WorkView())\n\n\nclass WorkView(discord.ui.View):\n    def __init__(self):\n        super().__init__(timeout=None)\n\n    async def _finish(self, i, status, color):\n        e = i.message.embeds[0]\n        taker = _uid(_field(e, "Проверяющий"))\n        if i.user.id != taker and not _is_senior(i.user):\n            return await i.response.send_message("Завершить может только тот, кто взял проверку, или старшая администрация.", ephemeral=True)\n        _set(e, "Статус", status)\n        _set(e, "Итог", f"{i.user.mention}, <t:{int(time.time())}:f>")\n        e.color = color\n        member = i.guild.get_member(taker) if taker else None\n        if member is not None and _is_academic(member):\n            _set(e, "Одобрение", "Ожидает: проверку академика должен подтвердить модератор, администратор или куратор")\n            await i.response.edit_message(embed=e, view=ApproveView())\n        else:\n            await i.response.edit_message(embed=e, view=None)\n        if status.startswith("Читы найдены"):\n            await i.followup.send(f"{i.user.mention}, не забудь выдать наказание и прикрепить 2 скриншота в логах наказаний.", ephemeral=True)\n\n    @discord.ui.button(label="Читы найдены", style=discord.ButtonStyle.danger, custom_id="vxchk:cheat")\n    async def cheat(self, i, b):\n        await self._finish(i, "Читы найдены", 0xE74C3C)\n\n    @discord.ui.button(label="Читов нет", style=discord.ButtonStyle.success, custom_id="vxchk:clean")\n    async def clean(self, i, b):\n        await self._finish(i, "Читов нет", 0x2ECC71)\n\n    @discord.ui.button(label="Не удалось проверить", style=discord.ButtonStyle.secondary, custom_id="vxchk:fail")\n    async def fail(self, i, b):\n        await self._finish(i, "Не удалось проверить (игрок не в сети, вышел и т. п.)", 0x95A5A6)\n\n    @discord.ui.button(label="Отказаться", style=discord.ButtonStyle.secondary, custom_id="vxchk:drop")\n    async def drop(self, i, b):\n        e = i.message.embeds[0]\n        if i.user.id != _uid(_field(e, "Проверяющий")) and not _is_senior(i.user):\n            return await i.response.send_message("Отказаться может только тот, кто взял проверку.", ephemeral=True)\n        _set(e, "Проверяющий", "—")\n        _set(e, "Статус", "Ожидает проверяющего")\n        _set(e, "Взята", "—")\n        e.color = 0x7B5CFF\n        await i.response.edit_message(embed=e, view=WaitView())\n\n\nclass ApproveView(discord.ui.View):\n    def __init__(self):\n        super().__init__(timeout=None)\n\n    async def _decide(self, i, ok):\n        if not _can_approve(i.user):\n            return await i.response.send_message("Одобрить может модератор, администратор, куратор или выше (не академик).", ephemeral=True)\n        e = i.message.embeds[0]\n        if i.user.id == _uid(_field(e, "Проверяющий")):\n            return await i.response.send_message("Свою проверку одобрить нельзя.", ephemeral=True)\n        _set(e, "Одобрение", (f"Засчитано академику — {i.user.mention}" if ok else f"Не засчитано — {i.user.mention}") + f", <t:{int(time.time())}:f>")\n        await i.response.edit_message(embed=e, view=None)\n\n    @discord.ui.button(label="Одобрить проверку", style=discord.ButtonStyle.success, custom_id="vxchk:approve")\n    async def approve(self, i, b):\n        await self._decide(i, True)\n\n    @discord.ui.button(label="Не засчитать", style=discord.ButtonStyle.secondary, custom_id="vxchk:reject")\n    async def reject(self, i, b):\n        await self._decide(i, False)\n\n\nasync def _on_message(client, msg):\n    if msg.author.bot or not msg.guild or CHANNEL_KEY not in getattr(msg.channel, "name", ""):\n        return\n    if not _is_staff(msg.author):\n        return\n    parts = msg.content.strip().split(None, 1)\n    if len(parts) < 2 or not NICK.match(parts[0]):\n        await msg.reply("Формат: `Ник подозрение`. Например: `Steve123 летает, подозрение на fly`", delete_after=15)\n        try:\n            await msg.delete(delay=15)\n        except Exception:\n            pass\n        return\n    nick, reason = parts[0], parts[1][:1000]\n    files = [await a.to_file() for a in msg.attachments[:4]]\n    await _post_card(msg.channel, nick, reason, msg.author, files)\n    try:\n        await msg.delete()\n    except Exception:\n        pass\n\n\nasync def _post_card(channel, nick, reason, author, files=None):\n    e = discord.Embed(title=f"Проверка: {nick}", color=0x7B5CFF)\n    e.add_field(name="Подозрение", value=reason, inline=False)\n    e.add_field(name="Сообщил", value=author.mention, inline=True)\n    e.add_field(name="Создано", value=f"<t:{int(time.time())}:f>", inline=True)\n    e.add_field(name="Статус", value="Ожидает проверяющего", inline=True)\n    e.add_field(name="Проверяющий", value="—", inline=True)\n    e.add_field(name="Взята", value="—", inline=True)\n    ping = f"<@&{ADMIN_ALL_ROLE}>"\n    await channel.send(content=f"Новая проверка: **{nick}** {ping}".strip(), embed=e, view=WaitView(), files=files or [],\n                       allowed_mentions=discord.AllowedMentions(roles=True, users=False, everyone=False))\n\n\nclass NewCheckModal(discord.ui.Modal, title="Новая проверка"):\n    nick = discord.ui.TextInput(label="Ник игрока", min_length=3, max_length=16, placeholder="Steve123")\n    reason = discord.ui.TextInput(label="В чём подозрение", style=discord.TextStyle.paragraph, max_length=1000,\n                                  placeholder="Летает над базой, подозрение на fly. Видел в 15:20 у спавна.")\n\n    async def on_submit(self, i):\n        n = str(self.nick.value).strip()\n        if not NICK.match(n):\n            return await i.response.send_message("Ник: только латиница, цифры и _, от 3 до 16 символов.", ephemeral=True)\n        await _post_card(i.channel, n, str(self.reason.value).strip(), i.user)\n        await i.response.send_message("Проверка добавлена в очередь.", ephemeral=True)\n\n\nclass NewView(discord.ui.View):\n    def __init__(self):\n        super().__init__(timeout=None)\n\n    @discord.ui.button(label="Создать проверку", style=discord.ButtonStyle.primary, custom_id="vxchk:new")\n    async def new(self, i, b):\n        if not _is_staff(i.user):\n            return await i.response.send_message("Только для администрации.", ephemeral=True)\n        await i.response.send_modal(NewCheckModal())\n\n\ndef start_staff_checks(client):\n    if getattr(client, "_staff_checks_started", False):\n        return\n    client._staff_checks_started = True\n    client.add_view(WaitView())\n    client.add_view(WorkView())\n    client.add_view(ApproveView())\n    client.add_view(NewView())\n\n    async def handler(msg):\n        try:\n            await _on_message(client, msg)\n        except Exception:\n            log.exception("staff_checks")\n\n    if hasattr(client, "add_listener"):\n        client.add_listener(handler, "on_message")\n    else:\n        orig = getattr(client, "on_message", None)\n\n        async def wrapped(msg):\n            await handler(msg)\n            if orig:\n                await orig(msg)\n        client.on_message = wrapped\n'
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
mod = os.path.join(PKG, "staff_checks.py"); botp = os.path.join(PKG, "bot.py")
if not os.path.exists(botp): botp = os.path.join(BASE, "bot.py")
bak = botp + ".bak-checks"
old_bot = open(botp, encoding="utf-8").read()
had_mod = os.path.exists(mod)
open(mod, "w", encoding="utf-8").write(SRC)
bot = old_bot
if "start_staff_checks" not in bot:
    shutil.copy(botp, bak)
    lines = bot.splitlines(keepends=True)
    imp = next((i for i, l in enumerate(lines) if l.startswith("from .severe_guard import") or l.startswith("from .vertex_support import")), None)
    call = next((i for i, l in enumerate(lines) if "start_support_loop(self)" in l and "import" not in l), None)
    if imp is None or call is None:
        sys.exit("не нашёл места в bot.py для подключения (import=%s call=%s) — ничего не изменено" % (imp, call))
    ind = lines[call][:len(lines[call]) - len(lines[call].lstrip())]
    lines.insert(call + 1, ind + "start_staff_checks(self)\n")
    lines.insert(imp + 1, "from .staff_checks import start_staff_checks\n")
    bot = "".join(lines)
    open(botp, "w", encoding="utf-8").write(bot)
    print("bot.py: подключено (бэкап %s)" % bak)
else:
    print("bot.py: уже подключено")
chk = subprocess.run([os.path.join(BASE, ".venv/bin/python"), "-c", "import lunasmp.staff_checks, lunasmp.bot"], cwd=BASE, capture_output=True, text=True)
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
ch = next((c for c in chans if c["type"] == 0 and "на-проверку" in c["name"]), None)
if not ch:
    parent, ow = staff_parent_and_ow(chans)
    ch = req("POST", f"/guilds/{GUILD}/channels", {"name": "⟨🔍⟩-на-проверку", "type": 0, "parent_id": parent, "permission_overwrites": ow,
        "topic": "Кнопка «Создать проверку» или сообщение: Ник подозрение"})
    print("создан канал:", ch["name"])
# права: хелперы не видят канал; видят модераторы и выше
HELPER = "1504526467747545178"; ADMIN_ALL = "1562118355626754089"; VIEW = 1024
cfg = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
sw = cfg.get("staff_watch", {})
allowed = {str(x) for x in sw.get("staff_role_ids", []) + sw.get("senior_role_ids", [])} - {HELPER}
cur = req("GET", f"/channels/{ch['id']}")
ow = []
for o in cur.get("permission_overwrites", []):
    o = dict(o)
    if o["id"] == ADMIN_ALL:   # общая роль может быть и у хелперов — она не должна открывать канал
        o["allow"] = str(int(o["allow"]) & ~VIEW)
    if o["id"] == HELPER:
        continue
    ow.append(o)
have = {o["id"] for o in ow}
for r in allowed:
    if r in have:
        for o in ow:
            if o["id"] == r:
                o["allow"] = str(int(o["allow"]) | VIEW | 2048 | 65536 | 32768); o["deny"] = str(int(o["deny"]) & ~VIEW)
    else:
        ow.append({"id": r, "type": 0, "allow": str(VIEW | 2048 | 65536 | 32768), "deny": "0"})
ow.append({"id": HELPER, "type": 0, "allow": "0", "deny": str(VIEW)})
if not any(o["id"] == GUILD for o in ow):
    ow.append({"id": GUILD, "type": 0, "allow": "0", "deny": str(VIEW)})
req("PATCH", f"/channels/{ch['id']}", {"permission_overwrites": ow})
print("права канала обновлены: хелперы не видят, видят модераторы и выше")
ensure_panel(ch["id"], "Очередь проверок",
    "Знаешь о нарушителе, но сейчас занят? Нажми **«Создать проверку»** и заполни ник и подозрение.\n"
    "Или просто напиши сюда сообщение: `Ник подозрение` (можно со скриншотами).\n\n"
    "Свободный сотрудник нажимает **«Взять проверку»**, проверяет игрока и отмечает итог: «Читы найдены», «Читов нет» или «Не удалось проверить».\n"
    "Проверки академиков засчитываются после кнопки **«Одобрить проверку»** от модератора, администратора или куратора.",
    [{"type": 1, "components": [{"type": 2, "style": 1, "label": "Создать проверку", "custom_id": "vxchk:new"}]}])
