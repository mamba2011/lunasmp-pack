# Поиск сообщений игрока и нарушений в каналах Discord (только чтение).
# Аргументы: ch=ID[,ID]  who=имя[,имя]  [all]  [limit=N]
#   ch   — каналы для полного просмотра (например, канал модерации)
#   who  — Discord-логин, ник на сервере, ник в Minecraft (ищется и как автор, и в тексте логов)
#   all  — дополнительно пройти все текстовые каналы (последние limit сообщений в каждом)
# Итог: файл-отчёт в logs-bota + сводка в консоль.
import json, os, re, sys, time, urllib.parse, urllib.request, uuid
BASE = os.path.expanduser("~/apps/lunasmp-bot"); GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"
OUT = "1577076307009863782"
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
TOK = token(); UA = "VertexBot (userscan, 1.0)"
def req(path):
    for _ in range(8):
        r = urllib.request.Request(API + path, headers={"Authorization": "Bot " + TOK, "User-Agent": UA})
        try:
            with urllib.request.urlopen(r) as resp: return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            if e.code in (403, 404): return None
            raise
    return None

args = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a); flags = {a for a in sys.argv[1:] if "=" not in a}
chans = [c for c in args.get("ch", "").split(",") if c]
who = [w.strip().lower() for w in args.get("who", "").split(",") if w.strip()]
limit = int(args.get("limit", "3000"))
if not who: sys.exit("укажи who=ник[,ник]")

# Discord-пользователи по имени
ids = set()
for w in who:
    for m in req(f"/guilds/{GUILD}/members/search?query={urllib.parse.quote(w)}&limit=10") or []:
        u = m["user"]; names = {u["username"].lower(), (u.get("global_name") or "").lower(), (m.get("nick") or "").lower()}
        if w in names or any(w in n for n in names if n):
            ids.add(u["id"]); print("Discord:", u["username"], "/", u.get("global_name"), "/", m.get("nick"), "→", u["id"])

E = lambda s: s.lower().replace("ё", "е")
B = r"(?<![а-яa-z])"
MAT = re.compile(B + r"(ху[йеияю]|пизд|еб[алнуи]|[ву]еб|бля|сук[аи]|мудак|мудил|залуп|г[ао]ндон|шлюх|пид[оа]?р|долбо[её]б|наху|похуй|оху[её])")
INS = re.compile(B + r"(дебил|идиот|даун|аутист|дурак|тупо[йг]|тупая|тупиц|чмо|урод|лох|лошар|мраз|твар|скотин|ничтожеств|клоун|овощ|нищеб|бомж|шавк|крыс|дегенерат|олигофрен|имбецил|кретин|отброс|шестерк|обезьян|свинь)")
FAM = re.compile(B + r"(мать|мамк|мамаш|мамы|маме|матер|бат[яеи]|отц|отец|сестр|родител|родн)")
YOU = re.compile(B + r"(ты|тебя|тебе|тобой|твой|твоя|твою|твои|вы|вас|вам|ваш|иди)(?![а-я])|<@!?\d+>")

def text_of(m):
    t = m.get("content") or ""
    for e in m.get("embeds") or []:
        t += "\n" + " ".join(filter(None, [e.get("title"), e.get("description")] + [f.get("name", "") + ": " + f.get("value", "") for f in e.get("fields") or []]))
    return t.strip()

def classify(t):
    s = E(t); c = []
    mat, ins, fam, you = MAT.search(s), INS.search(s), FAM.search(s), YOU.search(s)
    if fam and (mat or ins): c.append("2.7 оскорбление родных")
    if (mat or ins) and you: c.append("2.3/2.7 направленное оскорбление")
    elif ins: c.append("оскорбительное слово")
    if mat and not c: c.append("мат")
    return c

def scan(cid, cname, maxn, full):
    hits, before, n = [], None, 0
    while n < maxn:
        q = f"/channels/{cid}/messages?limit=100" + (f"&before={before}" if before else "")
        batch = req(q)
        if not batch: break
        for m in batch:
            n += 1; a = m["author"]; t = text_of(m)
            by = a["id"] in ids or E(a.get("username", "")) in who or E(a.get("global_name") or "") in who
            inlog = any(w in E(t) for w in who)
            if not (by or inlog): continue
            hits.append({"ts": m["timestamp"], "ch": cname, "cid": cid, "id": m["id"],
                         "author": a.get("global_name") or a["username"], "text": t, "cat": classify(t),
                         "kind": "сам написал" if by else "упомянут в логе"})
        before = batch[-1]["id"]
        if len(batch) < 100: break
    print(f"  #{cname}: просмотрено {n}, найдено {len(hits)}")
    return hits

allch = {c["id"]: c for c in req(f"/guilds/{GUILD}/channels") or []}
hits = []
for cid in chans:
    hits += scan(cid, allch.get(cid, {}).get("name", cid), 100000, True)
if "all" in flags:
    for cid, c in allch.items():
        if c["type"] in (0, 5) and cid not in chans:
            hits += scan(cid, c["name"], limit, False)
# активные ветки (форумы, тикеты-треды)
hits.sort(key=lambda h: h["ts"])
viol = [h for h in hits if h["cat"]]
def fmt(h):
    t = time.strftime("%d.%m.%Y %H:%M", time.gmtime(time.mktime(time.strptime(h["ts"][:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone + 3 * 3600))
    link = f"https://discord.com/channels/{GUILD}/{h['cid']}/{h['id']}"
    return f"[{t} МСК] #{h['ch']} · {h['author']} ({h['kind']})\n{('НАРУШЕНИЕ: ' + ', '.join(h['cat'])) if h['cat'] else ''}\n{h['text']}\n{link}\n"
rep = [f"Отчёт по: {', '.join(who)}  (Discord ID: {', '.join(ids) or 'не найден'})",
       f"Всего сообщений: {len(hits)}, из них с возможными нарушениями: {len(viol)}", "",
       "=== ВОЗМОЖНЫЕ НАРУШЕНИЯ (проверить глазами) ===", ""] + [fmt(h) for h in viol] + \
      ["", "=== ВСЕ НАЙДЕННЫЕ СООБЩЕНИЯ ===", ""] + [fmt(h) for h in hits]
txt = "\n".join(rep)
from collections import Counter
cnt = Counter(c for h in viol for c in h["cat"])
summary = (f"**Проверка: {', '.join(who)}**\nВсего сообщений: {len(hits)} · с возможными нарушениями: {len(viol)}\n"
           + "\n".join(f"- {k}: {v}" for k, v in cnt.most_common()) + "\n-# Автопоиск по словам: каждое сообщение проверить глазами перед наказанием.")
print(summary); print()
for h in viol[:40]: print(fmt(h))
b = uuid.uuid4().hex; fn = "proverka_" + re.sub(r"\W", "_", who[0]) + ".txt"
body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n"
        + json.dumps({"content": summary, "allowed_mentions": {"parse": []}}) +
        f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"{fn}\"\r\nContent-Type: text/plain\r\n\r\n").encode() \
       + txt.encode() + f"\r\n--{b}--\r\n".encode()
r = urllib.request.Request(API + f"/channels/{OUT}/messages", method="POST", data=body,
                           headers={"Authorization": "Bot " + TOK, "User-Agent": UA, "Content-Type": "multipart/form-data; boundary=" + b})
urllib.request.urlopen(r).read(); print("Отчёт отправлен в logs-bota:", fn)
