# Пункт 1.10: платный разбан не действует на грубые нарушения.
# paidunban - показать; paidunban apply - добавить в канал правил и в базу бота; paidunban post - пост в changelog с @everyone
import json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.error
RULES = "1493002900954419276"; GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); KB = os.path.join(BASE, "assets", "luna-knowledge.md")
TITLE = "1.10 · Платный разбан"
RULE = """Платный разбан не действует на грубые нарушения. К ним относятся:
• любые нарушения, совершённые сотрудником администрации: злоупотребление правами, выдача предметов, помощь нарушителям, слив служебной информации;
• лаг-машины, использование ошибок сервера и дюп (3.1–3.3);
• взлом и кража аккаунтов (4.2);
• разглашение личных данных, шантаж и угрозы расправой (4.4).
Разбан за читы (раздел 5) купить можно, но на сотрудников администрации это не распространяется.
Если разбан за такое нарушение всё же куплен, он отменяется, и блокировка возвращается на оставшийся срок. Правило действует для разбанов, купленных после его публикации."""
POST = """✏️ **Изменения в правилах:**
- Добавлен пункт **1.10 «Платный разбан»**
  - Грубые нарушения больше нельзя закрыть покупкой разбана на сайте
  - К ним относятся:
    - любые нарушения со стороны администрации: злоупотребление правами, выдача предметов, помощь нарушителям, слив служебной информации
    - лаг-машины, использование ошибок сервера и дюп
    - взлом и кража аккаунтов
    - разглашение личных данных, шантаж и угрозы
  - Разбан за читы купить по-прежнему можно, но не сотрудникам администрации
  - Если такой разбан куплен, он отменяется, и бан возвращается на оставшийся срок
- Перед покупкой проверьте, за какой пункт вас забанили. Если не уверены, сначала спросите в обращении
- Если считаете бан ошибкой, платить не нужно: подайте апелляцию в течение 72 часов

@everyone"""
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
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (paidunban, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "show"; me = req("GET", "/users/@me")["id"]
    if mode == "post":
        ch = next((c for c in req("GET", f"/guilds/{GUILD}/channels") if c["type"] in (0, 5) and "changelog" in c["name"].lower()), None) or sys.exit("Не нашёл канал changelog")
        if any(m["author"]["id"] == me and "1.10 «Платный разбан»" in (m.get("content") or "") for m in req("GET", f"/channels/{ch['id']}/messages?limit=30")): sys.exit("Этот пост уже есть в changelog")
        req("POST", f"/channels/{ch['id']}/messages", {"content": POST, "allowed_mentions": {"parse": ["everyone"]}}); print("ГОТОВО: пост в", ch["name"]); return
    m = next((m for m in req("GET", f"/channels/{RULES}/messages?limit=50") if m["author"]["id"] == me and any((e.get("title") or "").startswith("1. ") for e in m.get("embeds") or [])), None) or sys.exit("Не нашёл раздел «1. Общие положения», ничего не изменил")
    i = next(i for i, e in enumerate(m["embeds"]) if (e.get("title") or "").startswith("1. ")); d = m["embeds"][i]["description"]
    nd = re.sub(r"\n*\*\*1\.10\b.*", "", d, flags=re.S).rstrip() + f"\n\n**{TITLE}**\n{RULE}"
    if len(nd) > 4096: sys.exit("Раздел стал слишком длинным, ничего не изменил")
    print(f"ПУНКТ ПРАВИЛ\n\n{TITLE}\n{RULE}\n\nПОСТ В CHANGELOG\n\n{POST}\n")
    if mode != "apply": print("Это просмотр, ничего не изменено"); return
    es = [{k: e[k] for k in ("title", "description", "color", "footer", "fields") if k in e} for e in m["embeds"]]; es[i]["description"] = nd
    if nd != d: req("PATCH", f"/channels/{RULES}/messages/{m['id']}", {"embeds": es})
    k = open(KB, encoding="utf-8").read(); A, B = "<!-- paid-unban -->", "<!-- /paid-unban -->"
    k2 = f"{A}\n# ПРАВИЛО {TITLE}\n{RULE}\nЕсли игрок спрашивает, можно ли купить разбан, сначала уточни, за какой пункт бан.\n{B}\n\n" + re.sub(re.escape(A) + ".*?" + re.escape(B) + r"\s*", "", k, flags=re.S)
    if k2 != k:
        shutil.copy2(KB, KB + ".before-paidunban")
        with open(KB, "w", encoding="utf-8") as f: f.write(k2)
        subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}"), check=True)
    print("ГОТОВО: пункт 1.10 в правилах, бот его знает. Пост в changelog: paidunban post")
main()
