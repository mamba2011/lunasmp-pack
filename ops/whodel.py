# Кто удалил: ID канала, сообщения или человека -> записи журнала аудита Discord. Только чтение.
import json, os, re, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); ME = "1198252682385838220"
KIND = {72: "удалил сообщение", 73: "удалил пачку сообщений", 12: "удалил канал", 112: "удалил ветку/пост"}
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
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (whodel, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
def when(i): return datetime.fromtimestamp(((int(i) >> 22) + 1420070400000) / 1000, timezone(timedelta(hours=2))).strftime("%d.%m.%Y %H:%M")
def get(p):
    try: return req("GET", p)
    except urllib.error.HTTPError as e: return {"_err": e.code}
def main():
    a = [x for x in sys.argv[1:] if x.isdigit()]; tid = a[0] if a else ""; chans = {}; names = {}; where = who = None
    if not tid: print("Нужен ID"); return
    print(f"ID {tid}, создан {when(tid)} (Рига)")
    cl = get(f"/guilds/{GUILD}/channels"); th = get(f"/guilds/{GUILD}/threads/active")
    for c in (cl if isinstance(cl, list) else []) + (th.get("threads") or []): chans[c["id"]] = c["name"]
    c = get(f"/channels/{tid}")
    if "_err" not in c: where = tid; chans[tid] = c.get("name", tid); print("Это канал или ветка:", chans[tid], "- на месте")
    else:
        u = get(f"/users/{tid}")
        if "_err" not in u: who = tid; print("Это человек:", u.get("global_name") or u["username"])
        else:
            hit = None
            for i in [i for i in chans]:
                m = get(f"/channels/{i}/messages/{tid}")
                if "_err" not in m: hit = i; break
            print(f"Это сообщение, оно НЕ удалено, лежит в канале {chans[hit]}: https://discord.com/channels/{GUILD}/{hit}/{tid}" if hit else "Такого канала, человека или сообщения сейчас нет: похоже, это и есть удалённое.")
    rows = []
    for k in KIND:
        before = None
        for _ in range(10):
            d = get(f"/guilds/{GUILD}/audit-logs?action_type={k}&limit=100" + (f"&before={before}" if before else ""))
            if "_err" in d: print("Журнал аудита не открылся, код", d["_err"], "(403 = у бота нет права View Audit Log)"); return
            for u in d.get("users", []): names[u["id"]] = (u.get("global_name") or u["username"]) + (" [бот]" if u.get("bot") else "")
            e = d.get("audit_log_entries", []); rows += [(k, x) for x in e]
            if len(e) < 100: break
            before = e[-1]["id"]
    def line(k, x):
        o = x.get("options") or {}; ch = o.get("channel_id") or (x.get("target_id") if k == 73 else None); t = ""
        if k == 72: t = "автор: " + names.get(x.get("target_id"), str(x.get("target_id")))
        if k in (12, 112): t = "название: " + next((str(z.get("old_value")) for z in x.get("changes", []) if z["key"] == "name"), "?")
        return f"  {when(x['id'])} | {names.get(x.get('user_id'), x.get('user_id'))} {KIND[k]}" + (f" x{o['count']}" if o.get("count") else "") + (f" | канал: {chans.get(ch, ch)}" if ch else "") + (f" | {t}" if t else "")
    def show(title, f, n=25):
        r = sorted([z for z in rows if f(*z)], key=lambda z: -int(z[1]["id"])); print(f"\n{title}: {len(r)}")
        for z in r[:n]: print(line(*z))
    exact = lambda k, x: x.get("target_id") == tid and k != 72
    chan = lambda x: (x.get("options") or {}).get("channel_id")
    show("Точное совпадение по этому ID (канал, ветка)", exact)
    if where: show("Удаления в этом канале", lambda k, x: chan(x) == where or k == 73 and x.get("target_id") == where)
    if who and who != ME: show("Что удалял этот человек", lambda k, x: x.get("user_id") == who); show("Чьи-то удаления его сообщений", lambda k, x: k == 72 and x.get("target_id") == who)
    show("Кто удалял сообщения Mambyx", lambda k, x: k == 72 and x.get("target_id") == ME)
    show("Удалённые каналы, ветки и пачки сообщений", lambda k, x: k != 72, 15)
    print("\nВ журнале нет удалений, которые автор сделал сам. Время у повторных удалений (x2 и больше) - это время первого.")
main()
