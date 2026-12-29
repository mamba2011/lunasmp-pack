# Защита от скам-ссылок (сокращённые, поддельные Steam/Discord).
# scamlinks — показать, почему пропустило, и найти такие сообщения; scamlinks apply — включить правило, удалить их, тайм-аут авторам
import datetime as dt, json, os, subprocess, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot")
ALERT = "1577076307009863782"  # куда присылать уведомления (logs-bota)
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
H = {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (scamlinks, 1.0)", "Content-Type": "application/json"}
def req(method, path, body=None):
    for _ in range(5):
        r = urllib.request.Request(API + path, method=method, headers=H, data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            raise RuntimeError(f"{method} {path}: {e.code} {e.read()[:400]}")
NAME = "Vertex: сокращённые и поддельные ссылки"
RX = [r"(?i)\b(?:shorturl\.[a-z]+|bit\.ly|tinyurl\.com|goo\.su|clck\.ru|cutt\.ly|is\.gd|v\.gd|t\.ly|rb\.gy|ow\.ly|u\.to|vk\.cc|tiny\.cc|rebrand\.ly|surl\.li|qps\.ru|shorter\.me|t\.co)/\S+",
      r"(?i)\b[a-z0-9.-]*(?:steam|stearn|staem|steem)[a-z0-9-]*\.[a-z]{2,}/\S*",
      r"(?i)\b[a-z0-9.-]*(?:discorcl|dlscord|disc0rd|discord-?(?:nitro|gift))[a-z0-9-]*\.[a-z]{2,}/\S*"]
OK = ["*store.steampowered.com*", "*help.steampowered.com*", "*steamcommunity.com*", "*steamdb.info*", "*vertex-smp.ru*"]
def bad(t):
    return any(re.search(p, t) for p in RX) and not any(k.strip("*") in t.lower() for k in OK)
def main():
    apply = "apply" in sys.argv
    roles = req("GET", f"/guilds/{GUILD}/roles"); chans = req("GET", f"/guilds/{GUILD}/channels")
    staff = {x["id"]: x["name"] for x in roles if re.search(r"админ|модер|хелпер|куратор|создател|совладел|администрац|владел", x["name"], re.I) or (x.get("tags") or {}).get("bot_id")}
    rules = req("GET", f"/guilds/{GUILD}/auto-moderation/rules") or []
    print("== Почему пропустил ==")
    for r in rules:
        m = r.get("trigger_metadata") or {}; w = (m.get("keyword_filter") or []) + (m.get("regex_patterns") or [])
        if r["trigger_type"] in (1, 3, 4): print(f"  {'ВКЛ ' if r['enabled'] else 'выкл'} {r['name']}: " + (", ".join(w)[:300] or "встроенный список Discord"))
    try: mod = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8")).get("moderation", {})
    except (OSError, ValueError): mod = {}
    print("  Модерация бота:", {k: mod.get(k) for k in ("enabled", "ai_enabled", "model", "daily_usd_limit")})
    for fn in ("moderation.py", "severe_guard.py"):
        p = os.path.join(BASE, "lunasmp", fn)
        for i, l in enumerate(open(p, encoding="utf-8") if os.path.exists(p) else [], 1):
            if re.search(r"nitro|steam|scam|скам|shorturl|bit\\?\.ly", l, re.I): print(f"  {fn}:{i}: {l.strip()[:260]}")
    print("\n== Такие ссылки за 24 часа ==")
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24); hits = []
    for c in chans:
        if c["type"] not in (0, 5, 2) or re.match(r"(ticket|closed)-", c["name"]): continue
        try: ms = req("GET", f"/channels/{c['id']}/messages?limit=100") or []
        except RuntimeError: continue
        for m in ms:
            if not m["author"].get("bot") and dt.datetime.fromisoformat(m["timestamp"]) > since and bad(m.get("content") or ""): hits.append((c, m))
    who = {}
    for c, m in hits:
        u = m["author"]["id"]
        if u not in who:
            try: who[u] = [staff[r] for r in req("GET", f"/guilds/{GUILD}/members/{u}")["roles"] if r in staff]
            except RuntimeError: who[u] = None
        print(f"  #{c['name']} · {m['author']['username']} · {m['content'][:120]!r}" + (f" · СОТРУДНИК ({', '.join(who[u])}), поэтому бот его не трогает" if who[u] else ""))
    if not hits: print("  не нашёл (возможно, уже удалили)")
    if not apply: print("\nЭто просмотр. Включить защиту, удалить эти сообщения и выдать авторам тайм-аут на сутки: scamlinks apply"); return
    print("\n== Делаю ==")
    old = next((r for r in rules if r["name"] == NAME), None)
    w = {"name": NAME, "event_type": 1, "enabled": True, "trigger_metadata": {"regex_patterns": RX, "allow_list": OK}, "exempt_roles": list(staff)[:20],
         "actions": [{"type": 1, "metadata": {"custom_message": "Сокращённые и подозрительные ссылки запрещены. Пришлите обычную ссылку."}}, {"type": 2, "metadata": {"channel_id": ALERT}}]}
    if old: req("PATCH", f"/guilds/{GUILD}/auto-moderation/rules/{old['id']}", w)
    else: req("POST", f"/guilds/{GUILD}/auto-moderation/rules", dict(w, trigger_type=1))
    print("  правило включено: такие сообщения не отправятся")
    for c, m in hits:
        if who[m["author"]["id"]]: print("  сотрудника не трогаю:", m["author"]["username"]); continue
        try: req("DELETE", f"/channels/{c['id']}/messages/{m['id']}"); print(f"  удалено в #{c['name']}: {m['author']['username']}")
        except RuntimeError as e: print("  не удалил:", e)
    until = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)).isoformat()
    for u in {m["author"]["id"]: m["author"]["username"] for _, m in hits}.items():
        if who[u[0]] is None or who[u[0]]: continue
        try: req("PATCH", f"/guilds/{GUILD}/members/{u[0]}", {"communication_disabled_until": until}); print("  тайм-аут на сутки:", u[1])
        except RuntimeError as e: print("  тайм-аут не выдан:", u[1], e)
    print("ГОТОВО")
main()
