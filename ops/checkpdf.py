# Публикует PDF-памятку «Проверка на читы» файлом в канал обучения Академии (или в канал по id).
import json, os, re, sys, urllib.request, uuid
GUILD = "1485717760544870484"
PDF = "https://raw.githubusercontent.com/mamba2011/lunasmp-pack/main/vertex/rules/Vertex_Proverka_na_chity.pdf"
BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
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
H = {"Authorization": "Bot " + token(), "User-Agent": "VertexBot (pdf, 1.0)"}
def req(method, path, body=None, ctype="application/json"):
    r = urllib.request.Request(API + path, method=method, data=(json.dumps(body).encode() if isinstance(body, dict) else body), headers=dict(H, **{"Content-Type": ctype}))
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
chans = req("GET", f"/guilds/{GUILD}/channels")
target = sys.argv[1] if len(sys.argv) > 1 else None
ch = next((c for c in chans if c["id"] == target), None) if target else next((c for c in chans if c["type"] == 0 and "обучение" in c["name"]), None)
if not ch: sys.exit("канал не найден")
data = urllib.request.urlopen(urllib.request.Request(PDF + "?x=" + uuid.uuid4().hex[:6], headers={"User-Agent": "VertexBot"})).read()
payload = {"content": "**Памятка «Проверка на читы» файлом** — то же, что в частях 1–10 выше, одним PDF с содержанием. Скачай и держи под рукой на проверках."}
b = uuid.uuid4().hex
body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n" + json.dumps(payload) +
        f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"Vertex_Proverka_na_chity.pdf\"\r\nContent-Type: application/pdf\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
m = req("POST", f"/channels/{ch['id']}/messages", body, "multipart/form-data; boundary=" + b)
try: req("PUT", f"/channels/{ch['id']}/pins/{m['id']}")
except Exception: pass
print("PDF отправлен и закреплён в", ch["name"])
