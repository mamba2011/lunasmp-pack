# Только чтение: на сервере ли бот, ссылка, чтобы пригласить его обратно, и каких наших каналов не хватает.
import json, os, re, sys, urllib.request, urllib.error
GUILD = "1485717760544870484"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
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
T = token()
def req(path):
    r = urllib.request.Request(API + path, headers={"Authorization": "Bot " + T, "User-Agent": "VertexBot (chk, 1.0)"})
    try:
        with urllib.request.urlopen(r) as resp: return json.loads(resp.read())
    except urllib.error.HTTPError as e: return {"_err": e.code}
me = req("/users/@me")
if "_err" in me: sys.exit(f"Токен бота не работает (ошибка {me['_err']}). Бот удалён в Developer Portal или токен сброшен.")
print(f"Бот: {me['username']} (id {me['id']})")
invite = f"https://discord.com/oauth2/authorize?client_id={me['id']}&scope=bot%20applications.commands&permissions=8&guild_id={GUILD}&disable_guild_select=true"
g = req(f"/guilds/{GUILD}")
if "_err" in g:
    print("\nБОТА НЕТ НА СЕРВЕРЕ. Пригласи его обратно по ссылке (открыть владельцу сервера):\n" + invite); sys.exit()
print("Бот на сервере.")
chans = req(f"/guilds/{GUILD}/channels")
ids = {c["id"] for c in chans}; names = " ".join(c["name"] for c in chans)
need_ids = {"1493002900954419276": "правила", "1504506223243038883": "объявления (публичные)", "1504538935987011807": "подать-заявку",
            "1577076307009863782": "логи-бота", "1577710170585174136": "еженедельный отчёт", "1505325216384155749": "логи-наказаний (форум)"}
need_names = {"на-проверку": "очередь проверок (vx checks)", "варн": "варны (vx warns)", "ии-помощник": "ИИ-помощник (vx staffai)",
              "changelog": "changelog (vx changelog)", "новости-академии": "Академия (vx academy + academyfill)", "инструктаж": "инструктаж"}
print("\nНе хватает каналов:")
miss = [f"  {v} (id {k})" for k, v in need_ids.items() if k not in ids] + [f"  {v}" for k, v in need_names.items() if k not in names]
print("\n".join(miss) or "  все на месте")
print("\nСсылка-приглашение бота на всякий случай:\n" + invite)
