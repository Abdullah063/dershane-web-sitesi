#!/usr/bin/env bash
# Manual installer for the user's verified Ubuntu/systemd/aaPanel Nginx server.
set -euo pipefail

BILLBOARD_REPO="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
BILLBOARD_RUNTIME=/srv/kuantum
BILLBOARD_DATA=/var/lib/kuantum-billboard
BILLBOARD_ENV=/etc/kuantum-billboard.env
BILLBOARD_VHOST=/www/server/panel/vhost/nginx/kuantumsayisalakademi.com.conf
BILLBOARD_NGINX=/www/server/nginx/sbin/nginx
BILLBOARD_NGINX_CONF=/www/server/nginx/conf/nginx.conf

if [[ "$EUID" -ne 0 ]]; then
    printf 'Bu komutu sunucudaki root terminalinde çalıştırın.\n' >&2
    exit 1
fi
if [[ ! -f "$BILLBOARD_VHOST" || ! -x "$BILLBOARD_NGINX" || ! -d /run/systemd/system ]]; then
    printf 'Beklenen systemd/aaPanel Nginx ortamı bulunamadı; ayarlar değiştirilmedi.\n' >&2
    exit 1
fi
if [[ -d "$BILLBOARD_RUNTIME" && -n "$(ls -A "$BILLBOARD_RUNTIME")" && ! -f "$BILLBOARD_RUNTIME/server/billboard/app.py" ]]; then
    printf '/srv/kuantum başka içerik barındırıyor; üzerine yazılmadı.\n' >&2
    exit 1
fi
exec 9>/run/lock/kuantum-billboard-install.lock
flock -n 9 || { printf 'Başka bir Kuantum kurulumu devam ediyor.\n' >&2; exit 1; }
trap 'printf "Kurulum bu adımda durdu (satır %s). Çıktıyı paylaşın; mevcut site dosyaları silinmedi.\n" "$LINENO" >&2' ERR
"$BILLBOARD_NGINX" -t -c "$BILLBOARD_NGINX_CONF"
python3 -c 'import sys; assert sys.version_info >= (3, 9), "Python 3.9 veya üzeri gerekli"'
if ! systemctl is-active --quiet kuantum-billboard.service; then
    python3 - <<'PY'
import socket
with socket.socket() as listener:
    try:
        listener.bind(('127.0.0.1', 8090))
    except OSError as error:
        raise SystemExit('8090 portu başka uygulamada; hiçbir servis durdurulmadı.') from error
PY
fi

printf '1/6 Gerekli Python araçları kuruluyor…\n'
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y python3-venv rsync curl
if ! id kuantum-billboard >/dev/null 2>&1; then
    useradd --system --user-group --home-dir "$BILLBOARD_DATA" --no-create-home --shell /usr/sbin/nologin kuantum-billboard
fi
install -d -m 0755 "$BILLBOARD_RUNTIME/server"
install -d -m 0700 -o kuantum-billboard -g kuantum-billboard "$BILLBOARD_DATA" "$BILLBOARD_DATA/uploads"

printf '2/6 QR uygulaması web kökü dışında hazırlanıyor…\n'
# Back up real records before an installation is repeated.
if [[ -f "$BILLBOARD_DATA/billboard.sqlite3" && -x "$BILLBOARD_RUNTIME/.venv/bin/python" ]]; then
    install -d -m 0700 /var/backups/kuantum-billboard/data
    "$BILLBOARD_RUNTIME/.venv/bin/python" "$BILLBOARD_REPO/scripts/backup_billboard.py" \
        "$BILLBOARD_DATA/billboard.sqlite3" "/var/backups/kuantum-billboard/data/billboard-$(date +%Y%m%d-%H%M%S).sqlite3"
fi
rsync -a --delete --exclude='__pycache__/' "$BILLBOARD_REPO/server/" "$BILLBOARD_RUNTIME/server/"
chown -R root:root "$BILLBOARD_RUNTIME/server"
chmod -R u=rwX,go=rX "$BILLBOARD_RUNTIME/server"
python3 -m venv "$BILLBOARD_RUNTIME/.venv"
"$BILLBOARD_RUNTIME/.venv/bin/python" -m pip install -r "$BILLBOARD_RUNTIME/server/requirements.txt"
chmod -R go+rX "$BILLBOARD_RUNTIME/.venv"

printf '3/6 Özel anahtarlar ve veritabanı hazırlanıyor…\n'
python3 - <<'PY'
import os
import secrets
path = '/etc/kuantum-billboard.env'
try:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError:
    print('Mevcut gizli anahtarlar korundu.')
else:
    with os.fdopen(descriptor, 'w') as file:
        file.write('BILLBOARD_SECRET_KEY=' + secrets.token_hex(32) + '\n')
        file.write('BILLBOARD_TRACKING_SECRET=' + secrets.token_hex(32) + '\n')
        file.write('BILLBOARD_DATA_DIR=/var/lib/kuantum-billboard\n')
        file.write('BILLBOARD_ALLOWED_HOSTS=kuantumsayisalakademi.com,wa.me\n')
        file.write('BILLBOARD_TRUST_PROXY=1\nPYTHONDONTWRITEBYTECODE=1\n')
PY
chown root:root "$BILLBOARD_ENV"
chmod 0600 "$BILLBOARD_ENV"
billboard_cli() (
    set -a
    . "$BILLBOARD_ENV"
    set +a
    cd "$BILLBOARD_RUNTIME"
    runuser -u kuantum-billboard -- "$BILLBOARD_RUNTIME/.venv/bin/flask" --app server.billboard.app:create_app "$@"
)
billboard_cli init-db
BILLBOARD_ADMIN="$("$BILLBOARD_RUNTIME/.venv/bin/python" - <<'PY'
import sqlite3
with sqlite3.connect('/var/lib/kuantum-billboard/billboard.sqlite3') as connection:
    row = connection.execute("SELECT username FROM users WHERE role='admin' ORDER BY id LIMIT 1").fetchone()
    print(row[0] if row else '')
PY
)"
if [[ -z "$BILLBOARD_ADMIN" ]]; then
    BILLBOARD_ADMIN=kurum-yoneticisi
    printf 'Yönetim paneli için bir parola belirleyin (en az 14 karakter; iki kez istenir).\n'
    billboard_cli create-user "$BILLBOARD_ADMIN"
else
    printf 'Mevcut yönetici hesabı ve parolası korundu.\n'
fi

printf '4/6 Python servisi başlatılıyor…\n'
for BILLBOARD_UNIT in kuantum-billboard.service kuantum-billboard-prune.service kuantum-billboard-prune.timer; do
    install -m 0644 "$BILLBOARD_RUNTIME/server/deploy/$BILLBOARD_UNIT" "/etc/systemd/system/$BILLBOARD_UNIT"
done
systemctl daemon-reload
systemctl enable kuantum-billboard.service kuantum-billboard-prune.timer
systemctl restart kuantum-billboard.service
systemctl start kuantum-billboard-prune.timer
BILLBOARD_HEADERS="$(curl --fail --silent --show-error --head --retry 10 --retry-connrefused --retry-delay 1 http://127.0.0.1:8090/q/BB01)"
printf '%s\n' "$BILLBOARD_HEADERS" | grep -qiE '^HTTP/[0-9.]+ 302'
printf '%s\n' "$BILLBOARD_HEADERS" | grep -qiE '^X-QR-Code: BB01[[:space:]]*$'

printf '5/6 Nginx bağlantısı yedeklenip kuruluyor…\n'
install -d -m 0755 /var/log/nginx
"$BILLBOARD_RUNTIME/.venv/bin/python" "$BILLBOARD_REPO/scripts/configure_billboard_nginx.py" \
    --vhost "$BILLBOARD_VHOST" \
    --snippet /www/server/panel/vhost/nginx/kuantum-billboard-routes.inc \
    --source "$BILLBOARD_RUNTIME/server/deploy/nginx-billboard.conf" \
    --nginx "$BILLBOARD_NGINX" --config "$BILLBOARD_NGINX_CONF"

printf '6/6 On bir canlı QR bağlantısı kontrol ediliyor…\n'
(
    set -a
    . "$BILLBOARD_ENV"
    set +a
    "$BILLBOARD_RUNTIME/.venv/bin/python" "$BILLBOARD_REPO/scripts/billboard_assets.py" \
        --database "$BILLBOARD_DATA/billboard.sqlite3" --output "$BILLBOARD_DATA/handoff"
)
"$BILLBOARD_RUNTIME/.venv/bin/python" "$BILLBOARD_REPO/scripts/verify_billboard_live.py" \
    --manifest "$BILLBOARD_DATA/handoff/manifest.json" --output "$BILLBOARD_DATA/live-verification.json"
printf '\nKurulum tamamlandı.\nPanel: https://kuantumsayisalakademi.com/admin/\nKullanıcı: %s\n' "$BILLBOARD_ADMIN"
printf 'QR dosyaları: /var/lib/kuantum-billboard/handoff/\nBaskıdan önce fiziksel prova da yapılmalı.\n'
