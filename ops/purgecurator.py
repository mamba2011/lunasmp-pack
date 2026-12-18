# Разрешает /очистить ролям куратора (purge.extra_role_ids в config.json) + правка проверки в commands.py.
import json, os, re, shutil, subprocess, sys, urllib.request
BASE = os.path.expanduser("~/apps/lunasmp-bot"); GUILD = "1485717760544870484"
CMD = os.path.join(BASE, "lunasmp", "commands.py"); CFG = os.path.join(BASE, "config.json")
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
r = urllib.request.Request(f"https://discord.com/api/v10/guilds/{GUILD}/roles",
                           headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (purge, 1.0)"})
roles = json.load(urllib.request.urlopen(r))
cur = [x for x in roles if "куратор" in x["name"].lower()]
if not cur: sys.exit("не нашёл роль с «куратор» в названии — ничего не изменено")
for x in cur: print("роль куратора:", x["name"], x["id"])
old_src = open(CMD, encoding="utf-8").read(); old_cfg = open(CFG, encoding="utf-8").read()
OLD = "if not purge_rank_allowed(actor,roles,guild,client.c['purge'].get('minimum_role_id','')):"
NEW = ("if not (purge_rank_allowed(actor,roles,guild,client.c['purge'].get('minimum_role_id','')) or "
       "any(str(r.id) in {str(x) for x in client.c['purge'].get('extra_role_ids',[])} for r in actor.roles)):")
src = old_src
if NEW not in src:
    if OLD not in src: sys.exit("строка проверки в commands.py не найдена — ничего не изменено")
    src = src.replace(OLD, NEW, 1)
cfg = json.loads(old_cfg)
ex = {str(x) for x in cfg["purge"].get("extra_role_ids", [])} | {x["id"] for x in cur}
cfg["purge"]["extra_role_ids"] = sorted(ex)
shutil.copy(CMD, CMD + ".bak-purge"); shutil.copy(CFG, CFG + ".bak-purge")
open(CMD, "w", encoding="utf-8").write(src)
open(CFG, "w", encoding="utf-8").write(json.dumps(cfg, ensure_ascii=False, indent=2))
chk = subprocess.run([os.path.join(BASE, ".venv/bin/python"), "-c", "import lunasmp.commands, lunasmp.bot"],
                     cwd=BASE, capture_output=True, text=True)
if chk.returncode != 0:
    open(CMD, "w", encoding="utf-8").write(old_src); open(CFG, "w", encoding="utf-8").write(old_cfg)
    sys.exit("ОШИБКА импорта, всё откатил:\n" + chk.stderr[-1500:])
uid = os.getuid(); env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{uid}")
p = subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=env, capture_output=True, text=True)
print("ГОТОВО: куратору разрешена /очистить, бот перезапущен" if p.returncode == 0 else "ошибка перезапуска: " + p.stderr)
