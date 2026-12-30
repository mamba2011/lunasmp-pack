# Закрытый канал для отчётов Warden о проверках на читы: видят Главный админ, роли выше и Mambyx. Создаёт вебхук.
# checkchan — создать или обновить доступ и показать адрес вебхука (секрет, только в консоли); checkchan new — заменить вебхук, если адрес утёк
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot")
ME, HEAD = "1198252682385838220", "1485727212920635512"; VIEW, HIST, SEND = 1 << 10, 1 << 16, 1 << 11; HOOK = "Warden"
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
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (checkchan, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
def main():
    roles = req("GET", f"/guilds/{GUILD}/roles"); chans = req("GET", f"/guilds/{GUILD}/channels")
    pos = next(r["position"] for r in roles if r["id"] == HEAD); top = [r for r in roles if r["position"] >= pos and not r.get("managed")]
    see = {"allow": str(VIEW | HIST | SEND), "deny": "0"}
    ow = [{"id": GUILD, "type": 0, "allow": "0", "deny": str(VIEW)}, {"id": ME, "type": 1, **see}] + [{"id": r["id"], "type": 0, **see} for r in top]
    ch = next((c for c in chans if c["type"] == 0 and "отчёты-проверок" in c["name"]), None)
    if ch: req("PATCH", f"/channels/{ch['id']}", {"permission_overwrites": ow}); print("Канал уже есть, доступ обновлён:", ch["name"])
    else:
        q = next((c for c in chans if c["type"] == 0 and "на-проверку" in c["name"]), None) or next((c for c in chans if c["type"] == 0 and "инструктаж" in c["name"]), {})
        ch = req("POST", f"/guilds/{GUILD}/channels", {"name": "⟨📋⟩-отчёты-проверок", "type": 0, "parent_id": q.get("parent_id"), "permission_overwrites": ow, "topic": "Отчёты о проверках на читы. Видят Главный админ и выше"}); print("Создан канал:", ch["name"])
    print("Видят: Mambyx,", ", ".join(r["name"] for r in sorted(top, key=lambda r: -r["position"])))
    wh = next((w for w in req("GET", f"/channels/{ch['id']}/webhooks") or [] if w.get("name") == HOOK and w.get("token")), None)
    if wh and "new" in sys.argv: req("DELETE", f"/webhooks/{wh['id']}"); wh = None; print("Старый вебхук удалён, его адрес больше не работает")
    if not wh: wh = req("POST", f"/channels/{ch['id']}/webhooks", {"name": HOOK})
    print(f"\nАдрес вебхука для DISCORD_WEBHOOK (никому не показывай):\nhttps://discord.com/api/webhooks/{wh['id']}/{wh['token']}\n\nГОТОВО")
main()
