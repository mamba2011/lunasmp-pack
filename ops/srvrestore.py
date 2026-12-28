# Восстановление Discord-сервера из копии srvbackup. Ничего не удаляет — только создаёт недостающее и (по желанию) чинит права.
# srvrestore                     — показать план по последней копии
# srvrestore file=backup-...json — выбрать копию
# srvrestore apply               — создать недостающие роли и каналы
#   + perms     — вернуть права (overwrites) существующим каналам и правам @everyone как в копии
#   + messages  — вернуть сохранённые сообщения в пустые инфо-каналы (через вебхук; кнопки ботов пересоздаются их скриптами)
import json, os, re, sys, time, glob, urllib.request, urllib.error
BASE = os.path.expanduser("~/apps/lunasmp-bot"); DIR = os.path.join(BASE, "backups")
GUILD = "1485717760544870484"; API = "https://discord.com/api/v10"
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
def req(method, path, body=None, auth=True):
    for _ in range(8):
        h = {"User-Agent": "VertexBot (restore, 1.0)", "Content-Type": "application/json", "X-Audit-Log-Reason": "Restore from backup"}
        if auth: h["Authorization"] = "Bot " + TOK
        r = urllib.request.Request(API + path if path.startswith("/") else path, method=method, headers=h,
                                   data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.3); continue
            raise RuntimeError(f"{method} {path}: {e.code} {e.read()[:300]}")
args = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x); flags = {x for x in sys.argv[1:] if "=" not in x}
APPLY, PERMS, MSGS = "apply" in flags, "perms" in flags, "messages" in flags
f = os.path.join(DIR, args["file"]) if "file" in args else (sorted(glob.glob(os.path.join(DIR, "backup-*.json"))) or [None])[-1]
if not f or not os.path.exists(f): sys.exit("Копий нет. Сначала: srvbackup")
B = json.load(open(f, encoding="utf-8")); print("Копия:", os.path.basename(f), "от", B["created"])
cur_roles = req("GET", f"/guilds/{GUILD}/roles"); cur_ch = req("GET", f"/guilds/{GUILD}/channels")
rmap = {GUILD: GUILD}; by_name = {r["name"]: r for r in cur_roles}
new_roles = []
for r in sorted(B["roles"], key=lambda r: r["position"]):
    if r["id"] == GUILD or (r.get("tags") or {}).get("bot_id") or r.get("managed"): continue
    if r["name"] in by_name: rmap[r["id"]] = by_name[r["name"]]["id"]
    else: new_roles.append(r)
oldch = {c["id"]: c for c in B["channels"]}
pname = lambda c, src: (src.get(c.get("parent_id")) or {}).get("name") if c.get("parent_id") else None
cur_key = {(c["type"], c["name"], pname(c, {x["id"]: x for x in cur_ch})): c for c in cur_ch}
cmap, new_ch = {}, []
for c in sorted(B["channels"], key=lambda c: (c["type"] != 4, c.get("position", 0))):
    k = (c["type"], c["name"], pname(c, oldch))
    if k in cur_key: cmap[c["id"]] = cur_key[k]["id"]
    else: new_ch.append(c)
print(f"\nРоли: создать {len(new_roles)}" + (": " + ", ".join(r["name"] for r in new_roles[:30]) if new_roles else ""))
print(f"Каналы: создать {len(new_ch)}" + (": " + ", ".join(c["name"] for c in new_ch[:40]) if new_ch else ""))
if PERMS: print("Права: будут возвращены всем существующим каналам и @everyone как в копии")
if MSGS: print(f"Сообщения: сохранены для {len(B.get('messages', {}))} инфо-каналов, вернутся туда, где сейчас пусто")
if not APPLY: print("\nПредпросмотр. Восстановить: srvrestore apply  [perms] [messages]"); sys.exit()

def mapped_ow(c):
    out = []
    for o in c.get("permission_overwrites", []):
        if o["type"] == 0:
            if o["id"] not in rmap: continue
            out.append({**o, "id": rmap[o["id"]]})
        else: out.append(o)
    return out
for r in new_roles:
    body = {k: r.get(k) for k in ("name", "permissions", "hoist", "mentionable")}
    if r.get("colors") and r["colors"].get("secondary_color") is not None: body["colors"] = r["colors"]
    else: body["color"] = r.get("color", 0)
    try: nr = req("POST", f"/guilds/{GUILD}/roles", body)
    except RuntimeError:
        body.pop("colors", None); body["color"] = r.get("color", 0); nr = req("POST", f"/guilds/{GUILD}/roles", body)
    rmap[r["id"]] = nr["id"]; print("роль создана:", r["name"]); time.sleep(0.3)
try:
    pos = [{"id": rmap[r["id"]], "position": r["position"]} for r in B["roles"] if r["id"] in rmap and r["id"] != GUILD]
    req("PATCH", f"/guilds/{GUILD}/roles", pos); print("порядок ролей восстановлен (насколько позволяет роль бота)")
except RuntimeError as e: print("порядок ролей не изменён:", str(e)[:120])
for c in new_ch:
    body = {k: c.get(k) for k in ("name", "type", "topic", "nsfw", "rate_limit_per_user", "bitrate", "user_limit", "position") if c.get(k) is not None}
    if c.get("parent_id") and c["parent_id"] in cmap: body["parent_id"] = cmap[c["parent_id"]]
    body["permission_overwrites"] = mapped_ow(c)
    if c["type"] == 15 and c.get("available_tags"): body["available_tags"] = [{"name": t["name"], "moderated": t.get("moderated", False)} for t in c["available_tags"]]
    try: nc = req("POST", f"/guilds/{GUILD}/channels", body); cmap[c["id"]] = nc["id"]; print("канал создан:", c["name"])
    except RuntimeError as e: print("не создан:", c["name"], str(e)[:150])
    time.sleep(0.4)
if PERMS:
    ev = next((r for r in B["roles"] if r["id"] == GUILD), None)
    if ev: req("PATCH", f"/guilds/{GUILD}/roles/{GUILD}", {"permissions": ev["permissions"]})
    for oid, nid in cmap.items():
        try: req("PATCH", f"/channels/{nid}", {"permission_overwrites": mapped_ow(oldch[oid])})
        except RuntimeError as e: print("права не вернул:", oldch[oid]["name"], str(e)[:100])
        time.sleep(0.25)
    print("права каналов возвращены")
if MSGS:
    for oid, ms in B.get("messages", {}).items():
        nid = cmap.get(oid)
        if not nid: continue
        if req("GET", f"/channels/{nid}/messages?limit=1"): continue
        wh = req("POST", f"/channels/{nid}/webhooks", {"name": "Vertex Restore"})
        url = f"{API}/webhooks/{wh['id']}/{wh['token']}?wait=true"
        for m in ms:
            embeds = [{k: v for k, v in e.items() if k not in ("type", "video", "provider")} for e in (m.get("embeds") or [])][:10]
            content = (m.get("content") or "") + ("\n" + "\n".join(m.get("attachments") or []) if m.get("attachments") else "")
            if not content and not embeds: continue
            try: req("POST", url, {"username": (m["author"] or "Vertex")[:80], "avatar_url": m.get("avatar"), "content": content[:2000],
                                   "embeds": embeds, "allowed_mentions": {"parse": []}}, auth=False)
            except RuntimeError as e: print("сообщение не вернул:", str(e)[:100])
            time.sleep(0.6)
        req("DELETE", f"/webhooks/{wh['id']}"); print("сообщения возвращены:", oldch[oid]["name"])
print("ГОТОВО.")
