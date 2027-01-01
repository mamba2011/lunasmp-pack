# Приглашение на обзвон в Discord Support: сообщение в тикет каждому из списка.
# callup - показать; callup send - отправить (второй раз тому же человеку не отправит)
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); T = 1798822200      # 01.01.2027 18:50 Рига = 19:50 МСК
WHO = {1382: ("ItzW1ntezzz", "1442064691219140608"), 1364: ("QuitTester", "1047017731293192222"), 1383: ("_Targaryen__", "1213222628660084768"), 1394: ("BurmaIda", "1484186682029772811"),
       1366: ("6rooty_", "1475128215377809459"), 1371: ("ensuhn_333", "1537849235490218147"), 1380: ("Linq00", "1433428645833216072"), 1363: ("Vol3t", "839513815921328188")}
MARK = "## Приглашение на обзвон"
TEXT = MARK + f"""
Добрый вечер, <@%s>! Спасибо за анкету и за терпение. Мы всё прочитали и хотим познакомиться с вами лично.

**Когда:** сегодня, начиная с <t:{T}:t> (время показано по вашему часовому поясу)
**Где:** голосовой канал на нашем сервере, позовём вас здесь
**Сколько:** около десяти минут

Расскажете немного о себе, и вместе разберём пару ситуаций из обращений. Готовиться специально не нужно, нам интереснее живой разговор.

**Напишите сюда, во сколько вам удобно.** Если сегодня не получается, подберём другой день.

До встречи!"""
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
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (callup, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
def main():
    send = "send" in sys.argv
    if not send: print(TEXT % "игрок", "\n")
    if send and time.time() > T + 1800: sys.exit("Уже больше 30 минут после начала обзвона, ничего не отправил")
    left = dict(WHO)
    for c in req("GET", f"/guilds/{GUILD}/channels"):
        m = re.search(r"Обращение #(\d+)", c.get("topic") or ""); n = int(m[1]) if m else 0
        if n not in left: continue
        name, uid = left[n]
        if uid not in c["topic"]: print(f"  #{n} {name}: в тикете другой человек, пропуск"); continue
        del left[n]
        if c["name"].startswith("closed-"): print(f"  #{n} {name}: тикет закрыт, напиши в личку"); continue
        if any(MARK in (x.get("content") or "") for x in req("GET", f"/channels/{c['id']}/messages?limit=50") or []): print(f"  #{n} {name}: уже отправлено"); continue
        if send: req("POST", f"/channels/{c['id']}/messages", {"content": TEXT % uid, "allowed_mentions": {"users": [uid]}})
        print(f"  #{n} {name}: " + ("отправлено" if send else "получит приглашение"))
    for n, (name, _) in left.items(): print(f"  #{n} {name}: тикет не найден, напиши в личку")
    print("ГОТОВО" if send else "Это просмотр. Отправить: callup send")
main()
