# Ortak personel paneline geçiş

Yerel düzen üç bağımsız Git deposudur:

```text
uygulam/
├── mobil/     # Mobil uygulama
├── backend/   # Java API + design/admin-preview personel paneli
└── web/       # Bu tanıtım sitesi
```

Tanıtım sitesinin eski yerel yolunda yeni konumu gösteren bir not bırakıldı. Mobil kaynakları değiştirilmedi. Statik site ve Google Form ön kayıt akışı korunur. Reklam yönetimi `https://panel.kuantumsayisalakademi.com/` içindeki **Reklam Yönetimi** menüsüne eklenir; aynı mevcut yönetici hesabıyla girilir. Yeni panel veya ikinci parola kurulmaz.

Kalıcı `https://kuantumsayisalakademi.com/q/BB01`–`BB11` adresleri değişmez. Ana domainin yalnız QR yolu mevcut panel backendine bağlanır. Eski `/admin` mevcut personel paneline yönlenir. Java/PostgreSQL tarafının ayrıntısı `../backend/docs/REKLAM-YONETIMI.md` içindedir.

## Mevcut durum

Kod yerelde özellik dallarında hazırlanmıştır. Bu değişiklikler henüz canlı sunucuya uygulanmamıştır. Web sunucusu manuel `git pull` ile güncellenir; **backend main push otomatik dağıtım yapar**. Backend dalı ayrıca yayımlanmadan aşağıdaki geçiş çalıştırılmaz. Eski Python servisi ve SQLite dosyaları geri dönüş ve gerçek verilerin aktarımı için korunur.

## Sunucuda sıralama

Önce backend değişikliği kullanıcının açık canlıya çıkış talebiyle yayımlanır. Personel panelinde reklam menüsünün açıldığı doğrulanır. Bu web dalı da sunucunun çektiği dala alındıktan sonra, mevcut aaPanel Ubuntu sunucusunda root terminalinden:

```bash
cd /www/wwwroot/kuantumsayisalakademi.com
git pull --ff-only
```

Eski QR sistemi kurulmuş ve veri üretmişse önce salt okunur aktarım yapılır:

```bash
/srv/kuantum/.venv/bin/python scripts/export_billboard_to_panel.py \
  --database /var/lib/kuantum-billboard/billboard.sqlite3 \
  --output /var/lib/kuantum-billboard/panel-migration.json
```

JSON dosyası sunucudan özel olarak indirilir. Mevcut panelde yönetici hesabıyla **Reklam Genel Bakış → Önceki QR kayıtlarını aktar** alanından yüklenir. Dosya reklam, kampanya, gerçek açılış toplamları, günlük dönüşümler ve fotoğrafları içerir. Hesap/parola/IP/koruma anahtarı içermez; yine de özel iş verisidir, web köküne veya Git'e konmaz. Hedef panel 10 MB sınırı uygular. Eksik fotoğrafta aktarım sessizce veri atlamak yerine durur.

Eski SQLite **yoksa**, aktarım komutu yerine personel panelinde **İlk 11 Billboardu Oluştur** seçilir. Eski veri varsa önce boş kayıt oluşturulmaz. Her iki durumda da BB01–BB11 listesi ve mevcut hedefler kontrol edilir.

Ardından ana domain bağlanır:

```bash
cd /www/wwwroot/kuantumsayisalakademi.com
bash server/deploy/connect-panel.sh
```

Betik sırayla:

1. Mevcut panelin `127.0.0.1:8088/q/BB01`–BB11 yanıtlarını HEAD ile doğrular. Hazır değilse ana siteye dokunmadan durur.
2. `/www/server/panel/vhost/nginx/kuantumsayisalakademi.com.conf` ve yönetilen QR yönlendirmesini yedekler; Nginx yapılandırmasını test edip yeniden yükler. Test hatasında eski yapılandırmayı geri koyar.
3. Ana domaindeki 11 bağlantının 302, doğru hedef, `X-QR-Code` ve `no-store` başlıklarını doğrular. HEAD sayım oluşturmaz.
4. Kontroller geçince eski `kuantum-billboard.service` ve temizleme zamanlayıcısını durdurur. Veritabanı, fotoğraf ve anahtarları **silmez**.
5. Eski SQLite varsa `/var/lib/kuantum-billboard/panel-migration-final.json` dosyasını üretir.

Son JSON da aynı panel alanından **bir kez daha** içe aktarılır. Kaynak kimliği sayesinde aynı toplamlar tekrar eklenmez; ilk aktarımdan servisin durmasına kadar eski sistemde oluşan ek açılışlar, yeni Java açılışlarını koruyarak birleştirilir. Manuel günlük toplam iki tarafta değiştirilmişse çakışma gösterilir; sessiz üzerine yazma yapılmaz. İlk aktarımdan sonra reklam düzenlemelerini panelde yapın; sonraki snapshot ayarları eskiye döndürmez.

## Kontrol ve geri dönüş

Mevcut panelde liste, hedef, eski toplamlar ve fotoğraflar kontrol edilir. Gerçek telefondan tek QR açılışı yapılarak hedef ve sayım doğrulanır; ardından dört modül beyaz boşluk korunarak fiziksel billboard provası yapılır. Bu iki kontrol tamamlanmadan dosyalar baskıya onaylı sayılmaz.

Nginx yedeklerinin yerini geçiş betiği çıktısı gösterir. Geri dönüş gerekirse aynı yapılandırma dosyaları yedekten alınır, `/www/server/nginx/sbin/nginx -t -c /www/server/nginx/conf/nginx.conf` başarılı olduktan sonra Nginx yeniden yüklenir; eski Python servisi tekrar açılır. Geri dönülünce yeni Java sisteminde birikmiş sayılar kendiliğinden eski SQLite'a taşınmaz; iki sistemin de verileri korunmalıdır. Veritabanlarını sıfırlamayın.

## Yerel doğrulama

```bash
python3 scripts/build_site.py --check
python3 scripts/check_site.py
.venv/bin/python -m unittest discover -s tests/billboard
bash -n server/deploy/connect-panel.sh
```

Eski `server/billboard/` kaynakları ve eski kurulum belgesi yalnız önceki sistemin bakımı/geri dönüş içindir. Yeni yönetim özellikleri Java backend ve mevcut personel panelinde geliştirilir.
