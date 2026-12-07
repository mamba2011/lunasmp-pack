# Сокращает канал «обучение»: убирает 10 длинных частей гайда по проверке (сообщения нашего бота)
# и ставит одну короткую памятку. PDF с полной инструкцией остаётся. Без аргументов — предпросмотр, с apply — выполнить.
import json, os, re, sys, time, urllib.request, urllib.error
GUILD = "1485717760544870484"; BASE = os.path.expanduser("~/apps/lunasmp-bot"); API = "https://discord.com/api/v10"
APPLY = len(sys.argv) > 1 and sys.argv[1] == "apply"
TITLE = "Проверка на читы — коротко"
DESC = """**1. Повод.** Жалоба с видео или скриншотом, или ты сам видел странное поведение.
**2. Начало.** Заморозь игрока (/staff + Blaze Rod), напиши шаблон и дай 5 минут, чтобы зайти в голосовой канал и включить демонстрацию **всего экрана**.
**3. Запись.** Записывай всю проверку и храни запись 72 часа.
**4. Игрок всё делает сам** по твоей просьбе. Ты ничего не открываешь и не удаляешь на его компьютере.
**5. Windows.** Сканер или Atlas, процессы и командная строка javaw (-javaagent), папки mods и versions, поиск Everything, недавние файлы, корзина.
**6. macOS.** Мониторинг системы, папки .minecraft и «Загрузки», поиск Spotlight.
**7. Одна находка — повод спросить, а не бан.** Нужен второй источник: лог, запущенный процесс, сканер или признание.
**8. Итог.** ЧИСТ / НЕЯСНО / ЧИТЫ — 7 суток (признание 5) / ХРАНЕНИЕ — 3 (признание 1) / ОТКАЗ — 7.
**9. Наказание** оформи в логах наказаний и приложи 2 скриншота за 12 часов.
**10. Не уверен — ставь НЕЯСНО** и спроси куратора или личного ИИ-помощника.

Подробная инструкция с примерами — в PDF, закреплённом в этом канале."""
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
        headers={"Authorization": "Bot " + T, "Content-Type": "application/json", "User-Agent": "VertexBot (short, 1.0)"})
    for a in range(6):
        try:
            with urllib.request.urlopen(r) as resp:
                t = resp.read(); time.sleep(0.6); return json.loads(t) if t else {}
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(json.loads(e.read()).get("retry_after", 2)) + 0.5); continue
            print("  ошибка", e.code, e.read()[:150]); return None
me = req("GET", "/users/@me")["id"]
ch = next((c for c in req("GET", f"/guilds/{GUILD}/channels") if c["type"] == 0 and "обучение" in c["name"] and "обзвон" not in c["name"]), None)
if not ch: sys.exit("Канал «обучение» не найден")
msgs = req("GET", f"/channels/{ch['id']}/messages?limit=100") or []
long_parts = [m for m in msgs if m["author"]["id"] == me and m.get("embeds") and (m["embeds"][0].get("title") or "").startswith("Проверка на читы. Часть")]
short = next((m for m in msgs if m["author"]["id"] == me and m.get("embeds") and m["embeds"][0].get("title") == TITLE), None)
print(f"Канал: {ch['name']}. Длинных частей гайда: {len(long_parts)}. Короткая памятка уже есть: {'да' if short else 'нет'}")
for m in long_parts: print("  удалить:", m["embeds"][0]["title"])
print("  подпись PDF: «Полная инструкция «Проверка на читы» — все шаги с примерами…»")
if not APPLY: sys.exit("\nЭто предпросмотр. Чтобы выполнить, запусти с аргументом apply. PDF и другие сообщения не трогаются.")
for m in long_parts: req("DELETE", f"/channels/{ch['id']}/messages/{m['id']}")
emb = {"title": TITLE, "description": DESC, "color": 0x7B5CFF}
if short: req("PATCH", f"/channels/{ch['id']}/messages/{short['id']}", {"embeds": [emb]})
else:
    m = req("POST", f"/channels/{ch['id']}/messages", {"embeds": [emb]})
    if m: req("PUT", f"/channels/{ch['id']}/pins/{m['id']}")
PDF_TEXT = "**Полная инструкция «Проверка на читы»** — все шаги с примерами для Windows и macOS в одном PDF. Скачай и держи под рукой на проверках."
pdf = next((m for m in msgs if m["author"]["id"] == me and any(a.get("filename", "").endswith(".pdf") for a in m.get("attachments", []))), None)
if pdf and pdf.get("content") != PDF_TEXT:
    req("PATCH", f"/channels/{ch['id']}/messages/{pdf['id']}", {"content": PDF_TEXT}); print("Подпись PDF изменена на «Полная инструкция».")
print("Готово: длинный гайд убран, короткая памятка опубликована и закреплена.")
