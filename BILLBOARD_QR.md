> **Önceki Python sistemi:** Güncel ortak panel mimarisi ve geçiş: [docs/ORTAK-PANEL-GECISI.md](docs/ORTAK-PANEL-GECISI.md). Bu kaynak önceki sistemin aktarımı ve geri dönüşü için korunur.

# Kuantum Sayısal Akademi — Billboard QR entegrasyonu

**Durum: Yerelde çalışan modül ve aktarım dosyaları hazır. CANLIYA ALINMADI; BASKI ONAYI YOK.**

28 Aralık 2026 tarihli canlı HEAD kontrolünde BB01–BB11 adreslerinin tamamı **404** döndü. Ayrıntılar: [live-verification.json](exports/billboard/live-verification.json). Önce VPS kurulumu ve doğru 302 yanıtları doğrulanmalıdır. Yerel test başarısı canlı sistemin çalıştığı anlamına gelmez.

## Mevcut mimari ve yapılan entegrasyon

Depo statik HTML/CSS/JavaScript sitesidir. Kaynaklar `site-src/`, üretim betiği `scripts/build_site.py`, herkese açık dağıtım paketi `yayin/` altındadır. `wp-content` ve `wp-includes` görünüm bağımlılıklarıdır; bu bir WordPress/PHP kurulumu değildir. Ön kayıt, kurumun Google Formu ve özel Google E-Tablolar dosyasını kullanır. Depoda mevcut backend, veritabanı, yönetim paneli, yetkilendirme veya CRM yoktur.

Eklenen modül mevcut Python araç zincirini kullanır: **Flask + SQLite + Gunicorn**. Lacivert/altın/beyaz marka diliyle, `/admin/` adresinde rol kontrollü bir panel sunar. Statik sitenin sayfaları, ön kayıt akışı ve yayın betikleri korunmuştur. Backend statik yayın dosyalarına gömülmez; aynı VPS üzerinde ayrı süreç olarak çalışır ve aynı domainin ilgili yollarına bağlanır. Ücretli QR servisi veya üçüncü taraf izleme servisi kullanılmaz.

- `server/billboard/app.py`: giriş, roller, formlar, dosya indirme, yönlendirme.
- `server/billboard/domain.py`: reklam doğrulaması, hedefler, ilk kampanya.
- `server/billboard/migrations/001_initial.sql`: yalnızca yeni tablolar, indeksler ve kod koruma trigger'ları.
- `server/billboard/tracking.py`: saatlik toplamlar, bot/ön izleme/tekrar filtreleri.
- `server/billboard/analytics.py`: İstanbul saatinde tarih aralıkları, grafikler ve dönüşümler.
- `server/billboard/qr.py`: QR matrisi ve yerel SVG/PNG/PDF/ZIP/CSV üretimi.
- `server/deploy/`: Nginx, systemd, temizlik timer'ı ve ortam değişkeni örnekleri.

## Billboard tasarım projesine aktarılacak dosyalar

Paket: [exports/billboard/kuantum-billboard-qr.zip](exports/billboard/kuantum-billboard-qr.zip)

- `exports/billboard/svg/`: 11 lacivert/beyaz vektörel QR.
- `exports/billboard/png/`: 11 yüksek çözünürlüklü PNG; **3034 × 3034 px**, 300 dpi metadata, tam piksele oturan modüller.
- `exports/billboard/pdf/`: 11 vektörel PDF.
- [billboard-links.csv](exports/billboard/billboard-links.csv): reklam kodu, adı ve kalıcı bağlantı; UTF-8 BOM ile Excel'de açılabilir.
- [manifest.json](exports/billboard/manifest.json): içerik, beklenen hedefler, ölçüler, üretim zamanı ve baskı durumu.
- ZIP içindeki `DURUM.txt`: canlı doğrulama beklediği bilgisi.

Başlangıç kampanyası **Eskişehir Billboard Kampanyası 2027**, reklamlar **BB01–BB11**. Konumlar, tarihler, maliyetler ve gerçek etkileşim/dönüşüm verileri boş veya sıfırdır. Sahte öğrenci veya etkileşim oluşturulmamıştır. Başlangıç kayıtları aktiftir; üretim sunucusunda `init-db` çalıştırılarak gerçekten oluşturulmaları gerekir.

| Kod | Kalıcı bağlantı |
| --- | --- |
| BB01 | https://kuantumsayisalakademi.com/q/BB01 |
| BB02 | https://kuantumsayisalakademi.com/q/BB02 |
| BB03 | https://kuantumsayisalakademi.com/q/BB03 |
| BB04 | https://kuantumsayisalakademi.com/q/BB04 |
| BB05 | https://kuantumsayisalakademi.com/q/BB05 |
| BB06 | https://kuantumsayisalakademi.com/q/BB06 |
| BB07 | https://kuantumsayisalakademi.com/q/BB07 |
| BB08 | https://kuantumsayisalakademi.com/q/BB08 |
| BB09 | https://kuantumsayisalakademi.com/q/BB09 |
| BB10 | https://kuantumsayisalakademi.com/q/BB10 |
| BB11 | https://kuantumsayisalakademi.com/q/BB11 |

QR içinde yalnızca yukarıdaki kalıcı domain adresleri vardır. WhatsApp telefonu/mesajı QR içine gömülmez. Panelden hedef değiştirildiğinde basılmış QR değişmez. Kod değiştirilemez ve fiziksel silme yapılamaz; arşivleme ve yeniden etkinleştirme vardır. Çoğaltma yeni bir kod ister; kopya pasif, sıfır maliyetli ve istatistiksiz oluşturulur.

**Tasarım notu:** Billboard 350 × 200 cm. QR varsayılan rengi `#0E2A3F`, zemin beyaz; hata düzeltme Q, dört modül beyaz güvenlik boşluğu. SVG/PDF sayfa ölçüsü 30 × 30 cm'dir; vektörü orantılı büyütün, kırpmayın, esnetmeyin, logo/süs eklemeyin. Bu ölçü otomatik mesafe garantisi değildir. Yerleşim, gerçek boyutlu prova, ışık/yansıma ve beklenen okuma uzaklığında farklı telefonlarla test edilmelidir. Daha büyük baskıda SVG/PDF tercih edin; PNG'yi yeniden örneklemeyin. Panelde siyah/beyaz alternatif ve QR ön izleme mevcuttur.

## Yerel çalıştırma

Python 3.12+ üretim için önerilir; yerel testler mevcut macOS Python 3.9 ortamında da çalıştırılmıştır.

```sh
python3 -m venv .venv
.venv/bin/pip install -r server/requirements.txt
.venv/bin/python scripts/run_billboard_dev.py
```

İlk açılışta en az 14 karakterlik yönetici parolası istenir. Kullanıcı `admin`, panel `http://127.0.0.1:8090/admin/`. Geliştirme verisi `/tmp/kuantum-billboard-dev/` altındadır. Betik yalnızca loopback'e bağlanır, debug/reloader kapalıdır; HTTP için Secure çerezi yalnızca bu geliştirme girişinde kapatılır. QR ön izlemeleri ve indirmeleri her zaman gerçek kalıcı domaini kodlar. Yerel yönlendirme testi için `http://127.0.0.1:8090/q/BB01` kullanılabilir. Statik site ön izlemesi ayrı çalışabilir; Python `http.server` backend yollarını çalıştırmaz. Geliştirme sunucusunu canlıda kullanmayın.

## VPS kurulumu — mevcut siteyi koruyarak

Sunucunun root terminalinde tek komut:

```sh
cd /www/wwwroot/kuantumsayisalakademi.com && git pull --ff-only origin main && bash server/deploy/install.sh
```

Kurulum yalnızca yönetici parolasını sorar; yeni sunucu paneli kurmaz. Backend, servis, yedekli Nginx bağlantısı ve canlı HEAD kontrolünü sırayla tamamlar. Gerçek sunucuda bu oturumda çalıştırılmadı.

**Mevcut sunucu için doğrulanan yollarla sıralı root komutları:** [BILLBOARD-SUNUCU-KURULUM.md](docs/BILLBOARD-SUNUCU-KURULUM.md). Ubuntu 22.04 / Python 3.10 / aaPanel Nginx ortamında bu belgeyi izleyin; aşağıdaki adımlar genel dağıtım seçeneğini açıklar.

Kullanıcının terminal çıktılarıyla Ubuntu 22.04.5, Python 3.10.12, systemd, site deposu ve Nginx alan adı dosyası doğrulandı. Aktif 80/443 dinleyicisi Nginx; diğer Apache/OpenLiteSpeed servisleri değiştirilmez. Ajanın SSH bağlantısı veya deploy oturumu yok; sunucu işlemleri bu oturumda uygulanmadı. Sıralı kurulum belgesi mevcut site kökünü korur; genel adımlardaki yalnızca `yayin/` sunma yaklaşımı alternatif paketleme düzenidir.

1. Mevcut dosyaların, web sunucusu yapılandırmasının ve varsa diğer uygulama verilerinin yedeğini alın. TLS sertifikası, domain DNS'i, çalışan Nginx/Apache, Python sürümü ve site dosyalarının gerçek yolu doğrulansın. Başka bir `/admin/`, `/q/` veya `/reklam-assets/` kullanımı varsa önce rota çakışması çözülsün.
2. Uygulama kaynaklarını `/srv/kuantum/` altına koyun. Statik paketleme kullanıyorsanız **DocumentRoot yalnızca statik `yayin/` olsun.** Mevcut sunucunun doğrudan depodan yayınında site kökünü koruyup sıralı kurulum belgesindeki kaynak dizini engelleme kurallarını uygulayın. `server/`, `.venv/`, `.git/`, `.env`, veritabanı ve yüklemeler herkese açık dizinde sunulmasın. Mevcut statik sitenin alan adı/URL kuralları korunsun.
3. Ayrı, giriş kabuğu olmayan `kuantum-billboard` sistem kullanıcısı oluşturun. `/var/lib/kuantum-billboard/` dizini bu kullanıcıya ait ve `0700` olsun. Kaynaklar servis tarafından okunabilsin, yazılamasın. Veritabanı **yerel diskte** bulunmalı; SQLite WAL için NFS kullanmayın.
4. Sanal ortamı oluşturup `server/requirements.txt` kurun. İki bağımsız rastgele anahtar üretin: `python3 -c 'import secrets; print(secrets.token_hex(32))'` komutunu iki kez çalıştırın. Anahtarları repoya veya sohbet çıktısına koymayın. `server/deploy/billboard.env.example` dosyasını `/etc/kuantum-billboard.env` konumuna kopyalayın; yer tutucuları değiştirin, `0600` yapın. Üretimde Secure, HttpOnly, SameSite=Lax çerezleri açık kalır.
5. Servis kullanıcısına ait, ortam değişkenleri yüklenmiş özel bir kabukta `/srv/kuantum` içinden çalıştırın:

```sh
.venv/bin/flask --app server.billboard.app:create_app init-db
.venv/bin/flask --app server.billboard.app:create_app create-user kurum-yoneticisi
# Salt okunur analiz kullanıcısı gerekiyorsa:
.venv/bin/flask --app server.billboard.app:create_app create-user analiz --role viewer
```

`init-db` migration sürümünü kaydeder; tekrar çalıştırılabilir, mevcut reklam düzenlemelerini ve verileri silmez. Kullanıcı parolaları komut satırında verilmez, gizli istemle girilir. Aynı kullanıcı için `create-user` tekrar çalıştırılırsa parola/rol güncellenir ve mevcut oturumları iptal edilir.

6. `server/deploy/kuantum-billboard.service` dosyasını `/etc/systemd/system/` altına kopyalayın. Servis yollarını gerçek sunucuya uyarlayın. `systemctl daemon-reload` ve `systemctl enable --now kuantum-billboard` ile başlatın. `systemctl status kuantum-billboard` ve loopback HEAD kontrolüyle doğrulayın. Gunicorn yalnızca `127.0.0.1:8090` üzerinde dinlesin; internetten doğrudan erişilemesin.
7. **Nginx varsa:** `server/deploy/nginx-billboard.conf` parçasını mevcut HTTPS `server {}` içine dahil edin. Tüm sunucu bloğunu değiştirmeyin. `/q/`, `/admin/`, `/reklam-assets/` uygulamaya; diğer yollar mevcut statik siteye gider. `nginx -t` başarılı olduktan sonra reload yapın.
8. **Apache varsa:** `.htaccess` içine uygulama kodu koymayın. Yetkili sunucu yöneticisi `mod_proxy`/`mod_proxy_http` ile VirtualHost içinde bu üç yol için `ProxyPass`/`ProxyPassReverse` tanımlamalı; özgün `Host` ve `X-Forwarded-Proto` korunmalı, `X-Forwarded-For` dış istemciden alınan değer yerine gerçek istemciyle değiştirilmelidir. Mevcut temiz URL, sıkıştırma ve cache kuralları devam etsin. Önce `apachectl configtest`, sonra reload. Mevcut sunucu Apache ise Nginx'i ikinci web sunucusu olarak kontrolsüz kurmayın.
9. `BILLBOARD_TRUST_PROXY=1` **yalnızca tam bir güvenilir proxy** varsa kullanılır. Örnek Nginx gelen forwarded başlıklarını güvenli şekilde yeniden yazar. Cloudflare/başka proxy zinciri varsa güvenilir IP aralıkları ve real-IP zinciri ayrıca doğru yapılandırılmalıdır; aksi halde tüm ziyaretçiler aynı IP gibi görünebilir veya sahte başlıklara güvenilebilir. Zincir incelenmeden proxy sayısını artırmayın.
10. CDN/Cloudflare üzerinde **`/q/*`, `/admin/*`, `/reklam-assets/*` için cache bypass** ekleyin; eski 301/302 veya cache yanıtlarını temizleyin. QR yönlendirmesi 302 + `Cache-Control: no-store, no-cache, max-age=0, must-revalidate` döner. Dış cache bu başlığı ezmemeli. Genel site cache politikasını değiştirmeyin.
11. Web sunucusu/CDN/WAF/Gunicorn üzerinde QR isteklerinde ham IP, user-agent ve sorgu kaydı tutulmamasını doğrulayın. Nginx örneğinde ilgili access log'lar kapalıdır; istatistik hatası günlüklerinde IP/UA/mesaj yoktur. Dış sağlayıcının log/retention ayarları da kurum tarafından yönetilmelidir.
12. `kuantum-billboard-prune.service` ve `.timer` dosyalarını systemd'ye kurup timer'ı etkinleştirin: `systemctl enable --now kuantum-billboard-prune.timer`. Böylece trafik olmasa da süresi dolan geçici anahtarlar beş dakikada bir temizlenir.

## Canlı doğrulama ve baskı kapısı

Önce production veritabanından gerçek isim/hedeflerle paketi yeniden üretin; bu işlem sadece okur:

```sh
.venv/bin/python scripts/billboard_assets.py \
  --database /var/lib/kuantum-billboard/billboard.sqlite3 \
  --output /private/path/billboard-export
.venv/bin/python scripts/verify_billboard_live.py \
  --manifest /private/path/billboard-export/manifest.json \
  --output /private/path/billboard-export/live-verification.json
```

Doğrulayıcı 11 adrese **HEAD** gönderir; istatistik eklemez, WhatsApp'a takip isteği göndermez. Tam 302, doğru `X-QR-Code`, `no-store` ve manifestteki beklenen hedefi karşılaştırır. Çıkış kodu sıfır değilse baskı durur. Hedeflerde değişiklik olursa manifesti tekrar üretin; QR URL'leri aynı kalır. İlk paket yalnızca `--initial` ile oluşturulmuştur; production verisi üzerinde seed/migration çalıştırmadan dosya üretmek canlı reklam kaydı oluşturmaz.

HEAD başarılarından sonra yetkili panelde her reklamın **Hedefi test et** düğmesini kullanın; sayaca eklenmez. Test kullanıcısının oturumuyla gerçek telefonlarda QR okutun; yönetim oturumlu açılışlar sayılmaz. Anonim telefonda yapılan her normal test gerçek açılış oluşturabileceği için kampanya sonrası testleri panel test düğmesinden yürütün. Fiziksel prova ve kurum baskı onayı ayrıca gereklidir. Hiçbir betik otomatik `print_ready=true` yazmaz.

## Ölçüm ve veri minimizasyonu

- Geçerli GET gezinmesi, bilinen bot/ön izleme/prefetch olmayan, `Accept: text/html` içeren istekler sayılır. HEAD ve yetkili panel testleri sayılmaz. Aynı kısa bağlantının tekrar açılması, QR taramasıyla ayırt edilemez.
- IP ve UA yalnızca istek sırasında HMAC türetmek için bellekte kullanılır; **ham değerler veritabanına kaydedilmez**. Günlük anahtar alanı değişen, süreli takma anahtarlarla reklam başına 10 dakikalık tekrar bastırma ve dakika başına 20 farklı reklam sınırı uygulanır. Bu, benzersiz kişi sayacı değildir; ortak IP/tarayıcılar veya değişen tarayıcılar nedeniyle fark oluşabilir. Bot filtresi yaklaşık korumadır, mutlak insan tespiti değildir.
- İstek koruma anahtarlarının TTL'si 2–30 dakikadır; normal trafik sırasında ve temizlik timer'ıyla silinir. HMAC verileri kısa süreli takma veridir; anonim kişi kimliği olarak sunulmaz. Süresi dolan satırlar temizlik zamanına kadar en fazla yaklaşık beş dakika daha kalabilir.
- Kalıcı istatistik yalnızca reklam kimliği, İstanbul yerel saat dilimiyle saat ve açılış toplamıdır. Ham IP, kesin GPS, tam user-agent, referrer veya cihaz parmak izi geçmişi yoktur. Üçüncü taraf analytics betiği panelde kullanılmaz.
- Bilinmeyen kod 404; pasif/arşivli/tarih dışı kod yönetilen yedek hedefe 302 döner, aktif istatistiğe eklenmez. Hedef çözüldükten sonra istatistik yazımı hata verse bile hedefe yönlenilir. Reklam veritabanının tamamı erişilemezse güvenli site iletişim adresi kullanılır; bu durumda reklama özel hedefin okunması mümkün değildir.
- İzinli hedefler varsayılan olarak `kuantumsayisalakademi.com` ve `wa.me` alanlarıdır. HTTPS, kesin host eşleşmesi, standart port ve kullanıcı bilgisi içermeyen URL gerekir. Kendi `/q`, `/admin`, `/api` yollarına döngü engellenir. İstek sorgusundan hedef seçilmez. Yeni bir hedef domain yalnızca `BILLBOARD_ALLOWED_HOSTS` ve servis yeniden başlatma ile eklenir; izin verilen sitenin kendi yönlendirme endpoint'lerini eklerken dikkat edin.
- Görseller yetkili yüklenir; JPG/PNG/WebP yeniden kodlanıp boyutlandırılır, EXIF temizlenir, rastgele adla web kökü dışında saklanır. SVG yüklemesi kabul edilmez. Görsel erişimi oturum gerektirir.

KVKK saklama/erişim politikası kurumun gerçek uygulamasına göre belgelenmelidir. Saatlik anonimleştirilmiş toplamlar ve elle girilen sayılar için kurumun saklama süresi belirlenmeli; kullanıcı hesapları ve yedekler yalnızca yetkili kişilerce erişilebilir tutulmalıdır. Bu modül öğrenci adı/telefonu veya mesaj içeriği toplamaz.

## Dönüşümler, maliyetler ve mevcut ön kayıt

Reklam detayında gün bazında WhatsApp mesajı, arama, ön görüşme ve kesin kayıt **gerçek toplamları elle girilir**. Aynı gün tekrar kaydetmek sayıları artırmaz, o günün toplamını günceller. Önce geçmiş günlük tablosunu kontrol edin. Panel gelecekte gerçekleşmiş veri girilmesini reddeder.

- Mesaja dönüşüm = seçilen aralıktaki manuel mesaj / aynı aralıktaki bağlantı açılışı × 100.
- Kayıt dönüşümü = manuel kesin kayıt / bağlantı açılışı × 100.
- Öğrenci kazanma maliyeti = seçilen reklamların tüm maliyeti / seçilen aralıktaki gerçek kesin kayıt.
- Açılış başına maliyet = tüm reklam maliyeti / seçilen aralıktaki açılışlar.
- Sıfır payda `—` gösterilir. Bütçe günlere otomatik paylaştırılmaz. Oranlar kişi bazlı ilişkilendirme değildir; farklı tarihlerdeki görüşme/kayıtlar nedeniyle yorum gerektirir.

Mevcut Google Formu özel öğrenci başvurularını toplar; erişim ve kaynak kodu alanı olmadan bu kayıtları reklamlarla güvenilir biçimde eşleştirmek mümkün değildir. Dolayısıyla bu entegrasyonda Google E-Tablolar'a erişilmedi, form değiştirilmedi, otomatik öğrenci tahmini üretilmedi. İleride açık kaynak kodu alanı ve yetkili CRM entegrasyonuyla ilişkilendirme ayrıca eklenebilir.

CSV filtrelere uyar, Türkçe karakterler ve Excel formül enjeksiyonuna karşı korunur. Detay sayfasından dışa aktarım yalnızca o reklamı içerir. Ayrı `.xlsx` bağımlılığı eklenmedi; CSV Excel'de açılır.

## Bakım, yedek, geri dönüş

```sh
# Kaynakları/veritabanını internetten erişilemeyen özel yerde tutun.
# Tutarlı SQLite yedeği: ham geçici takma anahtarlar yedeğe dahil edilmez.
.venv/bin/python scripts/backup_billboard.py \
  /var/lib/kuantum-billboard/billboard.sqlite3 \
  /private/backups/billboard-YYYYMMDD.sqlite3
```

Yedek çıktı dosyası yeni olmalı; araç mevcut yedeğin üzerine yazmaz, `0600` oluşturur, guard tablosunu temizler ve integrity check çalıştırır. `uploads/` dizinini de aynı erişim politikasıyla yedekleyin; geçici anahtarlar içeren WAL dosyalarını ayrıca kopyalamayın. Veritabanı kullanıcı hash'leri içerdiğinden yedekleri koruyun. Kurumun belirlediği saklama süresini uygulayın. Yedeği ayrı test konumunda açarak geri yükleme provası yapın.

Uygulama geri dönüşünde önce servisi durdurup son çalışan kod sürümüne dönün; `/var/lib/kuantum-billboard` dizinini silmeyin. Migration bu sürümde yalnızca yeni tablolar oluşturur; eski siteye veri silen değişiklik yoktur. Yalnızca dosya sisteminden SQLite ana dosyasını kopyalamak, WAL açıkken tutarlı yedek değildir.

## Doğrulama komutları

```sh
.venv/bin/pip install -r server/requirements-test.txt
PYTHONPYCACHEPREFIX=/tmp/kuantum-pycache .venv/bin/python -m unittest discover -s tests/billboard -v
node scripts/test_billboard_browser.mjs
.venv/bin/python scripts/check_billboard_assets.py
python3 scripts/build_site.py --check
python3 scripts/check_site.py
```

Backend testleri geçici SQLite kullanır: 11 yönlendirme ve kayıt, Türkçe mesajlar, bot/HEAD/prefetch, tekrar ve eşzamanlı istekler, yazım hatasında 302, roller/CSRF/giriş sınırı, değişmez kodlar, arşiv/çoğaltma, filtreli dönüşüm hesabı, güvenli hedefler, görsel işlemleri, ZIP/CSV ve bağımsız ZXing ile 11 QR'ın her iki renkte çözülmesi. Tarayıcı testi ayrı Chrome profili ve geçici DB açar; 320/390/1440 px, gerçek giriş/düzenleme/arşiv akışlarını kontrol eder. Üretim istatistiğine dokunmaz.

Resmî teknik kaynaklar: [Flask güvenlik ayarları](https://flask.palletsprojects.com/en/stable/web-security/), [güvenilir proxy yapılandırması](https://flask.palletsprojects.com/en/stable/deploying/proxy_fix/), [açık kaynak QR üreticisi](https://pypi.org/project/qrcode/).
