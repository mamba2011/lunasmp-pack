import json, os, re, subprocess, urllib.request
BASE = os.path.expanduser("~/apps/lunasmp-bot")
out = subprocess.run(["grep", "-rn", "Очистка доступна", "lunasmp", "bot.py"], cwd=BASE, capture_output=True, text=True).stdout
print("== где текст ошибки ==\n" + out)
for line in out.splitlines():
    f, n = line.split(":")[0], int(line.split(":")[1])
    src = open(os.path.join(BASE, f), encoding="utf-8").read().splitlines()
    # найти начало функции проверки
    s = n - 1
    while s > 0 and not re.match(r"\s*(async )?def ", src[s]): s -= 1
    print(f"== {f}:{s+1}-{n+3} ==")
    print("\n".join(f"{i+1}: {src[i]}" for i in range(max(0, s - 2), min(len(src), n + 3))))
cfg = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
def walk(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items(): walk(v, f"{p}.{k}" if p else k)
    elif re.search(r"(purge|clean|clear|очист|gl_admin|owner|senior|admin)", p, re.I):
        print("config", p, "=", o if not re.search("token|key|secret", p, re.I) else "***")
walk(cfg)
