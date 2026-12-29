# Итоги набора в команду, пост с тегами в объявления.
# nabor                                  — найти людей и показать пост, ничего не публикует
# nabor post [mod=юз ...] [helper=юз ...] — опубликовать; mod/helper добавляют тех, кого не нашли (юз или ID)
import difflib, json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; CH = "1504506223243038883"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot")
MODS = ["blizzard_ttoi", "pharasis", "hach_true_kach"]; HELPERS = ["gnomik60", "leonardo1232_add", "matvey.tusov_75679"]
SEARCH = {"versox": r"vers[oa]x|версокс", "рути": r"r[ou]{1,2}t[iy]|рути"}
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
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (nabor, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            if e.code in (403, 404) and method == "GET": return None
            raise
def main():
    mem, after = [], "0"
    while x := req("GET", f"/guilds/{GUILD}/members?limit=1000&after={after}"):
        mem += x; after = x[-1]["user"]["id"]
        if len(x) < 1000: break
    if not mem: sys.exit("Не получил список участников")
    by = {m["user"]["username"].lower(): m for m in mem}; ids = {m["user"]["id"]: m for m in mem}
    name = lambda m: f"@{m['user']['username']} ({m.get('nick') or m['user'].get('global_name') or '—'})"
    def get(q):
        q = q.strip("<@!> ").lower(); m = by.get(q) or ids.get(q)
        if not m: print(f"  НЕ НАШЁЛ {q}" + (": похожие " + ", ".join(name(by[c]) for c in near) if (near := difflib.get_close_matches(q, by, 3, .75)) else ""))
        return m
    a = sys.argv[1:]; post = a[:1] == ["post"]
    extra = lambda k: [x.split("=", 1)[1] for x in a if x.startswith(k + "=")]
    print("Люди:"); groups = []
    for title, us in (("Модераторы", MODS + extra("mod")), ("Хелперы", HELPERS + extra("helper"))):
        found = [get(u) for u in us]; groups.append((title, found))
        for m in found:
            if m: print(f"  {title}: {name(m)}")
    text = "**Набор в команду Vertex SMP закрыт**\n\nСпасибо всем, кто подал анкету и захотел помогать проекту. Мы внимательно изучили каждую и готовы подвести итоги.\n\n"
    for t, ms in groups: text += f"**{t}:**\n" + "\n".join(f"- <@{i}>" for i in dict.fromkeys(m["user"]["id"] for m in ms if m)) + "\n\n"
    text += "Поздравляем и добро пожаловать в команду!\n\nНе нашли себя в списке? Не расстраивайтесь: о следующем наборе объявим здесь же, и вы сможете подать анкету снова.\n\n@everyone"
    if post:
        if any(m is None for _, ms in groups for m in ms): sys.exit("Не всех нашёл, пост НЕ опубликован")
        if any("Набор в команду Vertex SMP закрыт" in (m.get("content") or "") for m in req("GET", f"/channels/{CH}/messages?limit=20") or []): sys.exit("Этот пост уже опубликован")
        req("POST", f"/channels/{CH}/messages", {"content": text, "allowed_mentions": {"parse": ["everyone", "users"]}}); print("ГОТОВО: опубликовано в объявлениях"); return
    print("\nИщу тех, кого не нашёл Алексей:")
    cards = []
    for c in req("GET", f"/guilds/{GUILD}/channels") or []:
        if "Анкета" not in (c.get("topic") or ""): continue
        u = re.search(r"\((\d{15,21})\)", c["topic"])
        f = " ".join(f"{x['name']}: {x['value']}" for m in req("GET", f"/channels/{c['id']}/messages?limit=5&after=0") or [] for e in m.get("embeds") or [] for x in e.get("fields") or [])
        nick = re.search(r"Ник в Minecraft: (\S+)", f)
        if u: cards.append((c["name"], u.group(1), nick.group(1) if nick else ""))
    for who, pat in SEARCH.items():
        hits = {m["user"]["id"]: "ник в Discord" for m in mem if re.search(pat, " ".join(filter(None, [m["user"]["username"], m["user"].get("global_name"), m.get("nick")])), re.I)}
        for ch, u, n in cards:
            if re.search(pat, n, re.I): hits[u] = f"анкета #{ch}, ник в игре {n}"
        print(f"  {who}:", *([f"\n    {name(ids[i]) if i in ids else 'вышел с сервера'} — {w}" for i, w in list(hits.items())[:8]] or ["не нашёл"]))
    print("\n--- ПОСТ ---\n" + text + "\n---\nЭто просмотр, ничего не опубликовано")
main()
