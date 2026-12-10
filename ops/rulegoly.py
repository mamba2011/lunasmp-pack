# Добавляет пункт про убийство "голых" в embed "3. Игровой процесс" канала правил.
# Без аргументов: только показывает. С "apply": редактирует сообщение.
import json, os, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
RULES = "1493002900954419276"; API = "https://discord.com/api/v10"
BASE = os.path.expanduser("~/apps/lunasmp-bot")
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
H = {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (rules, 1.0)", "Content-Type": "application/json"}
def req(method, path, body=None):
    r = urllib.request.Request(API + path, method=method, headers=H,
                               data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
TEXT = ("Запрещено убивать игроков без брони и оружия («голых»), если они не нападают первыми и не мешают вам.\n"
        "Наказание: предупреждение; повторно после предупреждения — бан 1 сутки; систематически — бан 3 суток.")
me = req("GET", "/users/@me")["id"]
for m in req("GET", f"/channels/{RULES}/messages?limit=50"):
    if m["author"]["id"] != me or not m.get("embeds"): continue
    e = m["embeds"][0]
    if not (e.get("title") or "").startswith("3."): continue
    d = e.get("description") or ""
    if "голых" in d:
        print("Пункт уже есть, ничего не меняю."); sys.exit()
    nums = [int(x) for x in re.findall(r"\*\*3\.(\d+)", d)] or [0]
    n = f"3.{max(nums)+1}"
    item = f"**{n} · Убийство «голых».** {TEXT}"
    nd = d.rstrip() + "\n\n" + item
    if len(nd) > 4096: sys.exit("слишком длинно для embed")
    print("Сообщение:", m["id"], "| новый пункт:", n); print(item)
    if "apply" in sys.argv[1:]:
        ne = {k: e[k] for k in ("title", "color", "footer", "image", "thumbnail", "author", "fields") if k in e}
        ne["description"] = nd
        req("PATCH", f"/channels/{RULES}/messages/{m['id']}", {"embeds": [ne] + m["embeds"][1:]})
        print("ГОТОВО: пункт добавлен в канал правил.")
    else:
        print("\nПредпросмотр. Для записи запусти с apply.")
    sys.exit()
print("Не нашёл embed '3. ...' от бота в канале правил.")
