# Кто из администрации какие стафф-каналы видит и на какие каналы ведут ссылки в стафф-объявлениях.
# staffview — проверить, ничего не менять; staffview fix — открыть рабочие каналы всем должностям (секретные не трогает)
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot")
ALL, HELPER = "1562118355626754089", "1504526467747545178"
STAFF = [("Админ", "1485728166554239149"), ("Ст. модератор", "1561321125948952686"), ("Модератор", "1504525453208060015"), ("Хелпер", HELPER)]
WORK = ["правила-для-администрации", "объявления", "логи-наказаний", "варны", "инструктаж", "обсуждения", "на-проверку", "ии-помощник", "ожидание-обзвона"]
NOHELP = ["на-проверку"]                                        # решили раньше: хелперы эту очередь не видят
SECRET = r"support-|отчёт|консоль|родительский"
VIEW, HIST = 1 << 10, 1 << 16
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
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (staffview, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
bare = lambda n: re.sub(r"^\W+", "", n)
def main():
    fix = "fix" in sys.argv; roles = {r["id"]: r for r in req("GET", f"/guilds/{GUILD}/roles")}; chans = req("GET", f"/guilds/{GUILD}/channels")
    ac = next((r["id"] for r in roles.values() if r["name"].lower() in ("академик", "академия")), None); staff = STAFF + ([("Академик", ac)] if ac else [])
    cat = next((c for c in chans if c["type"] == 4 and re.search(r"ста[фв]+", c["name"], re.I)), None)
    if not cat: sys.exit("Не нашёл раздел стафф-каналов")
    rooms = sorted((c for c in chans if c.get("parent_id") == cat["id"]), key=lambda c: (c["type"] == 2, c["position"])); by = {c["id"]: c for c in chans}
    def sees(c, rl, uid=None):
        rl = [r for r in rl if r in roles]; p = int(roles[GUILD]["permissions"])
        for r in rl: p |= int(roles[r]["permissions"])
        if p & 8: return True
        ow = {o["id"]: o for o in c.get("permission_overwrites", [])}
        if GUILD in ow: p = p & ~int(ow[GUILD]["deny"]) | int(ow[GUILD]["allow"])
        d = a = 0
        for r in rl:
            if r in ow: d |= int(ow[r]["deny"]); a |= int(ow[r]["allow"])
        p = p & ~d | a
        if uid in ow: p = p & ~int(ow[uid]["deny"]) | int(ow[uid]["allow"])
        return bool(p & VIEW)
    def table():
        print("\nКто видит канал (по одной только своей роли, без роли «Администрация»):")
        for c in rooms:
            no = [n for n, r in staff if not sees(c, [r])]
            print(f"  {bare(c['name'])}: " + ("закрыт специально" if re.search(SECRET, c["name"], re.I) else "видят все" if not no else "НЕ видят: " + ", ".join(no)))
    table()
    ann = next((c for c in rooms if bare(c["name"]) == "объявления"), None); seen = set()
    print("\nКаналы, на которые ссылаются последние стафф-объявления:")
    for m in (req("GET", f"/channels/{ann['id']}/messages?limit=15") if ann else None) or []:
        for i in re.findall(r"<#(\d+)>|discord(?:app)?\.com/channels/\d+/(\d+)", m.get("content") or ""):
            i = i[0] or i[1]
            if i in seen: continue
            seen.add(i); c = by.get(i)
            if not c:
                try: t = req("GET", f"/channels/{i}")
                except urllib.error.HTTPError: print(f"  {i}: канал удалён или на другом сервере"); continue
                c = by.get(t.get("parent_id"))
                if not c: print(f"  {t.get('name')}: не с этого сервера"); continue
                c = dict(c, name=f"{c['name']} → ветка «{t['name']}»")
            no = [n for n, r in staff if not sees(c, [r, ALL])]
            print(f"  {c['name']} ({m['timestamp'][:10]}): " + ("видят все" if not no else "НЕ видят: " + ", ".join(no) + (" · закрыт специально, эту ссылку в объявлении надо заменить" if re.search(SECRET, c["name"], re.I) else "")))
    if not seen: print("  ссылок нет")
    mem, after = [], "0"
    while x := req("GET", f"/guilds/{GUILD}/members?limit=1000&after={after}"):
        mem += x; after = x[-1]["user"]["id"]
        if len(x) < 1000: break
    ids = {r for _, r in staff}; need = [c for c in rooms if bare(c["name"]) in WORK]
    def people():
        bad = 0; print("\nЛюди, которым не видно рабочих каналов:")
        for m in mem:
            if m["user"].get("bot") or not ids & set(m["roles"]): continue
            only = not (ids - {HELPER}) & set(m["roles"])
            no = [bare(c["name"]) for c in need if not sees(c, m["roles"], m["user"]["id"]) and not (only and bare(c["name"]) in NOHELP)]
            if no: bad += 1; print(f"  {m['user']['username']} ({', '.join(n for n, r in staff if r in m['roles'])}{'' if ALL in m['roles'] else ', нет роли «Администрация»'}): " + ", ".join(no))
        if not bad: print("  таких нет")
    people()
    if not fix: print("\nЭто проверка, ничего не изменено. Открыть рабочие каналы: staffview fix"); return
    print("\n== Открываю =="); n = 0
    for c in need:
        ow = {o["id"]: o for o in c.get("permission_overwrites", [])}
        like = int(ow.get(ALL, {}).get("allow", 0)) & ~(1 << 1 | 1 << 2 | 1 << 3 | 1 << 4 | 1 << 5 | 1 << 13 | 1 << 17 | 1 << 28 | 1 << 29)
        for name, r in staff:
            if r == HELPER and bare(c["name"]) in NOHELP or sees(c, [r]) : continue
            o = ow.get(r, {"allow": "0", "deny": "0"}); extra = 1 << 20 | 1 << 21 if c["type"] == 2 else HIST
            body = {"type": 0, "allow": str(int(o["allow"]) | VIEW | extra | like & ~int(o["deny"])), "deny": str(int(o["deny"]) & ~(VIEW | extra))}
            try: req("PUT", f"/channels/{c['id']}/permissions/{r}", body); n += 1; print(f"  {bare(c['name'])}: открыт для {name}")
            except urllib.error.HTTPError as e: print(f"  {bare(c['name'])}: {name} не вышло ({e.code})"); continue
            c["permission_overwrites"] = [x for x in c.get("permission_overwrites", []) if x["id"] != r] + [dict(body, id=r)]
    if not n: print("  открывать нечего")
    table(); people(); print("\nГОТОВО")
main()
