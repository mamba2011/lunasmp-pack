# Находит и выключает рассылку про ивенты от бота Vertex. Аргумент delete — ещё и удалить сообщения бота про ивенты за 3 дня.
import json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
GUILD = "1485717760544870484"
BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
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
def req(method, path):
    r = urllib.request.Request(API + path, method=method, headers={"Authorization": "Bot " + T, "User-Agent": "VertexBot (noev, 1.0)"})
    for a in range(5):
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); time.sleep(0.3); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429 and a < 4: time.sleep(float(json.loads(e.read()).get("retry_after", 2)) + 0.5); continue
            if e.code in (403, 404): return None
            raise
WORDS = re.compile(r"ивент|event|испытани|санта|гринч|гонк|вепр|наковальн|кровав|падение луны|гейзер|moonfall|bloodmoon", re.I)

# 1. Конфиг: всё, что похоже на расписание ивентов, выключаем
cfgp = os.path.join(BASE, "config.json")
cfg = json.load(open(cfgp, encoding="utf-8"))
changed = []
def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in list(o.items()):
            p = f"{path}.{k}" if path else k
            if re.search(r"event|ивент|schedule|announce", p, re.I) and isinstance(v, dict) and v.get("enabled") is True:
                v["enabled"] = False; changed.append(p)
            walk(v, p)
walk(cfg)
print("== конфиг бота ==")
for p in changed: print("  выключено:", p)
if not changed: print("  включённых разделов с ивентами в config.json нет")
else:
    shutil.copy(cfgp, cfgp + ".bak-noevents-" + time.strftime("%Y%m%d%H%M%S"))
    json.dump(cfg, open(cfgp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# 2. Таймеры systemd
uid = os.getuid(); env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{uid}", DBUS_SESSION_BUS_ADDRESS=f"unix:path=/run/user/{uid}/bus")
t = subprocess.run(["systemctl", "--user", "list-timers", "--all", "--no-pager"], env=env, capture_output=True, text=True).stdout
print("== таймеры бота ==\n" + t)
for line in t.splitlines():
    m = re.search(r"(\S*(event|ивент|announce|moon|schedule)\S*\.timer)", line, re.I)
    if m:
        subprocess.run(["systemctl", "--user", "disable", "--now", m.group(1)], env=env)
        print("  таймер выключен:", m.group(1)); changed.append(m.group(1))

# 3. Где в коде бота шлются ивенты
g = subprocess.run(["grep", "-rlniE", "ивент|event_schedule|events_schedule|send_event|announce_event", "lunasmp"], cwd=BASE, capture_output=True, text=True).stdout
print("== файлы бота, где упоминаются ивенты ==\n" + (g or "  нет"))

# 4. Сообщения бота про ивенты за 3 дня
me = req("GET", "/users/@me")["id"]
since = datetime.now(timezone.utc) - timedelta(days=3)
found = []
for c in req("GET", f"/guilds/{GUILD}/channels") or []:
    if c["type"] not in (0, 5): continue
    for m in req("GET", f"/channels/{c['id']}/messages?limit=50") or []:
        if m["author"]["id"] != me: continue
        if datetime.fromisoformat(m["timestamp"].replace("Z", "+00:00")) < since: continue
        text = (m.get("content") or "") + " " + " ".join((e.get("title") or "") + " " + (e.get("description") or "") for e in m.get("embeds", []))
        if WORDS.search(text) and not re.search(r"правил|changelog|памятк|проверк", text, re.I):
            found.append((c, m, text))
print(f"== сообщения бота про ивенты за 3 дня: {len(found)} ==")
for c, m, text in found:
    print(f"  #{c['name']} {m['timestamp'][:16]} | {text.strip()[:90]}")
    if "delete" in sys.argv[1:]:
        req("DELETE", f"/channels/{c['id']}/messages/{m['id']}"); print("    удалено")

if changed:
    r = subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=env, capture_output=True, text=True)
    print("перезапуск бота:", "OK" if r.returncode == 0 else r.stderr)
