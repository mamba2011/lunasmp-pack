#!/bin/bash
# Подключение Claude к Discord Vertex (только чтение). Запуск от root. Токен вводится здесь же и никуда не отправляется, кроме Discord.
#   reader.sh          поставить или обновить
#   reader.sh link     показать ссылку для Claude
#   reader.sh newlink  сменить ссылку, старая перестанет работать
#   reader.sh off      выключить и закрыть доступ
main() {
trap 'echo "ОШИБКА на строке $LINENO: $BASH_COMMAND" | sed -E "s/[0-9a-f]{64}/КЛЮЧ/g"' ERR
set -euo pipefail
ENVF=/etc/vertex-reader.env; DIR=/opt/vertex-reader; HOSTF=$DIR/host; CF=$DIR/Caddyfile; TLS=vertex-reader-tls; SHARED=$DIR/shared
say(){ echo "$*"; }; die(){ echo "ОШИБКА: $*"; exit 1; }
[ "$(id -u)" = 0 ] || die "нужен root"
link(){ [ -s "$HOSTF" ] || die "установка ещё не закончена, ссылки нет. Запусти команду без link"; . "$ENVF"; echo; echo "ССЫЛКА ДЛЯ CLAUDE (это ключ, никому не показывай и в чат не присылай):"; echo "https://$(cat $HOSTF)/$READER_SECRET/mcp"; echo; }
case "${1:-}" in
  link) link; exit;;
  off) [ ! -s "$SHARED" ] || { . "$SHARED"; sed -i "\#^import $CFG_DIR/vertex-reader.caddy\$#d" "$CFG"; rm -f "$CFG_DIR/vertex-reader.caddy" "$SHARED"; systemctl reload "$UNIT"; }
       systemctl disable --now $TLS vertex-reader 2>/dev/null || true; rm -f "$CF" "$ENVF" "$HOSTF"; say "ГОТОВО: выключено, ссылка и токен удалены"; exit;;
  newlink) sed -i "s/^READER_SECRET=.*/READER_SECRET=$(openssl rand -hex 32)/" "$ENVF"; systemctl restart vertex-reader; say "Ключ сменён"; link; say "Замени ссылку в подключении Claude"; exit;;
esac
id botdev >/dev/null 2>&1 || die "нет пользователя botdev"
IP=$(ip -4 route get 1.1.1.1 | sed -n 's/.* src \([0-9.]*\).*/\1/p'); [ -n "$IP" ] || die "не узнал внешний адрес сервера"
# нужен только порт 443 на внешнем адресе; порт 80 и внутренний адрес Tailscale не трогаем
systemctl stop $TLS 2>/dev/null || true
busy=$(ss -ltnpH '( sport = :443 )' | awk -v ip="$IP" '$4=="0.0.0.0:443"||$4=="*:443"||$4=="[::]:443"||$4==ip":443"' || true)
PID=""
if [ -n "$busy" ]; then
  PID=$(echo "$busy" | sed -n 's/.*"caddy",pid=\([0-9]*\).*/\1/p' | head -1)
  [ -n "$PID" ] || { echo "$busy"; die "внешний порт 443 занят другой программой. Ничего не изменил, пришли это Claude"; }
fi
mkdir -p $DIR
curl -fsSL -H 'Accept: application/vnd.github.raw+json' "https://api.github.com/repos/mamba2011/lunasmp-pack/contents/ops/reader_server.py?ref=main" -o $DIR/new.py || curl -fsSL "https://raw.githubusercontent.com/mamba2011/lunasmp-pack/main/ops/reader_server.py" -o $DIR/new.py
python3 -c "import ast,sys; ast.parse(open('$DIR/new.py').read())" || die "файл скачался с ошибкой"
mv $DIR/new.py $DIR/server.py
if [ ! -f "$ENVF" ]; then
  say "Открой Discord Developer Portal, бот Vertex Reader, вкладка Bot, Reset Token, Copy."
  say "Вставь токен сюда (правая кнопка мыши) и нажми Enter. На экране он не появится."
  read -rs TOK < /dev/tty; TOK=$(printf %s "$TOK" | tr -d '[:space:]"'); echo
  TOK="$TOK" python3 - <<'PY' || exit 1
import json, os, re, sys, urllib.request
t = os.environ["TOK"]
if not re.fullmatch(r"[\w-]{20,}\.[\w-]{5,}\.[\w-]{20,}", t): sys.exit("ОШИБКА: это не похоже на токен, внутри должны быть две точки. Запусти ещё раз")
def g(p): return json.load(urllib.request.urlopen(urllib.request.Request("https://discord.com/api/v10" + p, headers={"Authorization": "Bot " + t, "User-Agent": "DiscordBot (https://vertex-smp.ru, 1.0)"}), timeout=20))
try: me = g("/users/@me"); app = g("/applications/@me"); gs = g("/users/@me/guilds")
except Exception as e: sys.exit(f"ОШИБКА: Discord не принял токен ({e}). Нажми Reset Token и попробуй снова")
print("Бот:", me["username"]); f = app.get("flags", 0)
if re.search("SMP|CMD", me["username"], re.I): sys.exit("ОШИБКА: это токен другого вашего бота, нужен новый, Vertex Reader")
if not f & 0xC0000: sys.exit("ОШИБКА: включи Message Content Intent на странице Bot, нажми Save Changes и запусти ещё раз")
if not f & 0xC000: sys.exit("ОШИБКА: включи Server Members Intent на странице Bot, нажми Save Changes и запусти ещё раз")
v = next((x for x in gs if x["id"] == "1485717760544870484"), None)
if not v: sys.exit("ОШИБКА: бот ещё не добавлен на сервер Vertex. Открой ссылку из OAuth2, URL Generator")
if int(v["permissions"]) & 8: sys.exit("ОШИБКА: у бота право Administrator, а ему нужен только просмотр. Убери это право у его роли и запусти ещё раз")
PY
  umask 077; printf 'READER_TOKEN=%s\nREADER_SECRET=%s\n' "$TOK" "$(openssl rand -hex 32)" > "$ENVF"; chmod 600 "$ENVF"; umask 022; unset TOK
fi
# установка ещё ни разу не закончилась: выпускаем свежий ключ, старый мог попасть в переписку
[ -s "$HOSTF" ] || { sed -i "s/^READER_SECRET=.*/READER_SECRET=$(openssl rand -hex 32)/" "$ENVF"; say "Токен уже сохранён, ключ обновлён"; }
cat > /etc/systemd/system/vertex-reader.service <<UNIT
[Unit]
Description=Vertex Reader (read-only Discord for Claude)
After=network-online.target
[Service]
User=botdev
EnvironmentFile=$ENVF
Environment=BOT_DIR=/home/botdev/apps/lunasmp-bot
ExecStart=/usr/bin/python3 $DIR/server.py
Restart=always
RestartSec=3
NoNewPrivileges=true
ProtectSystem=strict
PrivateTmp=true
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload; systemctl enable -q vertex-reader; systemctl restart vertex-reader; sleep 2
curl -fsS http://127.0.0.1:8791/health >/dev/null || { journalctl -u vertex-reader -n 15 --no-pager; die "сервер чтения не запустился"; }
say "Открываю боту закрытые каналы (кроме консоли), это может занять пару минут..."
( set -a; . "$ENVF"; BOT_DIR=/home/botdev/apps/lunasmp-bot; set +a; python3 $DIR/server.py sync )
shared_codes() { for h in $("$CADDY" adapt --config "$1" --adapter caddyfile 2>/dev/null | python3 -c '
import json, sys
def w(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k == "host" and isinstance(v, list): [print(h) for h in v if "*" not in h]
            else: w(v)
    elif isinstance(x, list): [w(v) for v in x]
w(json.load(sys.stdin).get("apps", {}).get("http", {}))' | sort -u); do echo "$h $(curl -sk -o /dev/null -m 8 -w '%{http_code}' "https://$h/" || true)"; done; }
if [ -n "$PID" ]; then
  CADDY=$(readlink -f /proc/$PID/exe); UNIT=$(ps -o unit= -p "$PID" | tr -d ' ')
  CFG=$(tr '\0' '\n' < /proc/$PID/cmdline | sed -n -e 's/^--config=//p' -e '/^--config$/{n;p}' | head -1); CFG=${CFG:-/etc/caddy/Caddyfile}; CFG_DIR=$(dirname "$CFG"); INC="$CFG_DIR/vertex-reader.caddy"
  [ -f "$CFG" ] && [ -x "$CADDY" ] && [[ "$UNIT" == *.service && "$UNIT" != docker* && "$UNIT" != containerd* ]] || die "не понял, как запущен твой Caddy ($UNIT, $CFG). Ничего не изменил, пришли это Claude"
  "$CADDY" validate --config "$CFG" --adapter caddyfile >/dev/null 2>&1 || die "настройки твоего Caddy не читаются как Caddyfile. Ничего не изменил, пришли это Claude"
  say "Добавляю запись в твой Caddy ($CFG), остальное в нём не меняю..."
  BAK="$CFG.before-reader"; cp -p "$CFG" "$BAK"; sed -i "\#^import $INC\$#d" "$BAK"; BEFORE=$(shared_codes "$BAK")
  undo() { cp -p "$BAK" "$CFG"; rm -f "$INC"; systemctl reload "$UNIT"; }
  OK=""
  for H in "${IP//./-}.sslip.io" "$(hostname -s).contaboserver.net" "${IP//./-}.nip.io"; do
    [ "$(getent ahostsv4 "$H" | awk 'NR==1{print $1}')" = "$IP" ] || continue
    printf '%s {\n\tbind %s\n\ttls {\n\t\tissuer acme {\n\t\t\tdisable_http_challenge\n\t\t}\n\t}\n\treverse_proxy 127.0.0.1:8791\n}\n' "$H" "$IP" > "$INC"; chmod 644 "$INC"
    cp -p "$BAK" "$CFG"; printf '\nimport %s\n' "$INC" >> "$CFG"
    "$CADDY" validate --config "$CFG" --adapter caddyfile >/dev/null 2>&1 || { cp -p "$BAK" "$CFG"; rm -f "$INC"; continue; }
    systemctl reload "$UNIT" || { undo; die "Caddy не перечитал настройки, вернул как было"; }
    say "Получаю сертификат для $H..."
    for _ in $(seq 25); do sleep 3; curl -fsS -m 5 "https://$H/health" >/dev/null 2>&1 && { OK=$H; break; }; done
    [ -n "$OK" ] && break
  done
  [ -n "$OK" ] || { journalctl -u "$UNIT" -n 80 --no-pager | grep -iE "error|limit" | tail -6 | cut -c1-400 || true; undo; die "адрес не заработал, настройки твоего Caddy вернул как было. Пришли это Claude"; }
  AFTER=$(shared_codes "$BAK")
  [ "$BEFORE" = "$AFTER" ] || { undo; echo "было:"; echo "$BEFORE"; echo "стало:"; echo "$AFTER"; die "твои сайты стали отвечать иначе, вернул всё как было. Пришли это Claude"; }
  say "Твои адреса в Caddy отвечают как раньше:"; echo "$AFTER" | sed 's/^/  /'
  printf 'CFG=%q\nCFG_DIR=%q\nUNIT=%q\n' "$CFG" "$CFG_DIR" "$UNIT" > "$SHARED"
else
if ! command -v caddy >/dev/null; then say "Ставлю Caddy (безопасный адрес https)..."; export DEBIAN_FRONTEND=noninteractive
  HAD=; [ -e /usr/sbin/policy-rc.d ] && HAD=1 || { printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d; chmod +x /usr/sbin/policy-rc.d; trap 'rm -f /usr/sbin/policy-rc.d' EXIT; }   # не запускать Caddy со стандартными настройками: он занял бы порт 80
  apt-get update -qq </dev/null || true; apt-get install -y -qq caddy >/dev/null 2>&1 </dev/null || {
    apt-get install -y -qq debian-keyring debian-archive-keyring apt-transport-https gnupg >/dev/null 2>&1 </dev/null || true
    curl -fsSL https://dl.cloudsmith.io/public/caddy/stable/gpg.key | gpg --batch --yes --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
    curl -fsSL https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt > /etc/apt/sources.list.d/caddy-stable.list
    apt-get update -qq </dev/null; apt-get install -y -qq caddy >/dev/null </dev/null || die "не поставился Caddy"; }
  [ -n "$HAD" ] || rm -f /usr/sbin/policy-rc.d; fi
CADDY=$(command -v caddy)
cat > /etc/systemd/system/$TLS.service <<UNIT
[Unit]
Description=Vertex Reader HTTPS (own Caddy, separate from system one)
After=network-online.target vertex-reader.service
[Service]
User=botdev
StateDirectory=vertex-reader
Environment=HOME=/var/lib/vertex-reader
ExecStart=$CADDY run --config $CF --adapter caddyfile
AmbientCapabilities=CAP_NET_BIND_SERVICE
Restart=always
RestartSec=5
NoNewPrivileges=true
ProtectSystem=strict
PrivateTmp=true
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
if command -v ufw >/dev/null && ufw status | grep -q "Status: active"; then ufw allow 443/tcp >/dev/null; fi
OK=""
for H in "$(hostname -s).contaboserver.net" "${IP//./-}.sslip.io" "${IP//./-}.nip.io"; do
  [ "$(getent ahostsv4 "$H" | awk 'NR==1{print $1}')" = "$IP" ] || continue
  cat > "$CF" <<CFG
{
	admin off
	auto_https disable_redirects
	storage file_system /var/lib/vertex-reader/caddy
	servers {
		protocols h1 h2
	}
}
$H {
	bind $IP
	tls {
		issuer acme {
			disable_http_challenge
		}
	}
	reverse_proxy 127.0.0.1:8791
}
CFG
  OUT=$("$CADDY" validate --config "$CF" --adapter caddyfile 2>&1) || { echo "$OUT" | tail -3; die "Caddy не принял настройки"; }
  systemctl enable -q $TLS; systemctl restart $TLS; say "Получаю сертификат для $H..."
  for _ in $(seq 20); do sleep 3; curl -fsS -m 5 "https://$H/health" >/dev/null 2>&1 && { OK=$H; break; }; done
  [ -n "$OK" ] && break
done
[ -n "$OK" ] || { journalctl -u $TLS -n 60 --no-pager | grep -iE "error|limit|bind" | tail -6 | cut -c1-400 || true; die "сертификат не выдали, пришли это Claude"; }
fi
echo "$OK" > $HOSTF; say "ГОТОВО: чтение Discord работает"; link
}
main "$@"
