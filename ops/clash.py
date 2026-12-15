# Vertex Clash: категория, роли и каналы двух кланов + панель с кнопками + модуль бота.
# Команды:  clash            — всё настроить (повторный запуск ничего не дублирует)
#           clash close/open — закрыть/открыть регистрацию
#           clash list       — список участников
#           clash rename a "Название" — переименовать клан (a или b)
import json, os, re, shutil, subprocess, sys, time, urllib.request
BASE = os.path.expanduser("~/apps/lunasmp-bot"); PKG = os.path.join(BASE, "lunasmp")
GUILD = "1485717760544870484"; ADMIN_ALL = "1562118355626754089"; API = "https://discord.com/api/v10"
CFGP = os.path.join(BASE, "vertex_clash.json")
SRC = '"""Vertex Clash: регистрация в два клана кнопками с балансом (разница не больше MAX_DIFF)."""\nimport asyncio, json, logging, sqlite3, time\nfrom pathlib import Path\nimport discord\n\nROOT = Path(__file__).resolve().parent.parent\nCFG = ROOT / "vertex_clash.json"\nDB = ROOT / "vertex_clash.db"\nlog = logging.getLogger("vertex_clash")\n_lock = asyncio.Lock()\nMIN_ACCOUNT_DAYS = 14\n\n\ndef cfg():\n    try:\n        return json.loads(CFG.read_text(encoding="utf-8"))\n    except Exception:\n        return {}\n\n\ndef _db():\n    con = sqlite3.connect(DB)\n    con.execute("create table if not exists reg(user integer primary key, clan text, ts real)")\n    return con\n\n\ndef counts():\n    con = _db()\n    c = {"a": 0, "b": 0}\n    for clan, n in con.execute("select clan, count(*) from reg group by clan"):\n        c[clan] = n\n    con.close()\n    return c\n\n\ndef clan_of(uid):\n    con = _db(); r = con.execute("select clan from reg where user=?", (uid,)).fetchone(); con.close()\n    return r[0] if r else None\n\n\ndef _set(uid, clan):\n    con = _db()\n    if clan is None:\n        con.execute("delete from reg where user=?", (uid,))\n    else:\n        con.execute("insert or replace into reg(user, clan, ts) values(?,?,?)", (uid, clan, time.time()))\n    con.commit(); con.close()\n\n\ndef _name(c, k):\n    return c.get("clans", {}).get(k, {}).get("name", "Клан " + k.upper())\n\n\ndef _emoji(c, k):\n    return c.get("clans", {}).get(k, {}).get("emoji", "⚔")\n\n\ndef build_view(c=None):\n    c = c or cfg(); n = counts(); closed = not c.get("open", True)\n    v = discord.ui.View(timeout=None)\n    for k, style in (("a", discord.ButtonStyle.danger), ("b", discord.ButtonStyle.primary)):\n        v.add_item(ClashBtn(k, label=f"{_name(c, k)} ({n[k]})", style=style, emoji=_emoji(c, k), disabled=closed))\n    v.add_item(ClashBtn("any", label="Любой", style=discord.ButtonStyle.success, emoji="🎲", disabled=closed))\n    v.add_item(ClashBtn("me", label="Мой клан", style=discord.ButtonStyle.secondary, emoji="🛡"))\n    v.add_item(ClashBtn("info", label="Как это работает", style=discord.ButtonStyle.secondary, emoji="📜"))\n    v.add_item(ClashBtn("leave", label="Выйти из турнира", style=discord.ButtonStyle.secondary, emoji="🚪", disabled=closed))\n    for lab, url in c.get("links", []):\n        v.add_item(discord.ui.Button(label=lab, url=url, style=discord.ButtonStyle.link))\n    return v\n\n\nasync def refresh_panel(client):\n    c = cfg()\n    try:\n        ch = client.get_channel(int(c["panel_channel"])) or await client.fetch_channel(int(c["panel_channel"]))\n        await ch.get_partial_message(int(c["panel_message"])).edit(view=build_view(c))\n    except Exception:\n        log.exception("clash refresh_panel")\n\n\nINFO = ("**Как работает регистрация**\\n"\n        "Выбери клан кнопкой. Один клан не может обогнать другой больше чем на {d} человека: "\n        "если кнопка твоего клана не пускает, подожди или выбери другой.\\n"\n        "«Любой» отправит тебя туда, где людей меньше.\\n"\n        "Сменить клан можно до закрытия регистрации, если это не нарушает баланс.\\n"\n        "После вступления откроется закрытый канал твоего клана. Его видят только твои соклановцы и администрация.\\n\\n"\n        "-# Один аккаунт на человека. Аккаунты младше {m} дней не допускаются. Альты и накрутка голосов — снятие с турнира.")\n\n\nclass ClashBtn(discord.ui.DynamicItem[discord.ui.Button], template=r"vxclash:(?P<a>a|b|any|me|info|leave)"):\n    def __init__(self, a, label=None, style=discord.ButtonStyle.secondary, emoji=None, disabled=False):\n        super().__init__(discord.ui.Button(label=label or a, style=style, emoji=emoji, disabled=disabled,\n                                           custom_id=f"vxclash:{a}"))\n        self.a = a\n\n    @classmethod\n    async def from_custom_id(cls, interaction, item, match):\n        return cls(match["a"])\n\n    async def callback(self, it: discord.Interaction):\n        try:\n            await self._run(it)\n        except Exception:\n            log.exception("clash button %s", self.a)\n            if not it.response.is_done():\n                await it.response.send_message("Что-то пошло не так, попробуй ещё раз.", ephemeral=True)\n\n    async def _run(self, it):\n        c = cfg(); a = self.a; uid = it.user.id\n        if a == "info":\n            return await it.response.send_message(INFO.format(d=c.get("max_diff", 2), m=MIN_ACCOUNT_DAYS), ephemeral=True)\n        if a == "me":\n            k = clan_of(uid)\n            msg = f"Ты в клане **{_name(c, k)}**." if k else "Ты пока не записан в турнир."\n            return await it.response.send_message(msg, ephemeral=True)\n        if not c.get("open", True):\n            return await it.response.send_message("Регистрация закрыта.", ephemeral=True)\n        g = it.guild; m = it.user if isinstance(it.user, discord.Member) else g.get_member(uid)\n        if m is None:\n            return await it.response.send_message("Не вижу тебя на сервере, попробуй ещё раз.", ephemeral=True)\n        if (discord.utils.utcnow() - m.created_at).days < MIN_ACCOUNT_DAYS:\n            return await it.response.send_message(f"Аккаунт должен быть старше {MIN_ACCOUNT_DAYS} дней.", ephemeral=True)\n        roles = {k: g.get_role(int(v["role"])) for k, v in c["clans"].items()}\n        async with _lock:\n            n = counts(); cur = clan_of(uid); md = int(c.get("max_diff", 2))\n            if a == "leave":\n                if not cur:\n                    return await it.response.send_message("Ты и так не записан.", ephemeral=True)\n                other = "b" if cur == "a" else "a"\n                if (n[other]) - (n[cur] - 1) > md:\n                    return await it.response.send_message("Сейчас выйти нельзя: нарушится баланс кланов. Попробуй чуть позже.", ephemeral=True)\n                _set(uid, None)\n                if roles.get(cur): await m.remove_roles(roles[cur], reason="Vertex Clash: выход")\n                await it.response.send_message("Ты вышел из турнира.", ephemeral=True)\n            else:\n                k = a if a in ("a", "b") else ("a" if n["a"] < n["b"] or (n["a"] == n["b"] and cur != "a") else "b")\n                if a == "any" and cur:\n                    return await it.response.send_message(f"Ты уже в клане **{_name(c, cur)}**.", ephemeral=True)\n                if cur == k:\n                    return await it.response.send_message(f"Ты уже в клане **{_name(c, k)}**.", ephemeral=True)\n                o = "b" if k == "a" else "a"\n                nk, no = n[k] + 1, n[o] - (1 if cur == o else 0)\n                if nk - no > md:\n                    return await it.response.send_message(\n                        f"В клане **{_name(c, k)}** уже на {n[k]-n[o]} больше людей. Подожди, пока в другой клан кто-то вступит, или выбери другой.", ephemeral=True)\n                _set(uid, k)\n                if cur and roles.get(cur): await m.remove_roles(roles[cur], reason="Vertex Clash: смена клана")\n                if roles.get(k): await m.add_roles(roles[k], reason="Vertex Clash: регистрация")\n                ch = c["clans"][k].get("channel")\n                extra = f" Твой канал: <#{ch}>" if ch else ""\n                await it.response.send_message(f"Ты в клане **{_name(c, k)}**!{extra}", ephemeral=True)\n        await refresh_panel(it.client)\n\n\ndef start_vertex_clash(client):\n    if getattr(client, "_vx_clash", False):\n        return\n    client._vx_clash = True\n    try:\n        client.add_dynamic_items(ClashBtn)\n    except Exception:\n        log.exception("clash add_dynamic_items")\n'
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
TOK = token()
def req(method, path, body=None, reason=None):
    h = {"Authorization": "Bot " + TOK, "Content-Type": "application/json", "User-Agent": "VertexBot (clash, 1.0)"}
    if reason: h["X-Audit-Log-Reason"] = urllib.request.quote(reason)
    for _ in range(5):
        r = urllib.request.Request(API + path, method=method, headers=h,
                                   data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            raise RuntimeError(f"{method} {path}: {e.code} {e.read()[:300]}")
def load():
    try: return json.load(open(CFGP, encoding="utf-8"))
    except Exception: return {}
def save(c): json.dump(c, open(CFGP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

VIEW, SEND, HIST, REACT, EMBED, ATTACH = 1 << 10, 1 << 11, 1 << 16, 1 << 6, 1 << 14, 1 << 15
CONNECT, SPEAK, STREAM, VAD = 1 << 20, 1 << 21, 1 << 9, 1 << 25
TALK = VIEW | SEND | HIST | REACT | EMBED | ATTACH
VOICE = VIEW | CONNECT | SPEAK | STREAM | VAD

def ow(i, t, allow=0, deny=0): return {"id": str(i), "type": t, "allow": str(allow), "deny": str(deny)}

def panel_components(c, n):
    nm = lambda k: c["clans"][k]["name"]
    closed = not c.get("open", True)
    b = lambda cid, lab, st, em=None, dis=False: {"type": 2, "custom_id": "vxclash:" + cid, "label": lab, "style": st,
                                                 **({"emoji": {"name": em}} if em else {}), "disabled": dis}
    rows = [{"type": 1, "components": [b("a", f"{nm('a')} ({n['a']})", 4, c['clans']['a']['emoji'], closed),
                                        b("b", f"{nm('b')} ({n['b']})", 1, c['clans']['b']['emoji'], closed),
                                        b("any", "Любой", 3, "🎲", closed)]},
            {"type": 1, "components": [b("me", "Мой клан", 2, "🛡"), b("info", "Как это работает", 2, "📜"),
                                        b("leave", "Выйти из турнира", 2, "🚪", closed)]}]
    if c.get("links"):
        rows.append({"type": 1, "components": [{"type": 2, "style": 5, "label": l, "url": u} for l, u in c["links"]]})
    return rows

EMBED_TXT = (
    "Два клана, одна война на все выходные. Сторону выбираешь ты, лидеров выбираете вы, а лут падает с неба.\n\n"
    "**Как вступить**\nНажми кнопку клана ниже. Один клан не может обогнать другой больше чем на 2 человека. "
    "Всё равно за кого? Жми **«Любой»**. После вступления откроется закрытый канал твоего клана.\n\n"
    "**Регистрация** — до пятницы, 18 декабря\n**Выборы лидеров** — пятница, вечер\n"
    "**Первая стрела** — суббота, 19 декабря\n**Вторая стрела** — воскресенье, 20 декабря (при 1:1 сразу решающая)\n\n"
    "**Стрела:** без второй жизни, аирдропы каждые 10 минут, до 3 часов, через полтора часа граница сужается.\n\n"
    "-# Один аккаунт на человека, аккаунты младше 14 дней не допускаются. Альты, накрутка голосов, читы и сговор с врагом — снятие с турнира.")

def deploy_module():
    mod = os.path.join(PKG, "vertex_clash.py"); botp = os.path.join(PKG, "bot.py")
    old_bot = open(botp, encoding="utf-8").read(); had = os.path.exists(mod)
    old_mod = open(mod, encoding="utf-8").read() if had else None
    open(mod, "w", encoding="utf-8").write(SRC)
    bot = old_bot
    if "start_vertex_clash" not in bot:
        shutil.copy(botp, botp + ".bak-clash")
        L = bot.splitlines(keepends=True)
        imp = next((i for i, l in enumerate(L) if l.startswith("from .vertex_support import")), None)
        call = next((i for i, l in enumerate(L) if "start_support_loop(self)" in l and "import" not in l), None)
        if imp is None or call is None:
            if not had: os.remove(mod)
            sys.exit("не нашёл места в bot.py (import=%s call=%s) — ничего не изменено" % (imp, call))
        ind = L[call][:len(L[call]) - len(L[call].lstrip())]
        L.insert(call + 1, ind + "start_vertex_clash(self)\n")
        L.insert(imp + 1, "from .vertex_clash import start_vertex_clash\n")
        open(botp, "w", encoding="utf-8").write("".join(L))
    chk = subprocess.run([os.path.join(BASE, ".venv/bin/python"), "-c", "import lunasmp.vertex_clash, lunasmp.bot"],
                         cwd=BASE, capture_output=True, text=True)
    if chk.returncode != 0:
        open(botp, "w", encoding="utf-8").write(old_bot)
        if had: open(mod, "w", encoding="utf-8").write(old_mod)
        else: os.remove(mod)
        sys.exit("ОШИБКА импорта, всё откатил:\n" + chk.stderr[-1500:])
    uid = os.getuid(); env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{uid}")
    r = subprocess.run(["systemctl", "--user", "restart", "lunasmp.service"], env=env, capture_output=True, text=True)
    print("модуль бота:", "установлен, бот перезапущен" if r.returncode == 0 else "ошибка перезапуска " + r.stderr)

def counts():
    import sqlite3
    p = os.path.join(BASE, "vertex_clash.db"); n = {"a": 0, "b": 0}
    if not os.path.exists(p): return n
    con = sqlite3.connect(p)
    try:
        for k, v in con.execute("select clan, count(*) from reg group by clan"): n[k] = v
    except Exception: pass
    con.close(); return n

def update_panel(c):
    req("PATCH", f"/channels/{c['panel_channel']}/messages/{c['panel_message']}",
        {"components": panel_components(c, counts())})

def setup():
    c = load(); me = req("GET", "/users/@me")["id"]
    c.setdefault("open", True); c.setdefault("max_diff", 2)
    c.setdefault("links", [["Сайт", "https://vertex-smp.ru"], ["Telegram", "https://t.me/Vertex_SMP"]])
    c.setdefault("clans", {"a": {"name": "Красные", "emoji": "🔴", "color": 0xE53935},
                           "b": {"name": "Синие", "emoji": "🔵", "color": 0x1E88E5}})
    roles = {r["id"]: r for r in req("GET", f"/guilds/{GUILD}/roles")}
    chans = {ch["id"]: ch for ch in req("GET", f"/guilds/{GUILD}/channels")}
    for k, cl in c["clans"].items():
        if cl.get("role") not in roles:
            r = req("POST", f"/guilds/{GUILD}/roles", {"name": f"Клан {cl['name']}", "color": cl["color"],
                                                       "hoist": False, "mentionable": True, "permissions": "0"}, "Vertex Clash")
            cl["role"] = r["id"]; print("роль создана:", r["name"])
        elif roles[cl["role"]].get("permissions") != "0":
            req("PATCH", f"/guilds/{GUILD}/roles/{cl['role']}", {"permissions": "0"}, "Vertex Clash: роль без лишних прав")
            print("права роли обнулены:", roles[cl["role"]]["name"])
    if c.get("category") not in chans:
        cat = req("POST", f"/guilds/{GUILD}/channels", {"name": "⟨⚔⟩ VERTEX CLASH", "type": 4, "position": 0}, "Vertex Clash")
        c["category"] = cat["id"]; print("категория создана")
    def mk(key, body):
        if c.get(key) in chans: return c[key]
        ch = req("POST", f"/guilds/{GUILD}/channels", dict(body, parent_id=c["category"]), "Vertex Clash")
        c[key] = ch["id"]; print("канал создан:", ch["name"]); time.sleep(0.4); return ch["id"]
    mk("panel_channel", {"name": "⟨⚔⟩-турнир", "type": 0,
        "topic": "Vertex Clash: регистрация в кланы кнопками",
        "permission_overwrites": [ow(GUILD, 0, VIEW | HIST, SEND), ow(ADMIN_ALL, 0, TALK), ow(me, 1, TALK)]})
    for k, cl in c["clans"].items():
        priv = [ow(GUILD, 0, 0, VIEW), ow(cl["role"], 0, TALK | VOICE), ow(ADMIN_ALL, 0, TALK | VOICE), ow(me, 1, TALK | VOICE)]
        cl["channel"] = mk(f"ch_{k}", {"name": f"⟨{cl['emoji']}⟩-{cl['name'].lower()}", "type": 0,
                                       "topic": f"Закрытый канал клана {cl['name']}. Видят только соклановцы и администрация.",
                                       "permission_overwrites": priv})
        cl["voice"] = mk(f"vc_{k}", {"name": f"{cl['emoji']} {cl['name']} — голос", "type": 2, "permission_overwrites": priv})
    save(c)
    if not c.get("panel_message"):
        m = req("POST", f"/channels/{c['panel_channel']}/messages", {
            "embeds": [{"title": "Vertex Clash: война двух кланов", "description": EMBED_TXT, "color": 0x8E44FF}],
            "components": panel_components(c, counts())})
        c["panel_message"] = m["id"]; print("панель с кнопками отправлена")
        for k, cl in c["clans"].items():
            req("POST", f"/channels/{cl['channel']}/messages", {"embeds": [{
                "title": f"{cl['emoji']} Клан {cl['name']}", "color": cl["color"],
                "description": "Это закрытый штаб вашего клана. Его видят только соклановцы и администрация.\n\n"
                               "Здесь обсуждаем тактику, договариваемся о сборе перед стрелой и выбираем лидера. "
                               f"Для голоса во время боя есть <#{cl['voice']}>.\n\n"
                               "-# Сливать информацию врагу запрещено — снятие с турнира."}]})
        save(c)
    else:
        update_panel(c)
    deploy_module()
    print("ГОТОВО. Панель: https://discord.com/channels/%s/%s" % (GUILD, c["panel_channel"]))

def main():
    a = sys.argv[1:]; c = load()
    if not a or a[0] == "setup": return setup()
    if not c: sys.exit("сначала запусти clash без аргументов")
    if a[0] in ("close", "open"):
        c["open"] = a[0] == "open"; save(c); update_panel(c)
        print("регистрация", "открыта" if c["open"] else "закрыта")
    elif a[0] == "list":
        import sqlite3
        con = sqlite3.connect(os.path.join(BASE, "vertex_clash.db"))
        rows = con.execute("select clan, user from reg order by clan, ts").fetchall(); con.close()
        n = counts(); print(f"{c['clans']['a']['name']}: {n['a']} | {c['clans']['b']['name']}: {n['b']}")
        for k, u in rows: print(c["clans"][k]["name"], u)
    elif a[0] == "rename" and len(a) >= 3 and a[1] in ("a", "b"):
        k, name = a[1], " ".join(a[2:]); cl = c["clans"][k]; cl["name"] = name
        req("PATCH", f"/guilds/{GUILD}/roles/{cl['role']}", {"name": f"Клан {name}"})
        req("PATCH", f"/channels/{cl['channel']}", {"name": f"⟨{cl['emoji']}⟩-{name.lower()}"})
        req("PATCH", f"/channels/{cl['voice']}", {"name": f"{cl['emoji']} {name} — голос"})
        save(c); update_panel(c); print("клан переименован:", name)
    else:
        print(__doc__ or "команды: clash | close | open | list | rename a|b Название")
main()
