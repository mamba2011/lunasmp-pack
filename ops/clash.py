# Vertex Clash: категория, роли и каналы двух кланов + панель с кнопками + модуль бота.
# Команды:  clash            — всё настроить (повторный запуск ничего не дублирует)
#           clash close/open — закрыть/открыть регистрацию
#           clash list       — список участников
#           clash rename a "Название" — переименовать клан (a или b)
#           clash election   — включить выборы по расписанию (пт 18.12, МСК: 09:00 заявки, 16:00 чат, 16:30 голосование, 22:00 итоги)
#           clash election 2026-12-18 09:00 16:00 16:30 22:00 — своё расписание (МСК)
#           clash nick       — кнопка «Указать ник» в панели + сообщение с пингом в каналы кланов
#           clash remind     — пингнуть в каналах кланов тех, кто ещё не указал ник
#           clash teams      — собрать teams.yml (ник → клан) для плагина VertexClash
#           clash votes      — текущий подсчёт голосов (только для админов, в консоль)
import json, os, re, shutil, subprocess, sys, time, urllib.request
BASE = os.path.expanduser("~/apps/lunasmp-bot"); PKG = os.path.join(BASE, "lunasmp")
GUILD = "1485717760544870484"; ADMIN_ALL = "1562118355626754089"; API = "https://discord.com/api/v10"
CFGP = os.path.join(BASE, "vertex_clash.json")
SRC = '"""Vertex Clash: регистрация в два клана кнопками с балансом (разница не больше MAX_DIFF)."""\nimport asyncio, json, logging, re, sqlite3, time\nfrom pathlib import Path\nimport discord\n\nROOT = Path(__file__).resolve().parent.parent\nCFG = ROOT / "vertex_clash.json"\nDB = ROOT / "vertex_clash.db"\nlog = logging.getLogger("vertex_clash")\n_lock = asyncio.Lock()\nMIN_ACCOUNT_DAYS = 14\n\n\ndef cfg():\n    try:\n        return json.loads(CFG.read_text(encoding="utf-8"))\n    except Exception:\n        return {}\n\n\ndef _db():\n    con = sqlite3.connect(DB)\n    con.execute("create table if not exists reg(user integer primary key, clan text, ts real)")\n    try:\n        con.execute("alter table reg add column nick text")\n    except Exception:\n        pass\n    return con\n\n\ndef counts():\n    con = _db()\n    c = {"a": 0, "b": 0}\n    for clan, n in con.execute("select clan, count(*) from reg group by clan"):\n        c[clan] = n\n    con.close()\n    return c\n\n\ndef clan_of(uid):\n    con = _db(); r = con.execute("select clan from reg where user=?", (uid,)).fetchone(); con.close()\n    return r[0] if r else None\n\n\ndef _set(uid, clan):\n    con = _db()\n    if clan is None:\n        con.execute("delete from reg where user=?", (uid,))\n    else:\n        con.execute("insert or replace into reg(user, clan, ts) values(?,?,?)", (uid, clan, time.time()))\n    con.commit(); con.close()\n\n\ndef _name(c, k):\n    return c.get("clans", {}).get(k, {}).get("name", "Клан " + k.upper())\n\n\ndef _emoji(c, k):\n    return c.get("clans", {}).get(k, {}).get("emoji", "⚔")\n\n\ndef build_view(c=None):\n    c = c or cfg(); n = counts(); closed = not c.get("open", True)\n    v = discord.ui.View(timeout=None)\n    for k, style in (("a", discord.ButtonStyle.danger), ("b", discord.ButtonStyle.primary)):\n        v.add_item(ClashBtn(k, label=f"{_name(c, k)} ({n[k]})", style=style, emoji=_emoji(c, k), disabled=closed))\n    v.add_item(ClashBtn("any", label="Любой", style=discord.ButtonStyle.success, emoji="🎲", disabled=closed))\n    v.add_item(ClashBtn("nick", label="Указать ник", style=discord.ButtonStyle.success, emoji="🎮"))\n    v.add_item(ClashBtn("me", label="Мой клан", style=discord.ButtonStyle.secondary, emoji="🛡"))\n    v.add_item(ClashBtn("info", label="Как это работает", style=discord.ButtonStyle.secondary, emoji="📜"))\n    v.add_item(ClashBtn("leave", label="Выйти из турнира", style=discord.ButtonStyle.secondary, emoji="🚪", disabled=closed))\n    for lab, url in c.get("links", []):\n        v.add_item(discord.ui.Button(label=lab, url=url, style=discord.ButtonStyle.link))\n    return v\n\n\nasync def refresh_panel(client):\n    c = cfg()\n    try:\n        ch = client.get_channel(int(c["panel_channel"])) or await client.fetch_channel(int(c["panel_channel"]))\n        await ch.get_partial_message(int(c["panel_message"])).edit(view=build_view(c))\n    except Exception:\n        log.exception("clash refresh_panel")\n\n\nINFO = ("**Как работает регистрация**\\n"\n        "Выбери клан кнопкой. Один клан не может обогнать другой больше чем на {d} человека: "\n        "если кнопка твоего клана не пускает, подожди или выбери другой.\\n"\n        "«Любой» отправит тебя туда, где людей меньше.\\n"\n        "Сменить клан можно до закрытия регистрации, если это не нарушает баланс.\\n"\n        "После вступления откроется закрытый канал твоего клана. Его видят только твои соклановцы и администрация.\\n\\n"\n        "-# Один аккаунт на человека. Аккаунты младше {m} дней не допускаются. Альты и накрутка голосов — снятие с турнира.")\n\n\nclass ClashBtn(discord.ui.DynamicItem[discord.ui.Button], template=r"vxclash:(?P<a>a|b|any|me|info|leave|nom|vote|nick)"):\n    def __init__(self, a, label=None, style=discord.ButtonStyle.secondary, emoji=None, disabled=False):\n        super().__init__(discord.ui.Button(label=label or a, style=style, emoji=emoji, disabled=disabled,\n                                           custom_id=f"vxclash:{a}"))\n        self.a = a\n\n    @classmethod\n    async def from_custom_id(cls, interaction, item, match):\n        return cls(match["a"])\n\n    async def callback(self, it: discord.Interaction):\n        try:\n            await self._run(it)\n        except Exception:\n            log.exception("clash button %s", self.a)\n            if not it.response.is_done():\n                await it.response.send_message("Что-то пошло не так, попробуй ещё раз.", ephemeral=True)\n\n    async def _run(self, it):\n        c = cfg(); a = self.a; uid = it.user.id\n        if a == "info":\n            return await it.response.send_message(INFO.format(d=c.get("max_diff", 2), m=MIN_ACCOUNT_DAYS), ephemeral=True)\n        if a == "me":\n            k = clan_of(uid); nk = nick_of(uid)\n            msg = f"Ты в клане **{_name(c, k)}**." if k else "Ты пока не записан в турнир."\n            if k:\n                msg += f"\\nНик в игре: **{nk}**" if nk else "\\nНик в игре не указан — нажми «Указать ник», без него на стрелу не пустит."\n            return await it.response.send_message(msg, ephemeral=True)\n        if a == "nick":\n            return await ask_nick(it, c)\n        if a == "nom":\n            return await nominate(it, c)\n        if a == "vote":\n            return await vote_menu(it, c)\n        if not c.get("open", True):\n            return await it.response.send_message("Регистрация закрыта.", ephemeral=True)\n        g = it.guild; m = it.user if isinstance(it.user, discord.Member) else g.get_member(uid)\n        if m is None:\n            return await it.response.send_message("Не вижу тебя на сервере, попробуй ещё раз.", ephemeral=True)\n        if (discord.utils.utcnow() - m.created_at).days < MIN_ACCOUNT_DAYS:\n            return await it.response.send_message(f"Аккаунт должен быть старше {MIN_ACCOUNT_DAYS} дней.", ephemeral=True)\n        roles = {k: g.get_role(int(v["role"])) for k, v in c["clans"].items()}\n        async with _lock:\n            n = counts(); cur = clan_of(uid); md = int(c.get("max_diff", 2))\n            if a == "leave":\n                if not cur:\n                    return await it.response.send_message("Ты и так не записан.", ephemeral=True)\n                other = "b" if cur == "a" else "a"\n                if (n[other]) - (n[cur] - 1) > md:\n                    return await it.response.send_message("Сейчас выйти нельзя: нарушится баланс кланов. Попробуй чуть позже.", ephemeral=True)\n                _set(uid, None)\n                if roles.get(cur): await m.remove_roles(roles[cur], reason="Vertex Clash: выход")\n                await it.response.send_message("Ты вышел из турнира.", ephemeral=True)\n            else:\n                k = a if a in ("a", "b") else ("a" if n["a"] < n["b"] or (n["a"] == n["b"] and cur != "a") else "b")\n                if a == "any" and cur:\n                    return await it.response.send_message(f"Ты уже в клане **{_name(c, cur)}**.", ephemeral=True)\n                if cur == k:\n                    return await it.response.send_message(f"Ты уже в клане **{_name(c, k)}**.", ephemeral=True)\n                o = "b" if k == "a" else "a"\n                nk, no = n[k] + 1, n[o] - (1 if cur == o else 0)\n                if nk - no > md:\n                    return await it.response.send_message(\n                        f"В клане **{_name(c, k)}** уже на {n[k]-n[o]} больше людей. Подожди, пока в другой клан кто-то вступит, или выбери другой.", ephemeral=True)\n                _set(uid, k)\n                if cur and roles.get(cur): await m.remove_roles(roles[cur], reason="Vertex Clash: смена клана")\n                if roles.get(k): await m.add_roles(roles[k], reason="Vertex Clash: регистрация")\n                ch = c["clans"][k].get("channel")\n                extra = f" Твой канал: <#{ch}>" if ch else ""\n                await it.response.send_message(f"Ты в клане **{_name(c, k)}**!{extra}", ephemeral=True)\n        await refresh_panel(it.client)\n\n\n\n# ───────────────────────── ник в Minecraft ─────────────────────────\nNICK_RE = re.compile(r"^[A-Za-z0-9_]{3,16}$")\n\n\ndef nick_of(uid):\n    con = _db(); r = con.execute("select nick from reg where user=?", (uid,)).fetchone(); con.close()\n    return r[0] if r and r[0] else None\n\n\nclass NickModal(discord.ui.Modal, title="Ник в Minecraft"):\n    nick = discord.ui.TextInput(label="Твой ник в игре (как в Minecraft)", min_length=3, max_length=16,\n                                placeholder="Например: Steve_2010")\n\n    def __init__(self, old=None):\n        super().__init__()\n        if old:\n            self.nick.default = old\n\n    async def on_submit(self, it: discord.Interaction):\n        v = self.nick.value.strip()\n        if not NICK_RE.match(v):\n            return await it.response.send_message("Ник в Minecraft — это 3–16 символов: латинские буквы, цифры и _. "\n                                                  "Нажми «Указать ник» ещё раз.", ephemeral=True)\n        k = clan_of(it.user.id)\n        if not k:\n            return await it.response.send_message("Ты не записан ни в один клан.", ephemeral=True)\n        con = _db()\n        other = con.execute("select user from reg where lower(nick)=lower(?) and user<>?", (v, it.user.id)).fetchone()\n        if other:\n            con.close()\n            return await it.response.send_message(f"Ник **{v}** уже указал другой участник. Если это твой ник, "\n                                                  "напиши администрации.", ephemeral=True)\n        prev = con.execute("select nick from reg where user=?", (it.user.id,)).fetchone()\n        prev = prev[0] if prev else None\n        con.execute("update reg set nick=? where user=?", (v, it.user.id)); con.commit(); con.close()\n        await _admin_log(it, k, v, prev)\n        await it.response.send_message(f"Готово! Ник **{v}** сохранён, клан **{_name(cfg(), k)}**. "\n                                       "Заходи на сервер под этим ником.", ephemeral=True)\n\n\nasync def _admin_log(it, k, nick, prev):\n    c = cfg(); chid = c.get("admin_channel")\n    if not chid or prev == nick:\n        return\n    try:\n        ch = it.client.get_channel(int(chid)) or await it.client.fetch_channel(int(chid))\n        u = it.user; cl = c["clans"][k]\n        e = discord.Embed(title=("Ник изменён" if prev else "Новый ник"), color=cl.get("color", 0x8E44FF))\n        e.add_field(name="Discord", value=f"{u.mention}\\n`{u.name}` · `{u.id}`", inline=True)\n        e.add_field(name="Ник в Minecraft", value=(f"~~{prev}~~ → **{nick}**" if prev else f"**{nick}**"), inline=True)\n        e.add_field(name="Клан", value=f"{cl.get(\'emoji\', \'\')} {cl[\'name\']}", inline=True)\n        created = int(u.created_at.timestamp())\n        joined = getattr(u, "joined_at", None)\n        e.add_field(name="Аккаунт создан", value=f"<t:{created}:D> (<t:{created}:R>)", inline=True)\n        if joined:\n            e.add_field(name="На сервере с", value=f"<t:{int(joined.timestamp())}:D>", inline=True)\n        e.set_thumbnail(url=u.display_avatar.url)\n        await ch.send(embed=e, allowed_mentions=discord.AllowedMentions.none())\n    except Exception:\n        log.exception("clash admin_log")\n\n\nasync def ask_nick(it, c):\n    if not clan_of(it.user.id):\n        return await it.response.send_message("Ты не записан ни в один клан.", ephemeral=True)\n    old = nick_of(it.user.id)\n    if not old:\n        try:\n            con = _edb(); r = con.execute("select nick from cand where user=?", (it.user.id,)).fetchone(); con.close()\n            old = r[0] if r and NICK_RE.match(r[0] or "") else None\n        except Exception:\n            old = None\n    await it.response.send_modal(NickModal(old))\n\n\n# ───────────────────────── выборы лидеров ─────────────────────────\ndef _edb():\n    con = _db()\n    con.execute("create table if not exists cand(user integer primary key, clan text, nick text, program text, msg integer, ts real)")\n    con.execute("create table if not exists votes(user integer primary key, clan text, cand integer, ts real)")\n    return con\n\n\ndef _el(c):\n    return c.get("election", {})\n\n\ndef phase(c, now=None):\n    e = _el(c); now = now or time.time()\n    if not e: return "off"\n    if now < e["nom_from"]: return "before"\n    if now < e["nom_to"]: return "nominate"\n    if now < e["chat_to"]: return "chat"\n    if now < e["vote_to"]: return "vote"\n    return "done"\n\n\ndef _msk(ts):\n    return time.strftime("%H:%M", time.gmtime(ts + 3 * 3600))\n\n\ndef candidates(clan):\n    con = _edb()\n    r = con.execute("select user, nick, program from cand where clan=? order by ts", (clan,)).fetchall()\n    con.close(); return r\n\n\nclass NomModal(discord.ui.Modal, title="Выдвинуться в лидеры клана"):\n    nick = discord.ui.TextInput(label="Ник в Minecraft", max_length=32)\n    program = discord.ui.TextInput(label="Как поведёшь клан", style=discord.TextStyle.paragraph,\n                                   max_length=600, placeholder="Тактика, план на стрелу, почему именно ты")\n\n    def __init__(self, clan, old=None):\n        super().__init__()\n        self.clan = clan\n        if old:\n            self.nick.default, self.program.default = old[0], old[1]\n\n    async def on_submit(self, it: discord.Interaction):\n        c = cfg()\n        if phase(c) != "nominate":\n            return await it.response.send_message("Приём заявок уже закрыт.", ephemeral=True)\n        cl = c["clans"][self.clan]\n        e = discord.Embed(title=f"Кандидат: {self.nick.value}", description=self.program.value,\n                          color=cl.get("color", 0x8E44FF))\n        e.set_author(name=it.user.display_name, icon_url=it.user.display_avatar.url)\n        e.set_footer(text=f"Клан {cl[\'name\']} · выборы лидера")\n        ch = it.client.get_channel(int(cl["channel"]))\n        con = _edb(); old = con.execute("select msg from cand where user=?", (it.user.id,)).fetchone()\n        msg_id = None\n        try:\n            if old and old[0]:\n                await ch.get_partial_message(old[0]).edit(embed=e); msg_id = old[0]\n            else:\n                m = await ch.send(embed=e); msg_id = m.id\n        except Exception:\n            m = await ch.send(embed=e); msg_id = m.id\n        con.execute("insert or replace into cand(user, clan, nick, program, msg, ts) values(?,?,?,?,?,coalesce((select ts from cand where user=?),?))",\n                    (it.user.id, self.clan, self.nick.value, self.program.value, msg_id, it.user.id, time.time()))\n        con.commit(); con.close()\n        await it.response.send_message("Заявка принята, карточка опубликована в канале клана. "\n                                       "Можешь нажать «Выдвинуться» ещё раз, чтобы исправить её.", ephemeral=True)\n\n\nasync def nominate(it, c):\n    k = clan_of(it.user.id)\n    if not k:\n        return await it.response.send_message("Сначала вступи в клан в канале турнира.", ephemeral=True)\n    ph = phase(c)\n    if ph != "nominate":\n        return await it.response.send_message(\n            "Приём заявок ещё не начался." if ph in ("before", "off") else "Приём заявок закрыт.", ephemeral=True)\n    con = _edb(); old = con.execute("select nick, program from cand where user=?", (it.user.id,)).fetchone(); con.close()\n    await it.response.send_modal(NomModal(k, old))\n\n\nclass VoteSelect(discord.ui.Select):\n    def __init__(self, clan, opts, n):\n        super().__init__(placeholder=f"Выбери кандидата" + (f" ({n})" if n else ""), options=opts, min_values=1, max_values=1)\n        self.clan = clan\n\n    async def callback(self, it):\n        c = cfg()\n        if phase(c) != "vote":\n            return await it.response.send_message("Голосование закрыто.", ephemeral=True)\n        if clan_of(it.user.id) != self.clan:\n            return await it.response.send_message("Голосовать можно только в своём клане.", ephemeral=True)\n        cid = int(self.values[0])\n        con = _edb()\n        con.execute("insert or replace into votes(user, clan, cand, ts) values(?,?,?,?)", (it.user.id, self.clan, cid, time.time()))\n        con.commit(); r = con.execute("select nick from cand where user=?", (cid,)).fetchone(); con.close()\n        await it.response.send_message(f"Голос за **{r[0] if r else cid}** учтён. Передумаешь — проголосуй заново до "\n                                       f"{_msk(_el(c)[\'vote_to\'])} МСК.", ephemeral=True)\n\n\nasync def vote_menu(it, c):\n    k = clan_of(it.user.id)\n    if not k:\n        return await it.response.send_message("Голосовать могут только участники кланов.", ephemeral=True)\n    if phase(c) != "vote":\n        return await it.response.send_message("Сейчас голосование не идёт.", ephemeral=True)\n    cs = candidates(k)\n    if not cs:\n        return await it.response.send_message("В твоём клане нет кандидатов.", ephemeral=True)\n    v = discord.ui.View(timeout=600)\n    for i in range(0, min(len(cs), 100), 25):\n        part = cs[i:i + 25]\n        opts = [discord.SelectOption(label=n[:100], value=str(u), description=((p or "").replace("\\n", " ")[:100] or None)) for u, n, p in part]\n        v.add_item(VoteSelect(k, opts, f"{i + 1}–{i + len(part)}" if len(cs) > 25 else ""))\n    con = _edb(); cur = con.execute("select cand from votes where user=?", (it.user.id,)).fetchone(); con.close()\n    note = ""\n    if cur:\n        nm = next((n for u, n, p in cs if u == cur[0]), None)\n        if nm: note = f"\\nСейчас твой голос за **{nm}**."\n    await it.response.send_message("Выбери, кто поведёт клан. Результаты будут скрыты до конца голосования." + note,\n                                   view=v, ephemeral=True)\n\n\ndef _one_btn(a, label, emoji, style, disabled=False):\n    v = discord.ui.View(timeout=None)\n    v.add_item(ClashBtn(a, label=label, emoji=emoji, style=style, disabled=disabled))\n    return v\n\n\nasync def _set_chat(client, c, allow):\n    for k, cl in c["clans"].items():\n        ch = client.get_channel(int(cl["channel"])); g = ch.guild if ch else None\n        role = g.get_role(int(cl["role"])) if g else None\n        if not role: continue\n        ow = ch.overwrites_for(role); ow.send_messages = allow\n        try:\n            await ch.set_permissions(role, overwrite=ow, reason="Vertex Clash: выборы")\n        except Exception:\n            log.exception("clash set_chat")\n\n\ndef results(clan):\n    con = _edb()\n    rows = con.execute("select c.user, c.nick, count(v.user) n from cand c left join votes v on v.cand=c.user and v.clan=c.clan "\n                       "where c.clan=? group by c.user order by n desc, c.ts", (clan,)).fetchall()\n    total = con.execute("select count(*) from votes where clan=?", (clan,)).fetchone()[0]\n    con.close(); return rows, total\n\n\nasync def _step(client, c, ph):\n    e = c["election"]; chans = {k: client.get_channel(int(cl["channel"])) for k, cl in c["clans"].items()}\n    ping = lambda k: f"<@&{c[\'clans\'][k][\'role\']}>"\n    if ph == "nominate":\n        await _set_chat(client, c, False)\n        for k, ch in chans.items():\n            m = await ch.send(content=ping(k), allowed_mentions=discord.AllowedMentions(roles=True, users=True, everyone=False), embed=discord.Embed(\n                title="Выборы лидера: приём заявок", color=c["clans"][k].get("color", 0x8E44FF),\n                description=f"Чат закрыт до {_msk(e[\'nom_to\'])} МСК. Хочешь вести клан? Жми **«Выдвинуться»**, "\n                            "укажи ник и расскажи, как поведёшь клан на стреле. Карточка появится здесь.\\n\\n"\n                            f"Заявки принимаются до **{_msk(e[\'nom_to\'])} МСК**."),\n                view=_one_btn("nom", "Выдвинуться", "🗳", discord.ButtonStyle.success))\n            e.setdefault("nom_msgs", {})[k] = m.id\n    elif ph == "chat":\n        for k, ch in chans.items():\n            try:\n                await ch.get_partial_message(e["nom_msgs"][k]).edit(\n                    view=_one_btn("nom", "Приём заявок закрыт", "🗳", discord.ButtonStyle.secondary, True))\n            except Exception:\n                pass\n        await _set_chat(client, c, True)\n        for k, ch in chans.items():\n            n = len(candidates(k))\n            await ch.send(f"{ping(k)} **Приём заявок закрыт, кандидатов: {n}.** Чат открыт до {_msk(e[\'chat_to\'])} МСК: "\n                          "задавайте вопросы кандидатам и обсуждайте. Потом начнётся голосование.", allowed_mentions=discord.AllowedMentions(roles=True, users=True, everyone=False))\n    elif ph == "vote":\n        await _set_chat(client, c, False)\n        c["open"] = False\n        for k, ch in chans.items():\n            cs = candidates(k)\n            lst = "\\n".join(f"**{i}. {n}**" for i, (u, n, p) in enumerate(cs, 1)) or "Кандидатов нет."\n            m = await ch.send(content=ping(k), allowed_mentions=discord.AllowedMentions(roles=True, users=True, everyone=False), embed=discord.Embed(\n                title="Голосование за лидера клана", color=c["clans"][k].get("color", 0x8E44FF),\n                description=f"{lst}\\n\\nЖми **«Голосовать»** и выбери кандидата. Один голос на человека, "\n                            f"его можно поменять. Результаты скрыты до **{_msk(e[\'vote_to\'])} МСК**.\\n"\n                            "Первое место — лидер, второе — заместитель."),\n                view=_one_btn("vote", "Голосовать", "🗳", discord.ButtonStyle.primary))\n            e.setdefault("vote_msgs", {})[k] = m.id\n    elif ph == "done":\n        summary = []\n        for k, ch in chans.items():\n            try:\n                await ch.get_partial_message(e["vote_msgs"][k]).edit(\n                    view=_one_btn("vote", "Голосование завершено", "🗳", discord.ButtonStyle.secondary, True))\n            except Exception:\n                pass\n            rows, total = results(k); cl = c["clans"][k]\n            lines = [f"{i}. **{n}** — {v} гол." for i, (u, n, v) in enumerate(rows, 1)]\n            lead = f"Лидер: <@{rows[0][0]}> ({rows[0][1]})" if rows else "Лидер не выбран"\n            dep = f"\\nЗаместитель: <@{rows[1][0]}> ({rows[1][1]})" if len(rows) > 1 else ""\n            tie = "\\n\\n⚠ Ничья за первое место — решение примет администрация." if len(rows) > 1 and rows[0][2] == rows[1][2] else ""\n            cl["leader"] = rows[0][0] if rows else None; cl["deputy"] = rows[1][0] if len(rows) > 1 else None\n            await ch.send(content=ping(k), allowed_mentions=discord.AllowedMentions(roles=True, users=True, everyone=False), embed=discord.Embed(title="Итоги выборов", color=cl.get("color", 0x8E44FF),\n                                              description=f"{lead}{dep}\\n\\nВсего голосов: {total}\\n" + "\\n".join(lines) + tie))\n            summary.append(f"{cl.get(\'emoji\', \'\')} **{cl[\'name\']}** — {lead}{dep}")\n        await _set_chat(client, c, True)\n        try:\n            pc = client.get_channel(int(c["panel_channel"]))\n            await pc.send(embed=discord.Embed(title="Лидеры кланов выбраны", color=0x8E44FF,\n                                              description="\\n\\n".join(summary) + "\\n\\nДо встречи на стреле!"))\n        except Exception:\n            log.exception("clash summary")\n\n\nasync def _loop(client):\n    order = ["nominate", "chat", "vote", "done"]\n    while True:\n        try:\n            c = cfg(); e = _el(c)\n            if e:\n                ph = phase(c); doneset = set(e.get("done", []))\n                for p in order:\n                    if p in doneset: continue\n                    if order.index(p) <= order.index(ph) if ph in order else False:\n                        await _step(client, c, p)\n                        e.setdefault("done", []).append(p); doneset.add(p)\n                        CFG.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")\n                        if p == "vote": await refresh_panel(client)\n                    break\n        except Exception:\n            log.exception("clash loop")\n        await asyncio.sleep(20)\n\n\ndef _listen(client, fn, event):\n    if hasattr(client, "add_listener"):\n        client.add_listener(fn, event); return\n    orig = getattr(client, event, None)\n\n    async def wrapped(*a):\n        await fn(*a)\n        if orig: await orig(*a)\n    setattr(client, event, wrapped)\n\n\ndef start_vertex_clash(client):\n    if getattr(client, "_vx_clash", False):\n        return\n    client._vx_clash = True\n    try:\n        client.add_dynamic_items(ClashBtn)\n    except Exception:\n        log.exception("clash add_dynamic_items")\n\n    async def on_ready():\n        if getattr(client, "_vx_clash_loop", None) is None:\n            client._vx_clash_loop = asyncio.ensure_future(_loop(client))\n    _listen(client, on_ready, "on_ready")\n\n'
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
            {"type": 1, "components": [b("nick", "Указать ник", 3, "🎮"), b("me", "Мой клан", 2, "🛡"), b("info", "Как это работает", 2, "📜"),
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
    elif a[0] == "election":
        import calendar
        d = a[1] if len(a) > 1 else "2026-12-18"
        t = a[2:6] if len(a) >= 6 else ["09:00", "16:00", "16:30", "22:00"]
        ts = [calendar.timegm(time.strptime(d + " " + x, "%Y-%m-%d %H:%M")) - 3 * 3600 for x in t]
        old = c.get("election", {})
        c["election"] = {"nom_from": ts[0], "nom_to": ts[1], "chat_to": ts[2], "vote_to": ts[3],
                         **{k: v for k, v in old.items() if k in ("done", "nom_msgs", "vote_msgs")}}
        save(c); print("выборы:", d, "МСК", " / ".join(t)); deploy_module()
    elif a[0] in ("nick", "remind", "teams"):
        import sqlite3
        con = sqlite3.connect(os.path.join(BASE, "vertex_clash.db"))
        try: con.execute("alter table reg add column nick text")
        except Exception: pass
        rows = con.execute("select user, clan, nick from reg order by clan, ts").fetchall(); con.close()
        btn = [{"type": 1, "components": [{"type": 2, "style": 3, "label": "Указать ник", "emoji": {"name": "🎮"},
                                            "custom_id": "vxclash:nick"}]}]
        if a[0] == "nick":
            chans = {x["id"] for x in req("GET", f"/guilds/{GUILD}/channels")}
            if c.get("admin_channel") not in chans:
                me = req("GET", "/users/@me")["id"]; HELPER = "1504526467747545178"
                ch = req("POST", f"/guilds/{GUILD}/channels", {
                    "name": "⟨📋⟩-ники-участников", "type": 0, "parent_id": c["category"],
                    "topic": "Ники Minecraft участников Vertex Clash. Только для администрации.",
                    "permission_overwrites": [ow(GUILD, 0, 0, VIEW), ow(ADMIN_ALL, 0, VIEW | HIST), ow(HELPER, 0, 0, VIEW),
                                              ow(me, 1, TALK)]}, "Vertex Clash: ники")
                c["admin_channel"] = ch["id"]; save(c); print("создан канал для админов:", ch["name"])
            deploy_module(); update_panel(c)
            for k, cl in c["clans"].items():
                req("POST", f"/channels/{cl['channel']}/messages", {
                    "content": f"<@&{cl['role']}>", "allowed_mentions": {"roles": [cl["role"]]},
                    "embeds": [{"title": "Укажи свой ник в Minecraft", "color": cl["color"],
                                "description": "Чтобы попасть на стрелу, нам нужен твой игровой ник. Нажми кнопку ниже и впиши его "
                                               "точно так же, как в Minecraft.\n\n**Без ника на арену не пустит.** "
                                               "Проверить, что ник сохранён, можно кнопкой «Мой клан» в канале турнира."}],
                    "components": btn})
            print("кнопка добавлена в панель, сообщения с пингом отправлены в оба клана")
        elif a[0] == "remind":
            for k, cl in c["clans"].items():
                miss = [u for u, kk, n in rows if kk == k and not n]
                if not miss: print(cl["name"], "— все указали"); continue
                chunk, parts = "", []
                for u in miss:
                    if len(chunk) + 25 > 1700: parts.append(chunk); chunk = ""
                    chunk += f"<@{u}> "
                parts.append(chunk)
                for i, p in enumerate(parts):
                    req("POST", f"/channels/{cl['channel']}/messages", {
                        "content": ("**Ещё не указали ник в Minecraft** — без него на стрелу не пустит:\n" if i == 0 else "") + p,
                        "allowed_mentions": {"users": miss}, "components": btn if i == len(parts) - 1 else []})
                print(cl["name"], "— напомнил", len(miss))
        else:
            con = sqlite3.connect(os.path.join(BASE, "vertex_clash.db"))
            try: cand = dict(con.execute("select user, nick from cand").fetchall())
            except Exception: cand = {}
            con.close()
            nick_by = {u: n for u, k, n in rows if n}
            leaders = []
            for k, cl in c["clans"].items():
                for role in ("leader", "deputy"):
                    u = cl.get(role)
                    if u and (nick_by.get(u) or cand.get(u)):
                        leaders.append((k, role, nick_by.get(u) or cand.get(u)))
            out = ["# Состав кланов: ник -> a или b  (a = %s, b = %s)" % (c["clans"]["a"]["name"], c["clans"]["b"]["name"]),
                   "# Собрано ботом из регистрации в Discord. После замены файла: /clash import", "members:"]
            miss = {"a": [], "b": []}; cnt = {"a": 0, "b": 0}
            for u, k, n in rows:
                if n: out.append(f"  {n}: {k}"); cnt[k] += 1
                else: miss[k].append(u)
            out.append("leaders:")
            for k, role, n in leaders:
                if role == "leader": out.append(f"  - {n}")
            txt = "\n".join(out) + "\n"
            p = os.path.join(BASE, "teams.yml"); open(p, "w", encoding="utf-8").write(txt)
            print(txt)
            na, nb = c["clans"]["a"]["name"], c["clans"]["b"]["name"]
            summary = (f"{na}: {cnt['a']} с ником, без ника {len(miss['a'])}\n{nb}: {cnt['b']} с ником, без ника {len(miss['b'])}\n"
                       + "Лидеры: " + ", ".join(f"{n} ({c['clans'][k]['name']})" for k, r, n in leaders if r == "leader"))
            print(summary)
            if c.get("admin_channel"):
                import uuid
                b = uuid.uuid4().hex
                payload = {"content": "**teams.yml для плагина VertexClash**\n" + summary +
                           "\n\nПоложить в `plugins/VertexClash/teams.yml`, затем в игре `/clash import`."}
                body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n"
                        + json.dumps(payload) + f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"teams.yml\"\r\n"
                        "Content-Type: text/plain\r\n\r\n").encode() + txt.encode() + f"\r\n--{b}--\r\n".encode()
                r = urllib.request.Request(API + f"/channels/{c['admin_channel']}/messages", method="POST", data=body,
                                           headers={"Authorization": "Bot " + TOK, "User-Agent": "VertexBot (clash, 1.0)",
                                                    "Content-Type": "multipart/form-data; boundary=" + b})
                urllib.request.urlopen(r).read(); print("файл отправлен в канал ников для админов")
    elif a[0] == "votes":
        import sqlite3
        con = sqlite3.connect(os.path.join(BASE, "vertex_clash.db"))
        for k, cl in c["clans"].items():
            print("==", cl["name"])
            try:
                for nick, n in con.execute("select c.nick, count(v.user) from cand c left join votes v on v.cand=c.user "
                                           "where c.clan=? group by c.user order by 2 desc", (k,)):
                    print(f"  {nick}: {n}")
            except Exception as ex:
                print("  нет данных", ex)
        con.close()
    else:
        print(__doc__ or "команды: clash | close | open | list | rename a|b Название")
main()
