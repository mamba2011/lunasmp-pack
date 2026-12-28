# Полностью выключить Адвент: отключить его в боте (иначе он создаёт каналы заново) и удалить категорию с каналами.
# advremove        — показать, что будет сделано
# advremove apply  — сделать
import json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.error
BASE = os.path.expanduser("~/apps/lunasmp-bot"); BOT = os.path.join(BASE, "lunasmp", "bot.py")
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"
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
H = {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (advremove, 1.0)", "Content-Type": "application/json",
     "X-Audit-Log-Reason": "Advent off"}
def req(method, path):
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, method=method, headers=H)) as r:
                t = r.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise RuntimeError(f"{method} {path}: {e.code} {e.read()[:200]}")
APPLY = "apply" in sys.argv
src = open(BOT, encoding="utf-8").read()
RX = re.compile(r"^(\s*)self\.advent\s*=\s*register_advent\(self\).*$", re.M)
m = RX.search(src); already = "адвент выключен" in src
print("В боте:", "уже выключен" if already else (f"строка {src[:m.start()].count(chr(10))+1}: {m.group(0).strip()} → self.advent=None" if m else "строка запуска не найдена"))
chans = req("GET", f"/guilds/{GUILD}/channels")
cats = [c for c in chans if c["type"] == 4 and re.search(r"адвент|advent", c["name"], re.I)]
kids = [c for c in chans if any(c.get("parent_id") == k["id"] for k in cats)]
print("Удалить в Discord:", ", ".join(c["name"] for c in kids + cats) or "нечего")
if not APPLY: print("\nПредпросмотр. Сделать: advremove apply"); sys.exit()
if m and not already:
    shutil.copy(BOT, BOT + ".bak-advent")
    new = src[:m.start()] + f"{m.group(1)}self.advent=None  # адвент выключен (advremove)" + src[m.end():]
    open(BOT, "w", encoding="utf-8").write(new)
    chk = subprocess.run([os.path.join(BASE, ".venv/bin/python"), "-c", "import lunasmp.bot"], cwd=BASE, capture_output=True, text=True)
    if chk.returncode != 0:
        open(BOT, "w", encoding="utf-8").write(src); sys.exit("ОШИБКА импорта, откатил:\n" + chk.stderr[-1200:])
    env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}")
    r = subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=env, capture_output=True, text=True)
    print("адвент выключен в боте, бот перезапущен" if r.returncode == 0 else "ошибка перезапуска: " + r.stderr)
    time.sleep(8)
for c in kids + cats:
    try: req("DELETE", f"/channels/{c['id']}"); print("удалено:", c["name"]); time.sleep(0.5)
    except RuntimeError as e: print("не удалось:", c["name"], e)
print("ГОТОВО. Вернуть адвент: восстановить lunasmp/bot.py из bot.py.bak-advent и перезапустить бота.")
