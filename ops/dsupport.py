# Права Discord Support и Head Discord Support.
# Общие права на сервере: тайм-аут (следят за чатами); с «delete» ещё и удаление сообщений.
# dsupport — показать; dsupport apply [delete] — открыть доступ к обращениям, ИИ зовёт их первыми; dsupport off — убрать
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); CFG = os.path.join(BASE, "config.json")
RAW = "https://raw.githubusercontent.com/mamba2011/lunasmp-pack/main/ops/ticketai.py"
TIMEOUT, DELETE = 1 << 40, 1 << 13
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
                                   headers={"Authorization": "Bot " + token(), "User-Agent": "VertexBot (dsupport, 1.0)", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as h: return json.loads(h.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2); continue
            raise
def save(c):
    t = CFG + ".new"
    with open(t, "w", encoding="utf-8") as f: json.dump(c, f, ensure_ascii=False, indent=2)
    shutil.copymode(CFG, t); os.replace(t, CFG)
def restart(): return subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}")).returncode == 0
def edit(c, head, sup, on=True):
    """staff — может забирать и отвечать; support.senior — может закрывать (только Head)."""
    sw, s = c.setdefault("staff_watch", {}), c.setdefault("support", {})
    like = lambda l, x: str(x) if l and isinstance(l[0], str) else int(x)
    st = [x for x in sw.get("staff_role_ids") or [] if int(x) not in (int(head), int(sup))]
    sn = [x for x in s.get("senior_role_ids") or sw.get("senior_role_ids") or [] if int(x) not in (int(head), int(sup))]
    sw["staff_role_ids"] = st + ([like(st, head), like(st, sup)] if on else []); s["senior_role_ids"] = sn + ([like(sn, head)] if on else [])
    s["ds_role_ids"] = [int(head), int(sup)] if on else []
def main():
    cmd = (sys.argv[1:] or ["show"])[0]; roles = req("GET", f"/guilds/{GUILD}/roles")
    head = next((r for r in roles if re.search(r"head\s+discord\s+support", r["name"], re.I)), None)
    sup = next((r for r in roles if re.search(r"discord\s+support", r["name"], re.I) and r is not head), None)
    if not head or not sup: sys.exit("Не нашёл роли Discord Support. Сначала rolestyle apply")
    c = json.load(open(CFG, encoding="utf-8")); names = {r["id"]: r["name"] for r in roles}
    show = lambda l: ", ".join(names.get(str(x), str(x)) for x in l or []) or "—"
    print("Роли:", head["name"], "|", sup["name"]); s, sw = c.get("support", {}), c.get("staff_watch", {})
    print("Забирают обращения:", show(sw.get("staff_role_ids"))); print("Закрывают обращения:", show(s.get("senior_role_ids") or sw.get("senior_role_ids")))
    want = 0 if cmd == "off" else TIMEOUT | (DELETE if "delete" in sys.argv else 0)
    print("Общие права обеих ролей:", "без прав" if not want else "тайм-аут" + (" и удаление сообщений" if want & DELETE else ""))
    for r in (head, sup):
        if int(r["permissions"]) & ~want: print(f"  у «{r['name']}» есть лишние права ({int(r['permissions']) & ~want}), " + ("уберу" if cmd == "show" else "убираю"))
    n = [x for x in req("GET", f"/guilds/{GUILD}/channels") if x["name"].startswith("ticket-") and "Обращение #" in (x.get("topic") or "")]
    print(f"Открытых обращений: {len(n)}, из них анкет (Support их не увидит): {sum('Анкета' in x['topic'] for x in n)}")
    if cmd not in ("apply", "off"): print("\nЭто просмотр, ничего не изменено. Включить: dsupport apply"); return
    if cmd == "apply":                                  # права — первым делом, от тикетов не зависят
        for r in (head, sup):
            try: req("PATCH", f"/guilds/{GUILD}/roles/{r['id']}", {"permissions": str(want)})
            except urllib.error.HTTPError as e: print(f"  права «{r['name']}» НЕ ПОСТАВИЛИСЬ: {e.code} {e.read()[:200].decode(errors='replace')}")
        now = {r["id"]: int(r["permissions"]) for r in req("GET", f"/guilds/{GUILD}/roles")}
        print("\nПрава сейчас (прочитал из Discord):")
        for r in (head, sup): print(f"  {r['name']}: " + (", ".join(n for b, n in ((TIMEOUT, "Time out members"), (DELETE, "Manage Messages")) if now[r["id"]] & b) or "ПУСТО"))
        print("\nТеперь доступ к обращениям:")
    old = json.dumps(c); shutil.copy2(CFG, CFG + ".before-dsupport"); edit(c, head["id"], sup["id"], cmd == "apply"); save(c)
    if cmd == "off":
        for x in n:
            for r in (head, sup):
                if any(o["id"] == r["id"] for o in x.get("permission_overwrites", [])): req("DELETE", f"/channels/{x['id']}/permissions/{r['id']}")
        for r in (head, sup): req("PATCH", f"/guilds/{GUILD}/roles/{r['id']}", {"permissions": "0"})
        restart(); print("ГОТОВО: доступ убран"); return
    if not c.get("ticket_ai", {}).get("enabled"):
        save(json.loads(old)); sys.exit("ИИ в обращениях выключен, а доступ выдаёт он. Сначала: ticketai apply old. Права ролей выше уже поставлены")
    try: code = urllib.request.urlopen(urllib.request.Request("https://api.github.com/repos/mamba2011/lunasmp-pack/contents/ops/ticketai.py?ref=main", headers={"Accept": "application/vnd.github.raw+json", "User-Agent": "vx"})).read()
    except OSError: code = urllib.request.urlopen(f"{RAW}?{int(time.time())}").read()
    if b"support_access" not in code: save(json.loads(old)); sys.exit("GitHub ещё отдаёт старую версию, доступ к обращениям не менял. Повтори через 5 минут")
    with tempfile.NamedTemporaryFile("wb", suffix=".py", delete=False) as f: f.write(code)
    r = subprocess.run([sys.executable, f.name, "apply", "keep"], cwd=BASE, capture_output=True, text=True); os.unlink(f.name)
    if r.returncode or "ГОТОВО" not in r.stdout:
        save(json.loads(old)); restart(); sys.exit("Права ролей поставлены, а доступ к обращениям не вышел, пришли это Клоду:\n" + (r.stdout + r.stderr)[-1200:])
    print("ГОТОВО. Бот открывает обращения для Support, это займёт минуту-две."); print("Забирают:", show(c["staff_watch"]["staff_role_ids"])); print("Закрывают:", show(c["support"]["senior_role_ids"]))
if __name__ == "__main__": main()
