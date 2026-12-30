# Права Discord Support и Head Discord Support.
# dsupport — показать; dsupport apply — открыть доступ к обращениям, ИИ зовёт их первыми, и поставить права; dsupport off — убрать
# dsupport compare — сравнить права с Админом, ничего не менять
# dsupport rights  — как у Админа и немного сверху; кик, бан и @everyone только у Head, у Support, Админа и всех ролей ниже убрать
# dsupport rights back — вернуть ролям прежние права
# dsupport channels — открыть те же каналы, что Админу, с теми же правами (кроме раздела обращений); dsupport channels off — закрыть обратно
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); CFG = os.path.join(BASE, "config.json")
RAW = "https://raw.githubusercontent.com/mamba2011/lunasmp-pack/main/ops/ticketai.py"
ADMIN = "1485728166554239149"
P = {0: "Create Invite", 1: "Kick Members", 2: "Ban Members", 3: "Administrator", 4: "Manage Channels", 5: "Manage Server", 6: "Add Reactions", 7: "View Audit Log", 8: "Priority Speaker", 9: "Video", 10: "View Channels", 11: "Send Messages", 12: "Send TTS", 13: "Manage Messages", 14: "Embed Links", 15: "Attach Files", 16: "Read Message History", 17: "Mention Everyone", 18: "External Emoji", 19: "View Server Insights", 20: "Connect", 21: "Speak", 22: "Mute Members", 23: "Deafen Members", 24: "Move Members", 25: "Use Voice Activity", 26: "Change Nickname", 27: "Manage Nicknames", 28: "Manage Roles", 29: "Manage Webhooks", 30: "Manage Expressions", 31: "Application Commands", 32: "Request to Speak", 33: "Manage Events", 34: "Manage Threads", 35: "Create Public Threads", 36: "Create Private Threads", 37: "External Stickers", 38: "Send in Threads", 39: "Activities", 40: "Time out members", 41: "View Monetization", 42: "Soundboard", 43: "Create Expressions", 44: "Create Events", 45: "External Sounds", 46: "Voice Messages", 48: "Set Voice Channel Status", 51: "Pin Messages", 52: "Bypass Slowmode", 49: "Polls", 50: "External Apps"}
DANGER = sum(1 << b for b in (3, 4, 5, 28, 29))                    # с ними можно снести или захватить сервер
PLUS = sum(1 << b for b in (7, 13, 22, 23, 24, 27, 34, 40))       # чуть больше: журнал аудита, модерация чатов, веток и голосовых
def words(v): return ", ".join(P.get(b, f"право №{b}") for b in range(64) if v >> b & 1) or "нет"
HEAD_ONLY = 1 << 1 | 1 << 2 | 1 << 17                               # кик, бан, @everyone
RBAK = os.path.join(BASE, "data", "dsupport_rights_backup.json")
def compare(roles, head, sup):
    a = int(next(r for r in roles if r["id"] == ADMIN)["permissions"]); chans = req("GET", f"/guilds/{GUILD}/channels")
    print("\nУ Админа:", words(a))
    for r in (head, sup):
        s = int(r["permissions"]); print(f"\n{r['name']}: {words(s)}\n  нет, а у Админа есть: {words(a & ~s)}\n  есть, а у Админа нет: {words(s & ~a)}")
    if a & DANGER: print("\nОпасные права Админа, их Support сам не получит:", words(a & DANGER))
    see = lambda c, i: any(o["id"] == i and int(o["allow"]) >> 10 & 1 for o in c.get("permission_overwrites", []))
    miss = [c["name"] for c in chans if see(c, ADMIN) and not see(c, sup["id"]) and not re.match(r"(ticket|closed)-", c["name"])]
    print("\nКаналы и разделы, открытые Админу отдельно, а Support нет:", ", ".join(miss) or "нет")
def channels(head, sup, off):
    """Повторить для Support отдельные права Админа в каналах. Обращения и анкеты не трогаем: ими управляет бот."""
    n = 0
    for c in sorted(req("GET", f"/guilds/{GUILD}/channels"), key=lambda c: (c["type"] != 4, c["position"])):
        ow = {o["id"]: o for o in c.get("permission_overwrites", [])}; a = ow.get(ADMIN)
        if not a or re.match(r"(ticket|closed)-", c["name"]) or "обращени" in c["name"].lower() or "Обращение #" in (c.get("topic") or ""): continue
        done = []
        for r in (head, sup):
            if off:
                if r["id"] in ow: req("DELETE", f"/channels/{c['id']}/permissions/{r['id']}"); done.append(r)
                continue
            body = {"type": 0, "allow": str(int(a["allow"]) & ~DANGER & ~(0 if r is head else HEAD_ONLY)), "deny": a["deny"]}; was = ow.get(r["id"])
            if was and was["allow"] == body["allow"] and was["deny"] == body["deny"]: continue
            try: req("PUT", f"/channels/{c['id']}/permissions/{r['id']}", body); done.append(r)
            except urllib.error.HTTPError as e: print(f"  {c['name']}: не вышло ({e.code})")
        if done: n += 1; print(f"  {'закрыт' if off else 'как у Админа'}: {c['name']}" + ("" if off else f" · можно: {words(int(a['allow']) & ~DANGER)}"))
    print(f"ГОТОВО, каналов и разделов: {n}")
def put(r, v):
    try: req("PATCH", f"/guilds/{GUILD}/roles/{r['id']}", {"permissions": str(v)}); return True
    except urllib.error.HTTPError as e: print(f"  «{r['name']}» НЕ ВЫШЛО: {e.code} {e.read()[:150].decode(errors='replace')}"); return False
def rights(roles, head, sup):
    try: bak = json.load(open(RBAK, encoding="utf-8"))
    except (OSError, ValueError): bak = {"roles": {}, "chans": []}
    a = int(next(r for r in roles if r["id"] == ADMIN)["permissions"]) & ~DANGER
    low = [r for r in roles if r["position"] < head["position"] and r["id"] not in (head["id"], sup["id"]) and not r.get("managed")]
    chans = [(c, x) for c in req("GET", f"/guilds/{GUILD}/channels") for x in c.get("permission_overwrites", []) if x["id"] in {r["id"] for r in low} | {sup["id"]} and int(x["allow"]) & HEAD_ONLY]
    for r in low + [head, sup]: bak["roles"].setdefault(r["id"], r["permissions"])
    for c, x in chans:
        if not any(y[0] == c["id"] and y[1]["id"] == x["id"] for y in bak["chans"]): bak["chans"].append([c["id"], x])
    with open(RBAK, "w", encoding="utf-8") as f: json.dump(bak, f)
    put(head, a | PLUS | HEAD_ONLY); put(sup, (a | PLUS) & ~HEAD_ONLY)
    print("\nУбираю кик, бан и @everyone:")
    for r in low:
        v = int(r["permissions"])
        if v & 1 << 3: print(f"  ВНИМАНИЕ: у «{r['name']}» право Administrator, оно включает всё. Сними его вручную, если не нужно")
        if v & HEAD_ONLY and put(r, v & ~HEAD_ONLY): print(f"  {r['name']}: убрал {words(v & HEAD_ONLY)}")
    for c, x in chans:
        try: req("PUT", f"/channels/{c['id']}/permissions/{x['id']}", {"type": x["type"], "allow": str(int(x["allow"]) & ~HEAD_ONLY), "deny": x["deny"]}); print(f"  в канале {c['name']}: убрал {words(int(x['allow']) & HEAD_ONLY)}")
        except urllib.error.HTTPError as e: print(f"  канал {c['name']}: не вышло ({e.code})")
    now = sorted(req("GET", f"/guilds/{GUILD}/roles"), key=lambda r: -r["position"]); av = int(next(r for r in now if r["id"] == ADMIN)["permissions"])
    print("\nКто теперь может кикать, банить или тегать everyone (прочитал из Discord):")
    for r in now:
        v = int(r["permissions"])
        if v & (HEAD_ONLY | 1 << 3): print(f"  {r['name']}: " + (words(v & HEAD_ONLY) if not v & 1 << 3 else "всё (Administrator)") + (" · бот" if r.get("managed") else ""))
    for r in now:
        if r["id"] in (head["id"], sup["id"]): v = int(r["permissions"]); print(f"\n{r['name']}\n  больше, чем у Админа: {words(v & ~av)}\n  меньше, чем у Админа: {words(av & ~v)}")
def rights_back(roles):
    if not os.path.exists(RBAK): sys.exit("Копии прав нет, возвращать нечего")
    bak = json.load(open(RBAK, encoding="utf-8")); names = {r["id"]: r for r in roles}
    for i, v in bak["roles"].items():
        if i in names and names[i]["permissions"] != v and put(names[i], int(v)): print("  вернул права:", names[i]["name"])
    for c, x in bak["chans"]:
        try: req("PUT", f"/channels/{c}/permissions/{x['id']}", {"type": x["type"], "allow": x["allow"], "deny": x["deny"]})
        except urllib.error.HTTPError: pass
    os.rename(RBAK, RBAK + ".used")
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
    if cmd == "compare": compare(roles, head, sup); print("\nЭто сравнение, ничего не изменено. Дать права: dsupport rights"); return
    if cmd == "channels": print(); channels(head, sup, "off" in sys.argv[2:]); return
    if cmd == "rights": rights_back(roles) if "back" in sys.argv[2:] else rights(roles, head, sup); print("\nГОТОВО"); return
    n = [x for x in req("GET", f"/guilds/{GUILD}/channels") if x["name"].startswith("ticket-") and "Обращение #" in (x.get("topic") or "")]
    print(f"Открытых обращений: {len(n)}, из них анкет (Support их не увидит): {sum('Анкета' in x['topic'] for x in n)}")
    if cmd not in ("apply", "off"): print("\nЭто просмотр, ничего не изменено. Включить: dsupport apply"); return
    if cmd == "apply":                                  # права — первым делом, от тикетов не зависят
        rights(roles, head, sup)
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
