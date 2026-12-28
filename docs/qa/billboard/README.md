# Billboard QR doğrulama kaydı

28 Aralık 2026; yalnızca geçici yerel SQLite ve ayrı Chrome profili kullanıldı. Üretim reklam/öğrenci verisi eklenmedi. Canlı kontroller HEAD ile yapıldı; açılış istatistiği üretmez.

## Sonuçlar

- **37/37** billboard backend, güvenlik, ölçüm, dosya, yedek, QR ve Nginx kurulum testi geçti. Nginx için mevcut TLS/diğer alan adlarının korunması, tekrar çalıştırma ve hatada dosyaları geri yükleme kontrol edildi.
- **11/11** mevcut site regresyon testi geçti.
- Mevcut 24 sayfanın build kontrolünde eski çıktı yok; yerel bağlantılar ve varlık kontrolü geçti.
- Chrome: **320, 390, 1440 px** × beş yönetim ekranı = 15 taşma kontrolü geçti. Giriş, kalıcı kod korunarak düzenleme, QR ön izleme, dönüşüm formu verisinin yüklenmesi ve arşivleme kontrol edildi. JavaScript hatası görülmedi.
- Paket içindeki 11 PNG, ZXing ile gerçek kalıcı bağlantıya çözüldü; her dosya 3034 × 3034 px. SVG/PNG/PDF sayıları 11'er adet. ZIP içerikleri disk dosyalarıyla birebir aynı; CSV 11 reklam satırı içerir.
- Statik paket kontrolü: 321 herkese açık dosya; backend, testler, kaynaklar, veritabanı ve QR aktarım belgeleri pakete sızmıyor.
- **Canlı BB01–BB11: 11/11 adres 404. Baskı onayı yok.** Sunucu kurulumu ve canlı yeniden doğrulama gerekli.

## Kanıtlar

- [Tarayıcı kontrolü](browser-evidence.json)
- [Dosya ve bağımsız QR çözüm kontrolü](artifact-evidence.json)
- [Backend test çıktısı](backend-tests.txt)
- [Mevcut site regresyon çıktısı](site-regression-tests.txt)
- [Canlı HEAD kontrolü](../../../exports/billboard/live-verification.json)
- [Masaüstü genel bakış](overview-1440.png)
- [Mobil genel bakış](overview-390.png)
- [Masaüstü QR listesi](ads-1440.png)
- [Mobil reklam detayı](detail-390.png)
- [Masaüstü oluşturma formu](create-1440.png)

Tekrar çalıştırma komutları ve canlı kurulum adımları kökteki [BILLBOARD_QR.md](../../../BILLBOARD_QR.md) dosyasındadır. Ekran görüntülerinde gerçek olmayan etkileşim gösterilmez; ilk kampanya verileri sıfırdır. Tarayıcıdaki düzenleme/arşivleme işlemleri yalnızca geçici test veritabanındadır.
