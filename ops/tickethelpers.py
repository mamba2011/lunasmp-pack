import json, os, re, shutil, subprocess, sys, time, urllib.request
BASE = os.path.expanduser("~/apps/lunasmp-bot"); PKG = os.path.join(BASE, "lunasmp")
GUILD = "1485717760544870484"; FORUM = "1505325216384155749"; API = "https://discord.com/api/v10"
SRC = '"""Тикеты (обращения) не видят хелперы: убирает доступ общей роли «Администрация» и запрещает просмотр роли «Хелпер»."""\nimport asyncio, logging\nimport discord\n\nHELPER_ROLE = 1504526467747545178\nADMIN_ALL_ROLE = 1562118355626754089  # общая роль «Администрация», она есть и у хелперов\nlog = logging.getLogger("ticket_guard")\n\n\ndef _is_ticket(ch):\n    return isinstance(ch, discord.TextChannel) and (ch.name.startswith("ticket-") or "Обращение #" in (ch.topic or ""))\n\n\nasync def _fix(ch):\n    if not _is_ticket(ch):\n        return False\n    g = ch.guild\n    helper, admin_all = g.get_role(HELPER_ROLE), g.get_role(ADMIN_ALL_ROLE)\n    changed = False\n    try:\n        if admin_all is not None and admin_all in ch.overwrites:\n            await ch.set_permissions(admin_all, overwrite=None, reason="Тикеты не видят хелперы")\n            changed = True\n        if helper is not None:\n            o = ch.overwrites.get(helper)\n            if o is None or o.view_channel is not False:\n                await ch.set_permissions(helper, view_channel=False, reason="Тикеты не видят хелперы")\n                changed = True\n    except Exception:\n        log.exception("ticket_guard fix %s", ch)\n    return changed\n\n\ndef _listen(client, fn, event):\n    if hasattr(client, "add_listener"):\n        client.add_listener(fn, event)\n        return\n    orig = getattr(client, event, None)\n\n    async def wrapped(*a):\n        await fn(*a)\n        if orig:\n            await orig(*a)\n    setattr(client, event, wrapped)\n\n\ndef start_ticket_guard(client):\n    if getattr(client, "_ticket_guard_started", False):\n        return\n    client._ticket_guard_started = True\n    state = {"swept": False}\n\n    async def on_create(ch):\n        if _is_ticket(ch) or isinstance(ch, discord.TextChannel):\n            for delay in (3, 8):\n                await asyncio.sleep(delay)\n                ch2 = ch.guild.get_channel(ch.id)\n                if ch2 is None:\n                    return\n                await _fix(ch2)\n\n    async def on_update(before, after):\n        if _is_ticket(after):\n            g = after.guild\n            h, a = g.get_role(HELPER_ROLE), g.get_role(ADMIN_ALL_ROLE)\n            ho = after.overwrites.get(h) if h else None\n            if (a is not None and a in after.overwrites) or (h is not None and (ho is None or ho.view_channel is not False)):\n                await _fix(after)\n\n    async def on_ready():\n        if state["swept"]:\n            return\n        state["swept"] = True\n        n = 0\n        for g in client.guilds:\n            for ch in g.text_channels:\n                if await _fix(ch):\n                    n += 1\n                    await asyncio.sleep(0.5)\n        log.info("ticket_guard: исправлено тикетов при запуске: %s", n)\n\n    _listen(client, on_create, "on_guild_channel_create")\n    _listen(client, on_update, "on_guild_channel_update")\n    _listen(client, on_ready, "on_ready")\n'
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
        headers={"Authorization": "Bot " + token(), "Content-Type": "application/json", "User-Agent": "VertexBot (tg, 1.0)"})
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
mod = os.path.join(PKG, "ticket_guard.py"); botp = os.path.join(PKG, "bot.py")
if not os.path.exists(botp): botp = os.path.join(BASE, "bot.py")
bak = botp + ".bak-ticketguard"
old_bot = open(botp, encoding="utf-8").read()
had_mod = os.path.exists(mod)
open(mod, "w", encoding="utf-8").write(SRC)
bot = old_bot
if "start_ticket_guard" not in bot:
    shutil.copy(botp, bak)
    lines = bot.splitlines(keepends=True)
    imp = next((i for i, l in enumerate(lines) if l.startswith("from .severe_guard import") or l.startswith("from .vertex_support import")), None)
    call = next((i for i, l in enumerate(lines) if "start_support_loop(self)" in l and "import" not in l), None)
    if imp is None or call is None:
        sys.exit("не нашёл места в bot.py для подключения (import=%s call=%s) — ничего не изменено" % (imp, call))
    ind = lines[call][:len(lines[call]) - len(lines[call].lstrip())]
    lines.insert(call + 1, ind + "start_ticket_guard(self)\n")
    lines.insert(imp + 1, "from .ticket_guard import start_ticket_guard\n")
    bot = "".join(lines)
    open(botp, "w", encoding="utf-8").write(bot)
    print("bot.py: подключено (бэкап %s)" % bak)
else:
    print("bot.py: уже подключено")
chk = subprocess.run([os.path.join(BASE, ".venv/bin/python"), "-c", "import lunasmp.ticket_guard, lunasmp.bot"], cwd=BASE, capture_output=True, text=True)
if chk.returncode != 0:
    open(botp, "w", encoding="utf-8").write(old_bot)
    if not had_mod: os.remove(mod)
    sys.exit("ОШИБКА импорта, всё откатил:\n" + chk.stderr[-1500:])
uid = os.getuid(); env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{uid}", DBUS_SESSION_BUS_ADDRESS=f"unix:path=/run/user/{uid}/bus")
r = subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=env, capture_output=True, text=True)
print("перезапуск бота:", "OK" if r.returncode == 0 else r.stderr)


# сразу исправляем уже открытые тикеты через API
HELPER = "1504526467747545178"; ADMIN_ALL = "1562118355626754089"; VIEW = 1024
n = 0
for c in req("GET", f"/guilds/{GUILD}/channels"):
    if c.get("type") != 0: continue
    if not (c["name"].startswith("ticket-") or "Обращение #" in (c.get("topic") or "")): continue
    ow = [o for o in c.get("permission_overwrites", []) if o["id"] not in (ADMIN_ALL, HELPER)]
    ow.append({"id": HELPER, "type": 0, "allow": "0", "deny": str(VIEW)})
    if sorted(map(json.dumps, ow)) != sorted(map(json.dumps, c.get("permission_overwrites", []))):
        req("PATCH", f"/channels/{c['id']}", {"permission_overwrites": ow}); n += 1; time.sleep(0.5)
print(f"исправлено открытых тикетов: {n}. Новые тикеты бот будет закрывать от хелперов сам.")
