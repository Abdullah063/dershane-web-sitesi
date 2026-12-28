# Dershane Tanıtım Sitesi

Statik HTML, CSS ve JavaScript tabanlı tanıtım sitesi. WordPress kurulumu gerekmez.

## Yerel önizleme

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

Tarayıcıda http://127.0.0.1:8080 adresini açın.

## Başlangıç durumu

- Görseller boyut bilgili yer tutucularla değiştirilmiştir.
- Görsel ölçüleri `gorsel-boyutlari.csv` dosyasındadır.
- Metinler genel eğitim içeriğine uyarlanmıştır; gömülü eski site referansları için ek temizlik gereklidir.
- Mobil uygulama bu depoda bulunmaz. Reklam yönetimi ortak Java backend ve mevcut personel panelindedir; canlı geçiş ayrıca yapılır.
- İlk site ve orijinal görseller üst klasörde ayrı tutulur, bu depoya dahil değildir.

## Statik site temizliği

- Eski kurumun metin, alan adı ve dosya adları Kuantum markasına uyarlandı.
- WordPress API/oEmbed ve RSS dışa aktarımları kaldırıldı.
- Eski analiz hesabı, form gönderim ve emoji yükleme betikleri kaldırıldı.
- `wp-content` ve `wp-includes` altındaki görünüm, menü ve slider bağımlılıkları korunur; bu klasörler topluca silinmemelidir.
- Genel iletişim bağlantıları WhatsApp, telefon ve yol tarifi üzerinden çalışır. Ön kayıt Google Formlar ile çalışır. Reklam QR yönetimi mevcut personel paneli ve ortak Java backend üzerinden çalışır.
- `/on-kayit/` sayfası kurum hesabındaki yayımlanmış Google Formu gösterir. Ad-soyad, telefon ve başvuru beyanı Google Formlar yanıtlarına ve özel bağlı Google E-Tablolar dosyasına kaydedilir. E-posta/SMTP veya Python API kurulumu gerekmez. Yönetim: [docs/ON-KAYIT-YONETIM.md](docs/ON-KAYIT-YONETIM.md).
- Eski kurum adını içeren sayfa adresleri sadeleştirildi; site içindeki bağlantılar güncellendi.
- Eksik Elementor 4.3.5 dinamik JavaScript parçaları ve Elementor Pro 3.35.1 galeri dosyası aynı sürümlerden tamamlandı.

## Düzenleme ve kontrol

Ortak menü/alt bölüm ve sayfa içeriklerinin kaynakları `site-src/` altındadır. Düzenleme adımları: [site-src/DUZENLEME.md](site-src/DUZENLEME.md).

```sh
python3 scripts/build_site.py
python3 scripts/check_site.py
```

Mevcut tasarım ve animasyonlar korunur. Kök HTML dosyaları üretilen çıktılardır; kalıcı düzenlemeleri kaynak şablonlarda yapın.

## Reklam yönetimi ve ortak backend

QR/reklam yönetimi mevcut personel paneline taşınır: `../backend/design/admin-preview/`. Mobil uygulama ve panel aynı Java/PostgreSQL backend'ini kullanır; tanıtım sitesi ayrı Git deposunda kalır. Kurumun mevcut hesabıyla giriş yapılır.

Kalıcı `/q/BB01`–`/q/BB11` adresleri korunur. Yeni mimari, veri aktarımı ve kontrollü sunucu geçişi: [docs/ORTAK-PANEL-GECISI.md](docs/ORTAK-PANEL-GECISI.md).

`server/billboard/` ve eski Python kurulumu, aktarım tamamlanana kadar geri dönüş için korunmuştur. Yeni kurulumda ayrı QR yöneticisi hesabı veya ikinci bir Python servisi açılmaz. Yeni backend yayımlanmadan `connect-panel.sh` çalıştırılmaz; betik önce mevcut panelde 11 gerçek kaydı doğrular.

Aktarım paketi: [exports/billboard/kuantum-billboard-qr.zip](exports/billboard/kuantum-billboard-qr.zip). Canlı doğrulama ve fiziksel prova olmadan baskı onayı yoktur.
