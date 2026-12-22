# Вернуть градиентные (и голографические) цвета ролям после того, как бусты слетели.
# Берёт последние градиенты каждой роли из журнала аудита Discord (хранится 45 дней) и ставит их обратно.
# Запуск: vx rolecolors          — вернуть
#         vx rolecolors --dry    — только показать, ничего не менять
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"
BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
DRY = "--dry" in sys.argv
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
def req(method, path, body=None):
    r = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (rolecolors, 1.0)",
                 "X-Audit-Log-Reason": "Restore role gradients after boost"})
    for a in range(5):
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); time.sleep(0.3); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429 and a < 4: time.sleep(float(json.loads(e.read()).get("retry_after", 2)) + 0.5); continue
            raise
hx = lambda v: "—" if v is None else "#%06X" % v
def colors_of(c):
    """Из записи аудита достать {primary,secondary,tertiary} (если она про цвета)."""
    k, nv = c.get("key"), c.get("new_value")
    if k == "colors" and isinstance(nv, dict): return nv
    return None

guild = req("GET", f"/guilds/{GUILD}")
feat = guild.get("features", [])
print("Уровень бустов:", guild.get("premium_tier"), "| бустов:", guild.get("premium_subscription_count"))
if "ENHANCED_ROLE_COLORS" not in feat:
    print("ВНИМАНИЕ: у сервера пока нет функции градиентных ролей (ENHANCED_ROLE_COLORS). Нужно больше бустов — Discord не даст поставить градиент.")
roles = {r["id"]: r for r in req("GET", f"/guilds/{GUILD}/roles")}

# журнал аудита: ROLE_UPDATE = 31, ROLE_CREATE = 30; новые записи идут первыми
found = {}   # role id -> colors (последний градиент)
when = {}
before = None
for page in range(30):
    q = f"/guilds/{GUILD}/audit-logs?action_type=31&limit=100" + (f"&before={before}" if before else "")
    log = req("GET", q)
    ents = log.get("audit_log_entries", [])
    if not ents: break
    for e in ents:
        rid = e.get("target_id")
        if rid in found: continue
        for c in e.get("changes", []) or []:
            col = colors_of(c)
            if col and col.get("secondary_color") is not None:
                found[rid] = {"primary_color": col.get("primary_color"), "secondary_color": col.get("secondary_color"),
                              "tertiary_color": col.get("tertiary_color")}
                when[rid] = ((int(e["id"]) >> 22) + 1420070400000) // 1000
                break
    before = ents[-1]["id"]
    if len(ents) < 100: break

print(f"\nГрадиентов найдено в журнале: {len(found)}\n")
fixed = skipped = failed = 0
for r in sorted(roles.values(), key=lambda r: -r["position"]):
    cur = r.get("colors") or {}
    old = found.get(r["id"])
    if not old:
        if cur.get("secondary_color") is not None: print(f"  ✓ {r['name']}: градиент на месте ({hx(cur.get('primary_color'))} → {hx(cur.get('secondary_color'))})")
        continue
    if cur.get("secondary_color") == old["secondary_color"] and cur.get("primary_color") == old["primary_color"]:
        print(f"  ✓ {r['name']}: уже как было"); skipped += 1; continue
    holo = old.get("tertiary_color") is not None
    line = f"{r['name']}: {hx(old['primary_color'])} → {hx(old['secondary_color'])}" + (" (голографический)" if holo else "") \
           + f"  [было в журнале {time.strftime('%d.%m %H:%M', time.localtime(when[r['id']]))}]"
    if DRY: print("  • вернул бы", line); continue
    try:
        req("PATCH", f"/guilds/{GUILD}/roles/{r['id']}", {"colors": old})
        print("  ✔ вернул", line); fixed += 1
    except urllib.error.HTTPError as e:
        print("  ✖ не удалось", line, "—", e.code, e.read().decode()[:200]); failed += 1
print(f"\nИтог: возвращено {fixed}, уже было {skipped}, ошибок {failed}" + (" (пробный запуск, ничего не менял)" if DRY else ""))
roles_wo = [r["name"] for r in roles.values() if r["id"] not in found and not (r.get("colors") or {}).get("secondary_color") and r["id"] != GUILD and not r.get("managed")]
if roles_wo: print("Без градиента в журнале (если у них тоже был градиент — скажи, какой):", ", ".join(roles_wo[:40]))
