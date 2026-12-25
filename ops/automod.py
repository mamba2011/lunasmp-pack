# Анти-спам и запрет чужих IP/инвайтов через встроенный AutoMod Discord.
# Без аргументов — показывает, что сейчас стоит. С "apply" — создаёт/обновляет правила "Vertex: …".
import json, os, re, sys, time, urllib.request, urllib.error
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
H = {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (automod, 1.0)", "Content-Type": "application/json"}
def req(method, path, body=None):
    for _ in range(5):
        r = urllib.request.Request(API + path, method=method, headers=H, data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            raise RuntimeError(f"{method} {path}: {e.code} {e.read()[:400]}")
TYPES = {1: "слова/шаблоны", 3: "спам (Discord)", 4: "готовые списки", 5: "массовые упоминания", 6: "профиль"}
rules = req("GET", f"/guilds/{GUILD}/auto-moderation/rules") or []
print("Сейчас правил AutoMod:", len(rules))
for r in rules:
    print(f"  {'ВКЛ ' if r['enabled'] else 'выкл'} · {r['name']} · {TYPES.get(r['trigger_type'], r['trigger_type'])}")
staff = [x["id"] for x in req("GET", f"/guilds/{GUILD}/roles")
         if re.search(r"админ|модер|хелпер|куратор|создател|совладел|администрац|владел", x["name"], re.I) or (x.get("tags") or {}).get("bot_id")]
MSG = "Реклама других серверов здесь запрещена."
block = lambda msg: {"type": 1, "metadata": {"custom_message": msg}}
alert = {"type": 2, "metadata": {"channel_id": ALERT}}
timeout = lambda s: {"type": 3, "metadata": {"duration_seconds": s}}
WANT = [
    {"name": "Vertex · IP чужих серверов", "event_type": 1, "trigger_type": 1,
     "trigger_metadata": {
         "regex_patterns": [
             r"\b(?:\d{1,3}\.){3}\d{1,3}(?::\d{2,5})?\b",
             r"\b(?:play|mc|join|server|srv|pvp|smp)\.[a-z0-9-]+\.[a-z]{2,}\b",
             r"\b[a-z0-9-]+\.[a-z]{2,}:\d{4,5}\b",
             r"(?:айпи|ip|адрес)\s*(?:сервера|серва)?\s*[:\-]?\s*[a-z0-9-]+\.[a-z]{2,}",
         ],
         "allow_list": ["*vertex-smp.ru*", "*discord.gg/vertex-smp*", "*t.me/Vertex_SMP*"]},
     "actions": [block(MSG), alert, timeout(600)], "exempt_roles": staff},
    {"name": "Vertex: массовые упоминания", "event_type": 1, "trigger_type": 5,
     "trigger_metadata": {"mention_total_limit": 6, "mention_raid_protection_enabled": True},
     "actions": [block("Слишком много упоминаний в одном сообщении."), alert, timeout(600)], "exempt_roles": staff},
    {"name": "Vertex: спам", "event_type": 1, "trigger_type": 3, "trigger_metadata": {},
     "actions": [block("Сообщение похоже на спам и не отправлено."), alert], "exempt_roles": staff},
]
if "apply" not in sys.argv:
    print("\nБудет добавлено/обновлено:")
    have = {r["trigger_type"] for r in rules}
    for w in WANT:
        if not (w["trigger_type"] in (3, 5) and w["trigger_type"] in have): print("  •", w["name"])
    print("\nИсключения (их не трогает): роли администрации и боты —", len(staff), "ролей")
    print("Предпросмотр. Чтобы включить: automod apply"); sys.exit()
by_name = {r["name"]: r for r in rules}
have = {r["trigger_type"] for r in rules}
for w in WANT:
    if w["trigger_type"] in (3, 5) and w["trigger_type"] in have:
        print("уже есть, не трогаю:", TYPES[w["trigger_type"]]); continue
    w["enabled"] = True
    old = by_name.get(w["name"])
    try:
        if old:
            body = {k: v for k, v in w.items() if k not in ("trigger_type",)}
            req("PATCH", f"/guilds/{GUILD}/auto-moderation/rules/{old['id']}", body); print("обновлено:", w["name"])
        else:
            req("POST", f"/guilds/{GUILD}/auto-moderation/rules", w); print("создано:", w["name"])
    except RuntimeError as e:
        print("ОШИБКА:", w["name"], "—", e)
print("ГОТОВО. Уведомления о срабатываниях — в logs-bota.")
