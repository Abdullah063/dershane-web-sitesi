# Web ve ortak QR panelini bağlama

Yerel düzen üç bağımsız Git deposudur:

```text
uygulam/
├── mobil/     # Mobil uygulama
├── backend/   # Java API + mevcut personel paneli
└── web/       # Tanıtım sitesi
```

Kullanıcı eski QR kayıtlarına ihtiyaç olmadığını belirtti; **bu kurulum sıfırdan başlar, eski veriler aktarılmaz**. Yeni QR kayıtları ve istatistikleri Java/PostgreSQL sisteminde tutulur. Tanıtım sitesi ve mevcut Google Form ön kayıt akışı korunur.

Reklam yönetimi mevcut `https://panel.kuantumsayisalakademi.com/` panelindedir; aynı yönetici hesabıyla kullanılır. Ana sitenin `/q/BB01`–`BB11` yolları buradaki backende bağlanır. `/admin` de mevcut panele yönlenir. Yeni bir panel veya Python servisi kurulmaz.

## İlk kurulum

Backend/panel ve web değişiklikleri kendi depolarının `main` dalından yayımlanır. Backend dağıtımının başarıyla tamamlanması, ana domainin QR bağlantısını tek başına değiştirmez; aşağıdaki ilk kurulum bir kez tamamlanır.

1. Backend dalı GitHub'daki `main` dalına alınıp push edilir. Mevcut otomatik dağıtım backend ve personel panelini birlikte yayımlar; veritabanı şeması otomatik uygulanır.
2. Mevcut panelde yönetici hesabıyla **Reklam Yönetimi → Reklam Genel Bakış → İlk 11 Billboardu Oluştur** seçilir. BB01–BB11 yeni ve sıfır istatistikli oluşur. Telefon, mesaj ve hedefler yeni kampanyaya göre panelden düzenlenir. Eski kayıtları içe aktarmayın.
3. Web değişiklikleri sunucunun çektiği dala alınıp push edildikten sonra aaPanel Ubuntu sunucusunda root terminalinden aşağıdaki komutlar çalıştırılır:

```bash
cd /www/wwwroot/kuantumsayisalakademi.com
git pull --ff-only
bash server/deploy/connect-panel.sh
```

Son komut **yalnız ilk bağlantıda** gerekir. Betik mevcut panelde 11 yeni kodun hazır olduğunu HEAD ile doğrular, ana domainin Nginx yönlendirmesini yedekleyip test ederek günceller ve ana domaindeki 11 kodu da doğrular. Kontroller geçince eski Python QR servisini durdurur. Cloudflare üzerinden yapılan HEAD kontrolünde betik açık `Kuantum-QR-Verification/1.0` istemci kimliği gönderir; varsayılan Python istemcisinin bot filtresinde reddedilmesi gerçek QR arızası olarak yorumlanmaz. Eski SQLite dosyasını okumaz, aktarım dosyası oluşturmaz ve eski sayıları yeni sisteme taşımaz.

Eski QR dosyalarının diskte kalması yeni sistemi etkilemez; aktif kayıtlar ortak backend veritabanındadır. Eski dosyaları silmek yeni sistemi çalıştırmanın ön koşulu değildir.

## Sonraki güncellemeler

- Backend ve personel paneli: GitHub `main` push ile otomatik dağıtım.
- Tanıtım sitesi: sunucuda manuel `git pull --ff-only`.
- Yeni QR oluşturma, hedef değiştirme ve raporlar: mevcut personel panelinden; bunun için yeniden deploy gerekmez.

Site statik HTML/CSS/JS olarak sunulur. Ortak backende bağlanan bölüm QR/reklam yönetimidir; tüm tanıtım sitesini Java uygulamasına dönüştürmek gerekmez.

## Kontrol

Telefondan yeni QR açılıp hedef ve paneldeki sayım kontrol edilir. Baskı için QR'nin beyaz boşluğu korunur ve fiziksel prova yapılır. Nginx testinde hata olursa yapılandırma geri alınır; betik doğrulama tamamlanmadan eski servisi durdurmaz.

```bash
python3 scripts/build_site.py --check
python3 scripts/check_site.py
bash -n server/deploy/connect-panel.sh
```

`server/billboard/` ve eski aktarım betikleri önceki sistemin kaynaklarıdır; bu kurulumda kullanılmaz. Backend ayrıntıları `../backend/docs/REKLAM-YONETIMI.md` içindedir.
