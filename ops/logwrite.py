# Логи наказаний: разрешить всей администрации создавать посты, писать внутри них и прикладывать скриншоты.
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); FORUM = "1505325216384155749"
STAFF = {"1485728166554239149": "Админ", "1561321125948952686": "Ст. модератор", "1504525453208060015": "Модератор", "1504526467747545178": "Хелпер", "1562118355626754089": "Администрация"}
P = {10: "видеть", 11: "создавать посты", 38: "писать внутри постов", 15: "прикладывать файлы", 14: "ссылки", 16: "читать историю", 6: "реакции"}; NEED = sum(1 << b for b in P)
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
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (logwrite, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
def main():
    roles = {r["id"]: r for r in req("GET", f"/guilds/{GUILD}/roles")}; staff = {i: n for i, n in STAFF.items() if i in roles}
    staff.update({i: r["name"] for i, r in roles.items() if r["name"].lower() in ("академик", "академия")})
    c = req("GET", f"/channels/{FORUM}"); ow = {o["id"]: o for o in c.get("permission_overwrites", [])}; print("Канал:", c["name"])
    for i, n in staff.items():
        o = ow.get(i, {"allow": "0", "deny": "0"}); a, d = int(o["allow"]), int(o["deny"]); miss = NEED & ~a | NEED & d
        if not miss: print(f"  {n}: всё уже было"); continue
        try: req("PUT", f"/channels/{FORUM}/permissions/{i}", {"type": 0, "allow": str(a | NEED), "deny": str(d & ~NEED)}); print(f"  {n}: открыл " + ", ".join(t for b, t in P.items() if miss >> b & 1))
        except urllib.error.HTTPError as e: print(f"  {n}: не вышло ({e.code})")
    lock = [t["name"] for t in (req("GET", f"/guilds/{GUILD}/threads/active") or {}).get("threads", []) if t.get("parent_id") == FORUM and t["thread_metadata"].get("locked")]
    if lock: print("Закрытые на замок посты (в них писать всё равно нельзя):", ", ".join(lock[:20]))
    print("ГОТОВО")
main()
