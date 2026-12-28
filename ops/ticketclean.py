# Автоудаление закрытых тикетов: canal closed-* старше N часов → переписка файлом в архив → удалить.
# ticketclean          — показать закрытые тикеты, ничего не менять
# ticketclean apply    — включить (по умолчанию через 12 ч после закрытия), создать канал архива
# ticketclean apply hours=24 — своё время
import json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.error
BASE = os.path.expanduser("~/apps/lunasmp-bot"); PKG = os.path.join(BASE, "lunasmp"); CFGP = os.path.join(BASE, "config.json")
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"
SRC = '"""Автоудаление закрытых тикетов (closed-*): переписка сохраняется файлом в архив, затем канал удаляется."""\nimport asyncio, io, logging, time\nimport discord\n\nlog = logging.getLogger("ticket_cleanup")\n\n\ndef _cfg(client):\n    c = getattr(client, "c", None) or {}\n    return c.get("ticket_cleanup", {}) if isinstance(c, dict) else {}\n\n\ndef _listen(client, fn, event):\n    if hasattr(client, "add_listener"):\n        client.add_listener(fn, event); return\n    orig = getattr(client, event, None)\n\n    async def wrapped(*a):\n        await fn(*a)\n        if orig: await orig(*a)\n    setattr(client, event, wrapped)\n\n\nasync def _transcript(ch):\n    lines = [f"#{ch.name} · {ch.topic or \'\'}", ""]\n    async for m in ch.history(limit=None, oldest_first=True):\n        t = m.content or ""\n        for e in m.embeds:\n            parts = [e.title, e.description] + [f"{f.name}: {f.value}" for f in e.fields]\n            t += " [карточка] " + " | ".join(p for p in parts if p)\n        for a in m.attachments:\n            t += f" [файл] {a.url}"\n        lines.append(f"[{m.created_at.strftime(\'%d.%m.%Y %H:%M\')} UTC] {m.author.display_name}: {t.strip()}")\n    return "\\n".join(lines).encode("utf-8")\n\n\nasync def sweep(client):\n    cfg = _cfg(client)\n    if not cfg.get("enabled", True):\n        return 0\n    hours = float(cfg.get("delete_after_hours", 12))\n    arch_id = int(cfg.get("archive_channel_id", 0) or 0)\n    arch = client.get_channel(arch_id) if arch_id else None\n    if arch is None and arch_id:\n        try: arch = await client.fetch_channel(arch_id)\n        except Exception: arch = None\n    now, done = time.time(), 0\n    for g in client.guilds:\n        for ch in list(g.text_channels):\n            if not ch.name.startswith("closed-"):\n                continue\n            last = None\n            async for m in ch.history(limit=1):\n                last = m\n            ts = (last.created_at if last else ch.created_at).timestamp()\n            if now - ts < hours * 3600:\n                continue\n            try:\n                if arch is not None:\n                    data = await _transcript(ch)\n                    await arch.send(content=(f"Архив **#{ch.name}** · {ch.topic or \'\'}")[:1900],\n                                    file=discord.File(io.BytesIO(data), filename=f"{ch.name}.txt"),\n                                    allowed_mentions=discord.AllowedMentions.none())\n                elif cfg.get("require_archive", True):\n                    continue\n                await ch.delete(reason="Закрытый тикет: автоудаление")\n                done += 1\n                await asyncio.sleep(2)\n            except Exception:\n                log.exception("ticket_cleanup %s", ch.name)\n    return done\n\n\nasync def _loop(client):\n    await client.wait_until_ready()\n    await asyncio.sleep(30)\n    while not client.is_closed():\n        try:\n            n = await sweep(client)\n            if n: log.info("ticket_cleanup: удалено %s", n)\n        except Exception:\n            log.exception("ticket_cleanup sweep")\n        await asyncio.sleep(600)\n\n\ndef start_ticket_cleanup(client):\n    if getattr(client, "_vx_tclean", False):\n        return\n    client._vx_tclean = True\n\n    async def on_ready():\n        if getattr(client, "_vx_tclean_task", None) is None:\n            client._vx_tclean_task = asyncio.ensure_future(_loop(client))\n    _listen(client, on_ready, "on_ready")\n'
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
H = {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (ticketclean, 1.0)", "Content-Type": "application/json"}
def req(method, path, body=None):
    for _ in range(5):
        r = urllib.request.Request(API + path, method=method, headers=H, data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise RuntimeError(f"{method} {path}: {e.code} {e.read()[:300]}")
args = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a); APPLY = "apply" in sys.argv
hours = float(args.get("hours", "12"))
chans = req("GET", f"/guilds/{GUILD}/channels")
closed = [c for c in chans if c["name"].startswith("closed-")]
now = time.time()
print(f"Закрытых тикетов (closed-*): {len(closed)}")
for c in closed:
    ms = req("GET", f"/channels/{c['id']}/messages?limit=1") or []
    ts = time.mktime(time.strptime(ms[0]["timestamp"][:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone if ms else now
    h = (now - ts) / 3600
    print(f"  {c['name']}: закрыт ~{h:.0f} ч назад — {'удалится сразу' if h >= hours else f'удалится через {hours - h:.0f} ч'}")
if not APPLY:
    print(f"\nПредпросмотр. Включить: ticketclean apply  (через {hours:.0f} ч после закрытия; своё время: hours=24)"); sys.exit()

cfg = json.load(open(CFGP, encoding="utf-8")); tc = cfg.get("ticket_cleanup", {})
arch = tc.get("archive_channel_id")
if str(arch) not in {c["id"] for c in chans}:
    me = req("GET", "/users/@me")["id"]
    senior = [str(x) for x in (cfg.get("staff_watch", {}) or {}).get("senior_role_ids", [])]
    VIEW, HIST, SEND, ATT = 1 << 10, 1 << 16, 1 << 11, 1 << 15
    ows = [{"id": GUILD, "type": 0, "allow": "0", "deny": str(VIEW)}, {"id": me, "type": 1, "allow": str(VIEW | HIST | SEND | ATT), "deny": "0"}] + \
          [{"id": r, "type": 0, "allow": str(VIEW | HIST), "deny": "0"} for r in senior]
    ch = req("POST", f"/guilds/{GUILD}/channels", {"name": "⟨🗂⟩-архив-тикетов", "type": 0,
             "topic": "Переписка закрытых тикетов перед удалением. Только старшая администрация.", "permission_overwrites": ows})
    arch = ch["id"]; print("создан канал архива:", ch["name"], "(видит старшая администрация)")
tc.update({"enabled": True, "delete_after_hours": hours, "archive_channel_id": str(arch), "require_archive": True})
cfg["ticket_cleanup"] = tc
old_cfg = open(CFGP, encoding="utf-8").read()
open(CFGP, "w", encoding="utf-8").write(json.dumps(cfg, ensure_ascii=False, indent=2))
mod = os.path.join(PKG, "ticket_cleanup.py"); botp = os.path.join(PKG, "bot.py")
old_bot = open(botp, encoding="utf-8").read(); had = os.path.exists(mod)
open(mod, "w", encoding="utf-8").write(SRC)
if "start_ticket_cleanup" not in old_bot:
    L = old_bot.splitlines(keepends=True)
    imp = next(i for i, l in enumerate(L) if l.startswith("from .vertex_support import"))
    call = next(i for i, l in enumerate(L) if "start_support_loop(self)" in l and "import" not in l)
    ind = L[call][:len(L[call]) - len(L[call].lstrip())]
    L.insert(call + 1, ind + "start_ticket_cleanup(self)\n"); L.insert(imp + 1, "from .ticket_cleanup import start_ticket_cleanup\n")
    shutil.copy(botp, botp + ".bak-tclean"); open(botp, "w", encoding="utf-8").write("".join(L))
chk = subprocess.run([os.path.join(BASE, ".venv/bin/python"), "-c", "import lunasmp.ticket_cleanup, lunasmp.bot"], cwd=BASE, capture_output=True, text=True)
if chk.returncode != 0:
    open(botp, "w", encoding="utf-8").write(old_bot); open(CFGP, "w", encoding="utf-8").write(old_cfg)
    if not had: os.remove(mod)
    sys.exit("ОШИБКА импорта, всё откатил:\n" + chk.stderr[-1500:])
env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}")
r = subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=env, capture_output=True, text=True)
print("ГОТОВО: автоудаление включено, бот перезапущен" if r.returncode == 0 else "ошибка перезапуска: " + r.stderr)
print(f"Закрытые тикеты удаляются через {hours:.0f} ч после закрытия, переписка уходит в канал архива. Проверка раз в 10 минут.")
