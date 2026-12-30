# Новые пункты в канале «правила-для-администрации» (31.12.2026): слежка, субординация, Warden.
# staffrules — показать нынешние правила и новый блок; staffrules apply — добавить блок в конец канала (повторно — обновить его)
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot")
HEAD = "**Дополнение к правилам для администрации**"
TEXT = HEAD + """
Действует с 31 декабря 2026

**1. Слежка за игроками**
- Следить за игроком в спектаторе можно только по причине: жалоба, подозрение на читы, разбор нарушения.
- Наблюдать за обычными игроками просто так запрещено.

**2. Субординация**
- Младший по должности не наказывает старшего и не следит за ним. Например, модератор не может замутить админа или спекать за ним.
- Если нарушает старший, сообщите Куратору или Главному админу.

**3. Проверки на читы: только Warden**
- Все проверки игроков проводятся через Warden. Программа и инструкция лежат в {GUIDE}.
- Другие программы и способы проверки запрещены. За нарушение сразу выдаётся варн.
- Отчёт Warden приходит старшей администрации автоматически, каждое наказание за читы сверяется с ним."""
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
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (staffrules, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
def main():
    chans = req("GET", f"/guilds/{GUILD}/channels"); f = lambda n: next((c for c in chans if n in c["name"]), None)
    ch, g = f("правила-для-администрации"), f("инструктаж")
    if not ch: sys.exit("Не нашёл канал «правила-для-администрации»")
    text = TEXT.replace("{GUIDE}", f"<#{g['id']}>" if g else "канале «инструктаж»"); me = req("GET", "/users/@me")["id"]
    ms = req("GET", f"/channels/{ch['id']}/messages?limit=100") or []; mine = next((m for m in ms if m["author"]["id"] == me and (m.get("content") or "").startswith(HEAD)), None)
    if "apply" not in sys.argv:
        print("=== СЕЙЧАС В КАНАЛЕ ===")
        for m in reversed(ms):
            t = "\n".join([m.get("content") or ""] + [x for e in m.get("embeds") or [] for x in [e.get("title") or "", e.get("description") or ""] + [f"{y['name']}: {y['value']}" for y in e.get("fields") or []]]).strip()
            print(f"--- {m['author']['username']}, {m['timestamp'][:10]}\n{t or '(только картинка)'}")
        print("\n=== НОВЫЙ БЛОК ===\n" + text + "\n\nЭто просмотр. Добавить: staffrules apply"); return
    body = {"content": text, "allowed_mentions": {"parse": []}}
    if mine: req("PATCH", f"/channels/{ch['id']}/messages/{mine['id']}", body); print("ГОТОВО: блок обновлён в", ch["name"])
    else: req("POST", f"/channels/{ch['id']}/messages", body); print("ГОТОВО: пункты добавлены в", ch["name"])
main()
