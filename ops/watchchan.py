# Канал Discord для VertexStaffWatch: проверяет, есть ли канал 1577281058653605911; если нет — создаёт новый и печатает его ID для конфига.
import json, os, re, sys, urllib.request, urllib.error
GUILD = "1485717760544870484"; OLD = "1577281058653605911"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
TOP = ["1485727606861988000", "1561367338085912597", "1485727212920635512", "1577241757052047400"]
VIEW, SEND, HIST, EMBED, ATTACH = 1024, 2048, 65536, 16384, 32768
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
def req(method, path, body=None):
    r = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (watch, 1.0)"})
    try:
        with urllib.request.urlopen(r) as resp:
            t = resp.read(); return json.loads(t) if t else None
    except urllib.error.HTTPError as e: return {"_err": e.code}
chans = req("GET", f"/guilds/{GUILD}/channels"); roles = req("GET", f"/guilds/{GUILD}/roles")
old = next((c for c in chans if c["id"] == OLD), None)
cmd = next((r for r in roles if r["name"].lower().startswith("vertexcmd")), None)
print("Роль бота VertexCMD:", cmd["name"] if cmd else "НЕ НАЙДЕНА (бот VertexCMD не на сервере?)")
if old:
    print(f"Канал для слежки уже есть: #{old['name']} (id {OLD}). В конфиге ничего менять не нужно.")
    ch = old
else:
    print(f"Канала {OLD} больше нет (удалён). Создаю новый.")
    me = req("GET", "/users/@me")["id"]
    logs = next((c for c in chans if c["type"] == 0 and "логи-бота" in c["name"]), None)
    ow = [{"id": GUILD, "type": 0, "allow": "0", "deny": str(VIEW)}, {"id": me, "type": 1, "allow": str(VIEW | SEND | HIST | EMBED), "deny": "0"}]
    ow += [{"id": r, "type": 0, "allow": str(VIEW | HIST), "deny": str(SEND)} for r in TOP]
    if cmd: ow.append({"id": cmd["id"], "type": 0, "allow": str(VIEW | SEND | HIST | EMBED | ATTACH), "deny": "0"})
    ch = req("POST", f"/guilds/{GUILD}/channels", {"name": "⟨👁⟩-слежка-за-админами", "type": 0, "parent_id": logs.get("parent_id") if logs else None,
        "permission_overwrites": ow, "topic": "VertexStaffWatch: действия администрации в игре"})
    print(f"\nСоздан #{ch['name']}. Его ID для конфига: {ch['id']}")
    print("В plugins/VertexStaffWatch/modules/staffwatch/config.yml замени строку на:")
    print(f"discord-channel-id: '{ch['id']}'")
if cmd and "_err" not in ch:
    ow = {o["id"]: o for o in ch.get("permission_overwrites", [])}
    if cmd["id"] not in ow or not int(ow[cmd["id"]]["allow"]) & SEND:
        req("PUT", f"/channels/{ch['id']}/permissions/{cmd['id']}", {"type": 0, "allow": str(VIEW | SEND | HIST | EMBED | ATTACH), "deny": "0"})
        print("Боту VertexCMD выдано право писать в этот канал.")
