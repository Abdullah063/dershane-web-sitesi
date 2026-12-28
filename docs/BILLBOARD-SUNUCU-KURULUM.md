> **Önceki Python sistemi:** Yeni kurulum ve mevcut personel paneline geçiş için [ORTAK-PANEL-GECISI.md](ORTAK-PANEL-GECISI.md) belgesini kullanın. Bu belge eski servisin bakımı ve geri dönüş için korunur.

# Mevcut sunucuda ilk kurulum — manuel git pull

Kullanıcının terminal çıktısıyla doğrulanan ortam: Ubuntu 22.04.5, Python 3.10.12, systemd. Alan adının 80/443 portlarını Nginx sunuyor. Aynı makinede çalışan diğer Apache/OpenLiteSpeed/panel servisleri değiştirilmez.

- Git deposu ve mevcut site: `/www/wwwroot/kuantumsayisalakademi.com`
- Alan adı yapılandırması: `/www/server/panel/vhost/nginx/kuantumsayisalakademi.com.conf`
- Nginx: `/www/server/nginx/sbin/nginx`
- Nginx ana yapılandırması: `/www/server/nginx/conf/nginx.conf`
- Yeni backend çalışma dizini: `/srv/kuantum`
- Veritabanı/yüklemeler: `/var/lib/kuantum-billboard`
- Gizli anahtarlar: `/etc/kuantum-billboard.env`

Aşağıdaki komutlar sunucudaki **root SSH terminalinde**, sırasıyla çalıştırılır. Bir adım hata verirse sonraki adıma geçmeyin. Bu belgeyi hazırlarken sunucuya bağlantı kurulmadı ve bu kurulum komutları çalıştırılmadı. Otomatik deploy eklenmedi.

## Önerilen: tek komutla kurulum

Sunucudaki root terminaline şu satırı yapıştırın:

```bash
cd /www/wwwroot/kuantumsayisalakademi.com && git pull --ff-only origin main && bash server/deploy/install.sh
```

Betik gereken Python paketlerini kurar, backend'i web kökü dışında hazırlar, özel anahtarları sunucuda üretir, veritabanını ve yönetici hesabını oluşturur, systemd servisini başlatır, yalnızca bu alan adının Nginx yollarını ekler ve 11 canlı bağlantıyı HEAD ile doğrular. Yeni bir sunucu paneli, Nginx, Apache veya WordPress kurmaz. İlk kurulumda yalnızca yönetim hesabı parolası iki kez istenir; en az 14 karakter kullanın. Mevcut bir yönetici varsa parolası korunur.

Nginx yapılandırması önceden yedeklenir; test/reload başarısızlığında önceki dosyalar geri yüklenir. Diğer alan adı blokları, site kökü, sertifikalar ve var olan sayfalar korunur. Tekrar çalıştırıldığında veritabanı önce yedeklenir; mevcut anahtarlar, hesaplar ve istatistikler korunur. Ayarlar güncelse Nginx'e ikinci include eklenmez. Betik yeniden çalıştırıldığında QR servisini yeniden başlatır; site dosyalarını silmez.

Panel: **https://kuantumsayisalakademi.com/admin/** · İlk kullanıcı: **kurum-yoneticisi**.

Sunucu bağlantısı ajan tarafından kurulmadığından bu betik gerçek sunucuda henüz çalıştırılmadı. Aşağıdaki uzun adımlar, aynı işlemlerin elle yapılması veya hata incelemesi için alternatif ayrıntılı belgedir; tek komut başarılıysa bunları ayrıca uygulamayın.

## 1. Kodu al ve gerekli Python araçlarını kur

```bash
cd /www/wwwroot/kuantumsayisalakademi.com
git pull --ff-only origin main
apt-get update
apt-get install -y python3-venv rsync curl
```

Yeni bir Nginx veya Apache paketi kurulmaz.

## 2. Ayrı servis kullanıcısını ve web kökü dışındaki dizinleri hazırla

```bash
if ! id kuantum-billboard >/dev/null 2>&1; then
  useradd --system --user-group --home-dir /var/lib/kuantum-billboard --no-create-home --shell /usr/sbin/nologin kuantum-billboard
fi
install -d -m 0755 /srv/kuantum/server
install -d -m 0700 -o kuantum-billboard -g kuantum-billboard /var/lib/kuantum-billboard
install -d -m 0700 -o kuantum-billboard -g kuantum-billboard /var/lib/kuantum-billboard/uploads
rsync -a --delete --exclude='__pycache__/' /www/wwwroot/kuantumsayisalakademi.com/server/ /srv/kuantum/server/
chown -R root:root /srv/kuantum/server
chmod -R u=rwX,go=rX /srv/kuantum/server
python3 -m venv /srv/kuantum/.venv
/srv/kuantum/.venv/bin/python -m pip install -r /srv/kuantum/server/requirements.txt
chmod -R go+rX /srv/kuantum/.venv
```

`rsync --delete` yalnızca yeni backend'in `/srv/kuantum/server/` kod kopyasını eşitler. Mevcut siteyi, `/etc` anahtarlarını veya `/var/lib` verilerini silmez. `/srv/kuantum` yolu başka bir uygulama için kullanılıyorsa bu adımı uygulamadan önce farklı bir yol ve servis dosyaları birlikte düzenlenmelidir.

## 3. Gizli anahtarları sunucuda üret

```bash
python3 - <<'PY'
import os
import secrets
from pathlib import Path

path = Path('/etc/kuantum-billboard.env')
try:
    descriptor = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError:
    print('Ortam dosyası zaten var; mevcut anahtarlar korundu.')
else:
    with os.fdopen(descriptor, 'w') as file:
        file.write('BILLBOARD_SECRET_KEY=' + secrets.token_hex(32) + '\n')
        file.write('BILLBOARD_TRACKING_SECRET=' + secrets.token_hex(32) + '\n')
        file.write('BILLBOARD_DATA_DIR=/var/lib/kuantum-billboard\n')
        file.write('BILLBOARD_ALLOWED_HOSTS=kuantumsayisalakademi.com,wa.me\n')
        file.write('BILLBOARD_TRUST_PROXY=1\n')
        file.write('PYTHONDONTWRITEBYTECODE=1\n')
    print('Özel ortam dosyası oluşturuldu; anahtarlar ekrana yazılmadı.')
PY
chown root:root /etc/kuantum-billboard.env
chmod 0600 /etc/kuantum-billboard.env
```

## 4. Veritabanını ve ilk yönetici hesabını oluştur

```bash
bash -ec '
set -a
. /etc/kuantum-billboard.env
set +a
cd /srv/kuantum
runuser -u kuantum-billboard -- /srv/kuantum/.venv/bin/flask --app server.billboard.app:create_app init-db
runuser -u kuantum-billboard -- /srv/kuantum/.venv/bin/flask --app server.billboard.app:create_app create-user kurum-yoneticisi
'
```

Parola iki kez ve gizli olarak istenir; en az 14 karakter olmalı. Panel kullanıcı adı **kurum-yoneticisi**. `init-db` yeni tabloları ve BB01–BB11 kayıtlarını oluşturur; mevcut verileri/elle düzenlenen reklamları silmez. `create-user` aynı hesap için tekrar çalıştırılırsa parolayı değiştirir ve eski oturumları iptal eder; normal güncellemelerde tekrar çalıştırmayın.

## 5. Servisleri başlat ve yerel yönlendirmeyi kontrol et

```bash
install -m 0644 /srv/kuantum/server/deploy/kuantum-billboard.service /etc/systemd/system/kuantum-billboard.service
install -m 0644 /srv/kuantum/server/deploy/kuantum-billboard-prune.service /etc/systemd/system/kuantum-billboard-prune.service
install -m 0644 /srv/kuantum/server/deploy/kuantum-billboard-prune.timer /etc/systemd/system/kuantum-billboard-prune.timer
systemctl daemon-reload
systemctl enable --now kuantum-billboard.service
systemctl enable --now kuantum-billboard-prune.timer
systemctl status kuantum-billboard.service --no-pager
curl --head --retry 5 --retry-connrefused --retry-delay 1 http://127.0.0.1:8090/q/BB01
```

Son komutta **302**, `X-QR-Code: BB01`, WhatsApp hedefi ve `Cache-Control: no-store...` görülmeli. Bu bir HEAD isteğidir; açılış sayılmaz. Henüz alan adından erişilemiyorsa Nginx adımı tamamlanmamıştır. Hata inceleme: `journalctl -u kuantum-billboard.service -n 80 --no-pager`.

## 6. Alan adına QR yollarını bağla

Önce mevcut yapılandırmayı yedekleyin ve yeni kuralları ayrı `.inc` dosyasına koyun:

```bash
install -d -m 0755 /var/log/nginx
cp -a /www/server/panel/vhost/nginx/kuantumsayisalakademi.com.conf "/root/kuantum-nginx-$(date +%Y%m%d-%H%M%S).conf.bak"
install -m 0644 /srv/kuantum/server/deploy/nginx-billboard.conf /www/server/panel/vhost/nginx/kuantum-billboard-routes.inc
nano /www/server/panel/vhost/nginx/kuantumsayisalakademi.com.conf
```

Dosyadaki `server { ... }` bloğunun **içine**, `server_name kuantumsayisalakademi.com;` satırının hemen altına şu tek satırı ekleyin:

```nginx
include /www/server/panel/vhost/nginx/kuantum-billboard-routes.inc;
```

Aynı alan adı için birden fazla `server` bloğu varsa 443/HTTPS sunan bloğu mutlaka kapsasın. Aynı bloğa satırı iki kez eklemeyin. `panel.kuantumsayisalakademi.com.conf` dosyasını değiştirmeyin. Mevcut `root`, sertifika, PHP/Apache proxy, temiz URL ve statik site ayarlarını koruyun. Kurallar yeni üç yol için öncelik alır; kod, test, kaynak, Git ve aktarım dizinlerine dışarıdan erişimi engeller.

Nano'da `Ctrl+O`, Enter, `Ctrl+X` ile kaydedin. Ardından:

```bash
/www/server/nginx/sbin/nginx -t -c /www/server/nginx/conf/nginx.conf && /www/server/nginx/sbin/nginx -s reload -c /www/server/nginx/conf/nginx.conf
```

Bu komut yapılandırma testi başarılıysa yalnızca doğrulanan Nginx'i yeniden yükler. Hata varsa mevcut çalışan yapılandırma sürer; hata çözülmeden reload yapılmaz. Özellikle `duplicate location` hatasında mevcut blokla yeni kurallardaki çakışma çözülmeli; dosyanın tamamı değiştirilmemelidir.

Bu sunucuda manuel `git pull` akışı korunur. Web kökünü `yayin/` altına taşıma zorunluluğu yoktur; kaynak dizinlerini engelleyen yeni Nginx kuralları ve hassas verilerin web kökü dışında tutulması uygulanır. Genel dağıtım belgesindeki yalnızca `yayin/` sunma seçeneği alternatif bir statik paketleme düzenidir.

## 7. Canlı doğrulama ve panel girişi

```bash
curl --head https://kuantumsayisalakademi.com/q/BB01
/srv/kuantum/.venv/bin/python /www/wwwroot/kuantumsayisalakademi.com/scripts/verify_billboard_live.py --manifest /www/wwwroot/kuantumsayisalakademi.com/exports/billboard/manifest.json --output /var/lib/kuantum-billboard/live-verification.json
```

İlk kurulumda hedefler ilk manifestle aynıdır. Daha önce hedef/mesaj değiştirdiyseniz [BILLBOARD_QR.md](../BILLBOARD_QR.md) içindeki production veritabanından yeniden manifest üretme adımını uygulayın. Doğrulayıcı 11 kod için 302, doğru hedef, kod başlığı ve `no-store` kontrol eder; açılış saymaz. `all_passed: true` görülmeli. CDN/Cloudflare varsa `/q/*`, `/admin/*`, `/reklam-assets/*` yollarında cache bypass uygulanmalı ve eski 404/301/302 cache'i temizlenmelidir. Gelen gerçek IP zinciri Nginx'te doğru yapılandırılmalıdır.

Panel: **https://kuantumsayisalakademi.com/admin/**. Kullanıcı: **kurum-yoneticisi**. İlk kurulumda girilen parolayla oturum açın. İlk 11 kayıt sıfır etkileşim/dönüşümle başlar. Fiziksel prova ve tüm canlı testler tamamlanana kadar baskı onayı yoktur.

## Sonraki manuel güncellemeler

Önce özel bir yedek alın, ardından kod kopyasını ve servisi güncelleyin. Anahtarlar, yönetici parolası ve istatistikler korunur; ilk kurulumdaki `create-user` komutunu tekrar çalıştırmayın.

```bash
cd /www/wwwroot/kuantumsayisalakademi.com
/srv/kuantum/.venv/bin/python scripts/backup_billboard.py /var/lib/kuantum-billboard/billboard.sqlite3 "/root/billboard-$(date +%Y%m%d-%H%M%S).sqlite3"
git pull --ff-only origin main
rsync -a --delete --exclude='__pycache__/' server/ /srv/kuantum/server/
chown -R root:root /srv/kuantum/server
chmod -R u=rwX,go=rX /srv/kuantum/server
/srv/kuantum/.venv/bin/python -m pip install -r /srv/kuantum/server/requirements.txt
chmod -R go+rX /srv/kuantum/.venv
bash -ec '
set -a
. /etc/kuantum-billboard.env
set +a
cd /srv/kuantum
runuser -u kuantum-billboard -- /srv/kuantum/.venv/bin/flask --app server.billboard.app:create_app init-db
'
systemctl restart kuantum-billboard.service
curl --head --retry 5 --retry-connrefused --retry-delay 1 http://127.0.0.1:8090/q/BB01
```

Gelecekte servis veya Nginx kurallarının kendisi değişirse ilgili yapılandırma dosyaları ayrıca karşılaştırılıp güncellenmeli; `daemon-reload` / Nginx test-reload adımları uygun şekilde tekrar uygulanmalıdır. Bu komutlar yalnızca elle çalıştırılır; GitHub'a push otomatik olarak sunucuyu değiştirmez.
