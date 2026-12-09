# Создаёт канал changelog (если его нет) наверху сервера и публикует новый changelog с @everyone. Аргумент quiet — без пинга.
import json, os, re, sys, urllib.request
GUILD = "1485717760544870484"
BASE = os.path.expanduser("~/apps/lunasmp-bot")
API = "https://discord.com/api/v10"
NAME = "⟨🔧⟩-changelog"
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
    r = urllib.request.Request(API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (cl3, 1.0)"})
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
cfg = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
senior = [str(x) for x in cfg.get("staff_watch", {}).get("senior_role_ids", [])]
VIEW, SEND, HIST, EMBED, ATTACH, MANAGE, MENTION, REACT = 1024, 2048, 65536, 16384, 32768, 8192, 131072, 64
THREADS = 34359738368 | 68719476736 | 274877906944
FULL = VIEW | SEND | HIST | EMBED | ATTACH | MANAGE | MENTION | REACT | THREADS
me = req("GET", "/users/@me")["id"]
ow = [{"id": GUILD, "type": 0, "allow": str(VIEW | HIST | REACT), "deny": str(SEND | THREADS)},
      {"id": me, "type": 1, "allow": str(FULL), "deny": "0"}]
ow += [{"id": r, "type": 0, "allow": str(FULL), "deny": "0"} for r in senior]
chans = req("GET", f"/guilds/{GUILD}/channels")
ex = [c for c in chans if c["type"] in (0, 5) and ("обновлен" in c["name"].lower() or "changelog" in c["name"].lower())]
body = {"name": NAME, "permission_overwrites": ow, "parent_id": None,
        "topic": "Технические изменения и исправления сервера Vertex SMP"}
if ex:
    c = req("PATCH", f"/channels/{ex[0]['id']}", body); act = "UPDATED"
else:
    c = req("POST", f"/guilds/{GUILD}/channels", dict(body, type=0)); act = "CREATED"
top = sorted([x for x in req("GET", f"/guilds/{GUILD}/channels")
              if not x.get("parent_id") and x["type"] in (0, 5, 15) and x["id"] != c["id"]], key=lambda x: x["position"])
pos = [{"id": c["id"], "position": 0}] + [{"id": x["id"], "position": i + 1} for i, x in enumerate(top)]
try:
    req("PATCH", f"/guilds/{GUILD}/channels", pos)
except Exception as e:
    print("position not set:", e)
print(act, c["name"], c["id"])
TEXT = """## Changelog — Vertex SMP™

**Мини-карты больше не работают**
На сервере установлена защита VertexMapGuard. Мини-карты и карты мира теперь запрещены правилом 5.6.
- Xaero's Minimap и VoxelMap отключаются сервером автоматически: с ними можно зайти, но карта показываться не будет.
- С Xaero's World Map, JourneyMap, MapFrontiers и картой FTB Chunks сервер не пустит. Удалите мод и зайдите снова.
- Встроенная мини-карта Lunar Client тоже отключается.
- Попытка обойти блокировку (переименовать мод, изменить файлы) — бан на 3 суток.

**Правила (редакция от 09.12.2026)**
- Новый раздел о новичках: запрещено убивать игроков под защитой в обход неё (лавой, ловушками, падением, руками других игроков) и обманом выманивать у новичков вещи
- Обновлён список запрещённых и разрешённых модов
- Наказание можно обжаловать в течение 72 часов, записи проверок на читы хранятся 72 часа

**Сайт и вики**
- Вся информация о сервере теперь на vertex-smp.ru: правила игры и Discord, команды, моды, ответы на частые вопросы
- На форуме сайта появились разделы для жалоб, апелляций, багов и идей

**Telegram**
- Открыт официальный канал Vertex SMP: новости, обновления и розыгрыши. Пригодится, если у вас не открывается Discord: https://t.me/Vertex_SMP

**Администрация**
- Набран новый состав, новые модераторы проходят обучение в Академии
- Действия администрации в игре теперь записываются, раз в неделю готовится отчёт по их работе
- Тикеты видит только администрация, которая ими занимается

**Discord**
- Новые эмодзи и стикеры с маскотом сервера Вертиком
- Название и логотип Vertex SMP™ закреплены за проектом

@everyone"""
assert len(TEXT) < 2000, len(TEXT)
QUIET = "quiet" in sys.argv
if QUIET: TEXT = TEXT.replace("@everyone", "").rstrip()
m = req("POST", f"/channels/{c['id']}/messages", {"content": TEXT, "allowed_mentions": {"parse": [] if QUIET else ["everyone"]}})
print("POSTED changelog message", m["id"])
