# Свой ник на сервере менять нельзя никому: снимаем право Change Nickname со всех ролей.
# nicklock - запретить; nicklock show - только посмотреть; nicklock off - вернуть как было
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); SAVE = os.path.join(BASE, "data", "nicklock-before.json")
OWN, OTHERS, ADMIN = 1 << 26, 1 << 27, 1 << 3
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
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (nicklock, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "apply"; roles = sorted(req("GET", f"/guilds/{GUILD}/roles"), key=lambda r: -r["position"])
    if mode == "off":
        old = json.load(open(SAVE)); back = 0
        for r in roles:
            if r["id"] in old and not int(r["permissions"]) & OWN: req("PATCH", f"/guilds/{GUILD}/roles/{r['id']}", {"permissions": str(int(r["permissions"]) | OWN)}); back += 1
        os.remove(SAVE); print("ГОТОВО: вернул право менять свой ник, ролей:", back); return
    have = [r for r in roles if int(r["permissions"]) & OWN and not r.get("managed")]
    print("Сейчас свой ник могут менять роли:", ", ".join(r["name"] for r in have) or "никакие")
    if mode != "show" and have:
        old = json.load(open(SAVE)) if os.path.exists(SAVE) else []
        os.makedirs(os.path.dirname(SAVE), exist_ok=True); json.dump(sorted(set(old) | {r["id"] for r in have}), open(SAVE, "w"))
        for r in have:
            try: req("PATCH", f"/guilds/{GUILD}/roles/{r['id']}", {"permissions": str(int(r["permissions"]) & ~OWN)})
            except urllib.error.HTTPError as e: print(f"  {r['name']}: не вышло ({e.code})")
        roles = sorted(req("GET", f"/guilds/{GUILD}/roles"), key=lambda r: -r["position"]); left = [r["name"] for r in roles if int(r["permissions"]) & OWN and not r.get("managed")]
        if left: print("ОСТАЛОСЬ у ролей выше бота, снять вручную (Server Settings > Roles > роль > Permissions > Change Nickname):", ", ".join(left))
    human = [r for r in roles if not r.get("managed")]
    print("Всё равно смогут менять свой ник (право Administrator):", ", ".join(r["name"] for r in human if int(r["permissions"]) & ADMIN) or "никто, кроме владельца сервера")
    print("Могут менять ники другим (Manage Nicknames):", ", ".join(r["name"] for r in human if int(r["permissions"]) & OTHERS and not int(r["permissions"]) & ADMIN) or "никто больше")
    print("Это был просмотр, ничего не изменено" if mode == "show" else "ГОТОВО")
main()
