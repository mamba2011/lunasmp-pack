import json, os, re, shutil, subprocess, sys, urllib.request
BASE = os.path.expanduser("~/apps/lunasmp-bot"); PKG = os.path.join(BASE, "lunasmp")
GUILD = "1485717760544870484"; FORUM = "1505325216384155749"; API = "https://discord.com/api/v10"
SRC = '"""Логи наказаний: следит за постами в форуме, ждёт 2 скриншота 12 часов, иначе выдаёт варн."""\nimport asyncio, logging, os, re, sqlite3, time\nimport discord\n\nFORUM_ID = 1505325216384155749\nCURATOR_ROLE = 1577241757052047400\nHOURS = 12\nINTERVAL = 300\nlog = logging.getLogger("punish_watch")\nDB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "guard.sqlite3")\nIMG = (".png", ".jpg", ".jpeg", ".webp", ".gif")\n\n\ndef _db():\n    c = sqlite3.connect(DB)\n    c.execute("create table if not exists punish_watch(thread_id integer primary key, admin_id integer, staff text,"\n              " created real, status text, reminded integer default 0)")\n    return c\n\n\ndef _is_img(a):\n    return (a.content_type or "").startswith("image/") or a.filename.lower().endswith(IMG)\n\n\ndef _warn_channel(guild):\n    for ch in guild.text_channels:\n        if "варн" in ch.name.lower():\n            return ch\n    return None\n\n\nasync def _check(client):\n    forum = client.get_channel(FORUM_ID) or await client.fetch_channel(FORUM_ID)\n    threads = list(getattr(forum, "threads", []))\n    try:\n        async for t in forum.archived_threads(limit=50):\n            threads.append(t)\n    except Exception:\n        pass\n    con = _db()\n    now = time.time()\n    seen = set()\n    for t in threads:\n        if t.id in seen:\n            continue\n        seen.add(t.id)\n        row = con.execute("select admin_id, staff, created, status, reminded from punish_watch where thread_id=?", (t.id,)).fetchone()\n        if row and row[3] != "wait":\n            continue\n        if not row:\n            try:\n                starter = await t.fetch_message(t.id)\n            except Exception:\n                continue\n            ft = starter.embeds[0].footer.text if starter.embeds and starter.embeds[0].footer else ""\n            m = re.match(r"vx-punish:(\\d+):([^:]*):(\\d+)", ft or "")\n            if not m:\n                continue\n            row = (int(m.group(1)), m.group(2), int(m.group(3)) / 1000, "wait", 0)\n            con.execute("insert into punish_watch values(?,?,?,?,?,0)", (t.id, row[0], row[1], row[2], "wait"))\n            con.commit()\n        admin_id, staff, created, status, reminded = row\n        imgs = 0\n        async for msg in t.history(limit=100):\n            if msg.id == t.id or msg.webhook_id or msg.author.id == client.user.id:\n                continue\n            imgs += sum(1 for a in msg.attachments if _is_img(a))\n        who = f"<@{admin_id}>" if admin_id else staff\n        if imgs >= 2:\n            con.execute("update punish_watch set status=\'ok\' where thread_id=?", (t.id,)); con.commit()\n            await t.send("Доказательства получены, наказание оформлено.")\n            continue\n        age = now - created\n        if age >= HOURS * 3600:\n            con.execute("update punish_watch set status=\'warned\' where thread_id=?", (t.id,)); con.commit()\n            await t.send(f"Срок 12 часов истёк, скриншотов: {imgs} из 2. Выдан варн.")\n            reason = f"Не предоставил доказательства к наказанию {t.mention} за 12 часов (нужно 2 скриншота, прикреплено {imgs})."\n            try:\n                from .staff_warns import issue_warn\n                key = f"id:{admin_id}" if admin_id else f"nick:{staff.lower()}"\n                await issue_warn(forum.guild, key, staff, reason, 0, mention=(f"<@{admin_id}>" if admin_id else None))\n            except ImportError:\n                wch = _warn_channel(forum.guild)\n                if wch:\n                    await wch.send(f"**Варн:** {who} ({staff})\\n**Причина:** {reason}\\n<@&{CURATOR_ROLE}>",\n                                   allowed_mentions=discord.AllowedMentions(users=True, roles=True))\n        elif age >= (HOURS - 2) * 3600 and not reminded:\n            con.execute("update punish_watch set reminded=1 where thread_id=?", (t.id,)); con.commit()\n            await t.send(f"{who}, осталось меньше 2 часов, чтобы прикрепить 2 скриншота. Сейчас: {imgs} из 2.",\n                         allowed_mentions=discord.AllowedMentions(users=True))\n    con.close()\n\n\nasync def _run(client):\n    await client.wait_until_ready()\n    while not client.is_closed():\n        try:\n            await _check(client)\n        except Exception:\n            log.exception("punish_watch")\n        await asyncio.sleep(INTERVAL)\n\n\ndef start_punish_watch(client):\n    if getattr(client, "_punish_watch_started", False):\n        return\n    client._punish_watch_started = True\n    try:\n        asyncio.get_running_loop().create_task(_run(client))\n    except RuntimeError:\n        client.loop.create_task(_run(client))\n'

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
mod = os.path.join(PKG, "punish_watch.py"); botp = os.path.join(PKG, "bot.py")
if not os.path.exists(botp): botp = os.path.join(BASE, "bot.py")
bak = botp + ".bak-punish"
old_bot = open(botp, encoding="utf-8").read()
had_mod = os.path.exists(mod)
open(mod, "w", encoding="utf-8").write(SRC)
bot = old_bot
if "start_punish_watch" not in bot:
    shutil.copy(botp, bak)
    lines = bot.splitlines(keepends=True)
    imp = next((i for i, l in enumerate(lines) if l.startswith("from .severe_guard import") or l.startswith("from .vertex_support import")), None)
    call = next((i for i, l in enumerate(lines) if "start_support_loop(self)" in l and "import" not in l), None)
    if imp is None or call is None:
        sys.exit("не нашёл места в bot.py для подключения (import=%s call=%s) — ничего не изменено" % (imp, call))
    ind = lines[call][:len(lines[call]) - len(lines[call].lstrip())]
    lines.insert(call + 1, ind + "start_punish_watch(self)\n")
    lines.insert(imp + 1, "from .punish_watch import start_punish_watch\n")
    bot = "".join(lines)
    open(botp, "w", encoding="utf-8").write(bot)
    print("bot.py: подключено (бэкап %s)" % bak)
else:
    print("bot.py: уже подключено")
chk = subprocess.run([os.path.join(BASE, ".venv/bin/python"), "-c", "import lunasmp.punish_watch, lunasmp.bot"], cwd=BASE, capture_output=True, text=True)
if chk.returncode != 0:
    open(botp, "w", encoding="utf-8").write(old_bot)
    if not had_mod: os.remove(mod)
    sys.exit("ОШИБКА импорта, всё откатил:\n" + chk.stderr[-1500:])
uid = os.getuid(); env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{uid}", DBUS_SESSION_BUS_ADDRESS=f"unix:path=/run/user/{uid}/bus")
r = subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=env, capture_output=True, text=True)
print("перезапуск бота:", "OK" if r.returncode == 0 else r.stderr)
hooks = [h for h in req("GET", f"/channels/{FORUM}/webhooks") if h.get("name") == "Vertex — наказания" and h.get("token")]
h = hooks[0] if hooks else req("POST", f"/channels/{FORUM}/webhooks", {"name": "Vertex — наказания"})
print("\n===== ДОБАВЬ ЭТУ СТРОКУ В plugins/VertexStaffReport/config.yml =====")
print('punish-webhook-url: "https://discord.com/api/webhooks/%s/%s"' % (h["id"], h["token"]))
print("===== КОНЕЦ =====")
