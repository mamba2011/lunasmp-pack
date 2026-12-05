#!/bin/bash
# vx <имя> [аргументы] — скачивает ops/<имя>.py из репозитория и запускает как botdev в папке бота
set -e
n="$1"; shift || true
if [[ -z "$n" ]]; then echo "Использование: vx <скрипт> [аргументы]"; curl -fsSL "https://api.github.com/repos/mamba2011/lunasmp-pack/contents/ops" | grep -o '"name": "[a-z0-9_-]*\.py"' | sed 's/.*"\(.*\)\.py"/  \1/'; exit 0; fi
[[ "$n" =~ ^[a-z0-9_-]+$ ]] || { echo "Недопустимое имя"; exit 1; }
f=$(mktemp /tmp/vx.XXXXXX.py)
trap 'rm -f "$f"' EXIT
curl -fsSL -H 'Cache-Control: no-cache' "https://raw.githubusercontent.com/mamba2011/lunasmp-pack/main/ops/$n.py?$(date +%s)" -o "$f"
chown botdev "$f"
sudo -u botdev -H env F="$f" bash -c 'cd ~/apps/lunasmp-bot && set -a && . ./.env 2>/dev/null; set +a; exec .venv/bin/python "$F" "$@"' _ "$@"
