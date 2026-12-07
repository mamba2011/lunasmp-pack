#!/bin/bash
# Разовая настройка VPS под ЗАКРЫТЫЙ репозиторий: ключ только для чтения + команда vx, которая берёт скрипты через этот ключ.
set -e
mkdir -p /root/.ssh && chmod 700 /root/.ssh
[ -f /root/.ssh/vx_deploy ] || ssh-keygen -q -t ed25519 -N "" -f /root/.ssh/vx_deploy -C vx-deploy-vertex
grep -q "^github.com" /root/.ssh/known_hosts 2>/dev/null || ssh-keyscan -t ed25519 github.com >> /root/.ssh/known_hosts 2>/dev/null
cat > /usr/local/bin/vx <<'VX'
#!/bin/bash
# vx <скрипт> [аргументы] — берёт ops/<скрипт>.py из закрытого репозитория и запускает как botdev в папке бота
set -e
R=/opt/vx-repo
export GIT_SSH_COMMAND="ssh -i /root/.ssh/vx_deploy -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes"
if [ ! -d "$R/.git" ]; then git clone -q --depth 1 git@github.com:mamba2011/lunasmp-pack.git "$R"
else git -C "$R" fetch -q --depth 1 origin main && git -C "$R" reset -q --hard origin/main; fi
n="$1"; shift || true
if [[ -z "$n" ]]; then echo "Скрипты:"; for x in "$R"/ops/*.py; do b=$(basename "$x" .py); echo "  $b"; done; exit 0; fi
[[ "$n" =~ ^[a-z0-9_-]+$ ]] || { echo "Недопустимое имя"; exit 1; }
[ -f "$R/ops/$n.py" ] || { echo "Нет такого скрипта: $n"; exit 1; }
f=$(mktemp /tmp/vx.XXXXXX.py); trap 'rm -f "$f"' EXIT
cp "$R/ops/$n.py" "$f"; chown botdev "$f"
sudo -u botdev -H env F="$f" bash -c 'cd ~/apps/lunasmp-bot && set -a && . ./.env 2>/dev/null; set +a; exec .venv/bin/python "$F" "$@"' _ "$@"
VX
chmod 755 /usr/local/bin/vx
echo
echo "Готово. Пришли Claude эту строку (это открытый ключ, он безопасен):"
cat /root/.ssh/vx_deploy.pub
