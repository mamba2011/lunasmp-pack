# Закрытые каналы: два для Discord Support (видят Support, Head, Создатель, Mambyx) и «консоль» + «родительский контроль» (только Создатель и Mambyx).
# privchan — создать недостающие и выставить доступ; privchan show — только показать
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot")
ME, CREATOR, LOGS = "1198252682385838220", "1485727606861988000", "1577076307009863782"
SEE, WRITE = 1 << 10 | 1 << 16, 1 << 11 | 1 << 14 | 1 << 15 | 1 << 38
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
    for _ in range(6):
        r = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (privchan, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
def main():
    show = "show" in sys.argv; g = req("GET", f"/guilds/{GUILD}"); roles = g["roles"]; chans = req("GET", f"/guilds/{GUILD}/channels")
    head = next((r for r in roles if re.search(r"head\s+discord\s+support", r["name"], re.I)), None)
    sup = next((r for r in roles if re.search(r"discord\s+support", r["name"], re.I) and r is not head), None)
    if not head or not sup: sys.exit("Не нашёл роли Discord Support")
    cats = {c["id"]: c for c in chans if c["type"] == 4}
    staff = next((c for c in cats.values() if re.search(r"ста[фв]+", c["name"], re.I)), None)
    logs = cats.get(next((c.get("parent_id") for c in chans if c["id"] == LOGS), None)) or next((c for c in cats.values() if re.search(r"лог", c["name"], re.I)), None)
    if not staff or not logs: sys.exit(f"Не нашёл раздел {'стафф-каналов' if not staff else 'логов'}. Разделы: " + ", ".join(c["name"] for c in cats.values()))
    m = next((m for c in chans if (m := re.match(r"^([^\w\s])[^\w]+?([^\w\s-])-\w", c["name"]))), None); L, R = (m[1], m[2]) if m else ("⟨", "⟩")
    A = lambda i, w, t=0: {"id": i, "type": t, "allow": str(SEE | (WRITE if w else 0)), "deny": "0" if w else str(1 << 11 | 1 << 38)}
    two = lambda w: [A(ME, w, 1), A(CREATOR, w)]
    PLAN = [("support-чат", "💬", staff, "Общение команды Discord Support", two(1) + [A(head["id"], 1), A(sup["id"], 1)]),
            ("support-объявления", "📌", staff, "Важное для Discord Support. Пишут Head, Создатель и Mambyx", two(1) + [A(head["id"], 1), A(sup["id"], 0)]),
            ("консоль", "🖥️", logs, "Консоль сервера, только чтение. Видят Создатель и Mambyx", two(0)),
            ("родительский-контроль", "🔒", logs, "Видят только Создатель и Mambyx", two(1))]
    ids = {}
    for name, em, cat, topic, ow in PLAN:
        ow = [{"id": GUILD, "type": 0, "allow": "0", "deny": str(1 << 10)}] + ow
        old = next((c for c in chans if c["type"] == 0 and c.get("parent_id") == cat["id"] and re.sub(r"^\W+", "", c["name"]) == name), None)
        if show: print(f"  {name}: {'уже есть' if old else 'будет создан'} в разделе «{cat['name']}»"); continue
        try:
            if old: req("PATCH", f"/channels/{old['id']}", {"permission_overwrites": ow}); ids[name] = old["id"]; print(f"  доступ обновлён: {old['name']}")
            else: c = req("POST", f"/guilds/{GUILD}/channels", {"name": f"{L}{em}{R}-{name}", "type": 0, "parent_id": cat["id"], "topic": topic, "permission_overwrites": ow}); ids[name] = c["id"]; print(f"  создан: {c['name']} в разделе «{cat['name']}»")
        except urllib.error.HTTPError as e: print(f"  {name}: НЕ ВЫШЛО {e.code} {e.read()[:200].decode(errors='replace')}")
    mem, after = [], "0"
    while x := req("GET", f"/guilds/{GUILD}/members?limit=1000&after={after}"):
        mem += x; after = x[-1]["user"]["id"]
        if len(x) < 1000: break
    adm = {r["id"]: r["name"] for r in roles if int(r["permissions"]) & 8}; nm = lambda m: m["user"]["username"]
    print("\nРоль Создатель сейчас у:", ", ".join(nm(m) for m in mem if CREATOR in m["roles"]) or "никого")
    ext = [(m, [adm[r] for r in m["roles"] if r in adm] or ["владелец сервера"]) for m in mem if (set(m["roles"]) & set(adm) or m["user"]["id"] == g["owner_id"]) and m["user"]["id"] != ME and CREATOR not in m["roles"]]
    print("Кроме вас каналы всё равно увидят (право Administrator обходит любые запреты):")
    for m, why in ext: print(f"  {nm(m)}{' · бот' if m['user'].get('bot') else ''}: {', '.join(why)}")
    if not ext: print("  никто")
    if ids.get("консоль"): print("\nID канала консоли для DiscordSRV:", ids["консоль"])
    print("Это просмотр, ничего не изменено" if show else "ГОТОВО")
main()
