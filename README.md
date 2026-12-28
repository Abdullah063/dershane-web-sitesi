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
- Mobil uygulama bu depoda bulunmaz. Reklam yönetim paneli Python/SQLite modülü olarak eklenmiştir; canlı kurulumu ayrıca gerekir.
- İlk site ve orijinal görseller üst klasörde ayrı tutulur, bu depoya dahil değildir.

## Statik site temizliği

- Eski kurumun metin, alan adı ve dosya adları Kuantum markasına uyarlandı.
- WordPress API/oEmbed ve RSS dışa aktarımları kaldırıldı.
- Eski analiz hesabı, form gönderim ve emoji yükleme betikleri kaldırıldı.
- `wp-content` ve `wp-includes` altındaki görünüm, menü ve slider bağımlılıkları korunur; bu klasörler topluca silinmemelidir.
- Genel iletişim bağlantıları WhatsApp, telefon ve yol tarifi üzerinden çalışır. Ön kayıt Google Formlar ile çalışır. Reklam QR yönetimi ayrı Python backend modülü kullanır.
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

## Billboard QR ve reklam yönetimi

Reklam paneli (`/admin/`), kalıcı `/q/BB01`–`/q/BB11` yönlendirmeleri, SQLite migration, istatistik/dönüşüm takibi ve QR üretimi: [BILLBOARD_QR.md](BILLBOARD_QR.md).

```sh
python3 -m venv .venv
.venv/bin/pip install -r server/requirements.txt
.venv/bin/python scripts/run_billboard_dev.py
```

Aktarım paketi: [exports/billboard/kuantum-billboard-qr.zip](exports/billboard/kuantum-billboard-qr.zip). **Canlı bağlantı doğrulaması tamamlanmadı; baskı onayı yok.** `yayin/` yalnızca statik dosyaları içerir; backend ve veritabanı web köküne yüklenmez.

Ubuntu/aaPanel sunucusunda tek komutla ilk kurulum: [docs/BILLBOARD-SUNUCU-KURULUM.md](docs/BILLBOARD-SUNUCU-KURULUM.md). Betik root terminalinde elle çalıştırılır; otomatik deploy eklemez.
