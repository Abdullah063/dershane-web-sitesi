#!/usr/bin/env bash
# Manual cutover only after the Java backend branch has been explicitly deployed.
set -euo pipefail
BILLBOARD_REPO="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
if [[ "$EUID" -ne 0 ]]; then printf 'Sunucuda root terminalinde çalıştırın.\n' >&2;exit 1;fi
if [[ ! -d /run/systemd/system || ! -x /www/server/nginx/sbin/nginx ]]; then printf 'Beklenen aaPanel sunucusu bulunamadı.\n' >&2;exit 1;fi
exec 9>/run/lock/kuantum-billboard-install.lock
flock -n 9 || { printf 'Başka bir QR kurulumu devam ediyor.\n' >&2;exit 1; }
printf 'Önce mevcut paneldeki 11 QR ve ana domain doğrulanıyor…\n'
BILLBOARD_EXPECTED="$(mktemp /run/kuantum-qr-expected.XXXXXX)"
trap 'rm -f "$BILLBOARD_EXPECTED"' EXIT
python3 - "$BILLBOARD_EXPECTED" <<'PY'
import json,sys
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):return None
opener=build_opener(NoRedirect);result={}
for number in range(1,12):
    code=f'BB{number:02}'
    try:
        try:r=opener.open(Request('http://127.0.0.1:8088/q/'+code,method='HEAD'),timeout=10)
        except HTTPError as error:r=error
        with r:
            if r.code!=302 or r.headers.get('X-QR-Code')!=code or 'no-store' not in r.headers.get('Cache-Control',''):
                raise ValueError('QR hazır değil: '+code)
            result[code]=r.headers['Location']
    except Exception as error:
        raise SystemExit('Mevcut panelde reklam modülü ve 11 kayıt hazır değil. Önce backend dalını yayımlayıp verileri aktarın. Ana site yönlendirmesi değiştirilmedi. '+str(error))
with open(sys.argv[1],'w') as file:json.dump(result,file)
PY
install -d -m 0755 /var/log/nginx
python3 "$BILLBOARD_REPO/scripts/configure_billboard_nginx.py" \
 --vhost /www/server/panel/vhost/nginx/kuantumsayisalakademi.com.conf \
 --snippet /www/server/panel/vhost/nginx/kuantum-billboard-routes.inc \
 --source "$BILLBOARD_REPO/server/deploy/nginx-shared-advertising.conf" \
 --nginx /www/server/nginx/sbin/nginx --config /www/server/nginx/conf/nginx.conf
python3 - "$BILLBOARD_EXPECTED" <<'PY'
import json,sys
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.parse import urlsplit,parse_qs
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):return None
opener=build_opener(NoRedirect)
def normalized(value):
    p=urlsplit(value);return p.scheme,p.netloc,p.path,parse_qs(p.query)
with open(sys.argv[1]) as file:expected=json.load(file)
for code,target in expected.items():
    try:r=opener.open(Request('https://kuantumsayisalakademi.com/q/'+code,method='HEAD'),timeout=10)
    except HTTPError as error:r=error
    with r:
        if r.code!=302 or r.headers.get('X-QR-Code')!=code or 'no-store' not in r.headers.get('Cache-Control','') or normalized(r.headers.get('Location',''))!=normalized(target):
            raise SystemExit('Ana domain doğrulaması başarısız: '+code+'. Eski servis kapatılmadı. CDN/proxy ayarını kontrol edin.')
print('11 kalıcı QR bağlantısı mevcut backend üzerinden doğrulandı; istatistik eklenmedi.')
PY
for BILLBOARD_UNIT in kuantum-billboard.service kuantum-billboard-prune.timer; do
    if systemctl cat "$BILLBOARD_UNIT" >/dev/null 2>&1; then systemctl disable --now "$BILLBOARD_UNIT"; fi
done
if [[ -f /var/lib/kuantum-billboard/billboard.sqlite3 ]]; then
    BILLBOARD_PYTHON=python3
    if [[ -x /srv/kuantum/.venv/bin/python ]]; then BILLBOARD_PYTHON=/srv/kuantum/.venv/bin/python; fi
    "$BILLBOARD_PYTHON" "$BILLBOARD_REPO/scripts/export_billboard_to_panel.py" --database /var/lib/kuantum-billboard/billboard.sqlite3 --output /var/lib/kuantum-billboard/panel-migration-final.json
    printf 'Son aktarım dosyasını mevcut panelde bir kez daha içe aktarın: /var/lib/kuantum-billboard/panel-migration-final.json\n'
fi
printf 'Yönetim adresi: https://panel.kuantumsayisalakademi.com/\nEski veritabanı, görseller ve anahtarlar korundu. Baskı için fiziksel prova da gerekli.\n'
