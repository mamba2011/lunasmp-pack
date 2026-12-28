# Адвент: показать, как он подключён и почему возвращается (только чтение).
import os, re
PKG = os.path.expanduser("~/apps/lunasmp-bot/lunasmp")
def show(fn, pat, ctx):
    L = open(os.path.join(PKG, fn), encoding="utf-8", errors="ignore").read().splitlines()
    print(f"== {fn} ==")
    seen = set()
    for i, l in enumerate(L):
        if re.search(pat, l, re.I):
            for j in range(max(0, i - ctx), min(len(L), i + ctx + 1)):
                if j not in seen: print(f"{j+1:5}: {L[j][:160]}"); seen.add(j)
            print("  ...")
show("bot.py", r"advent|адвент", 2)
show("advent.py", r"create_category|create_text_channel|create_thread|async def on_ready|setup_hook|def register_advent|tasks\.loop|\.start\(\)|category_id|channel_id", 1)
show("advent_extra.py", r"^def |^async def |import|register|advent", 0)
