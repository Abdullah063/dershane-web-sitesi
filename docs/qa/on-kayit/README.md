# Google Formlar ön kayıt kontrolü

Güncel uygulama, sitenin mevcut menü/alt bilgi ve kar efekti içinde gerçek yayımlanmış Google Formu gösterir. Eski Python/SMTP servisi ve taklit başarı/numara akışı kaldırıldı.

- `form-360.png`, `form-390.png`, `form-1440.png`: Gerçek katılımcı formunun statik sayfaya yerleştirilmesi; etiketli iframe ve doğrudan form bağlantısı.
- `form-bottom-390.png`: Mobilde formun beyan/gönderim bölümünün görünümü.
- `updated-390.png`, `updated-1440.png`: İlk ekran; ortak site görünümü ve altın başvuru butonu.
- `snow-390.png`, `snow-1440.png`: Kar katmanı tıklamaları engellemiyor.
- `blocked-390.png`: Üçüncü taraf iframe engellense de doğrudan form/telefon bağlantıları duruyor.
- `notice-320.png`: Google Formlar/E-Tablolar veri akışını açıklayan aydınlatmanın dar görünümü.

`node scripts/test_pre_registration_browser.mjs` yalıtılmış bir Chrome profili kullanır; yeni bir başvuru göndermez, kullanıcı profiline erişmez. Sitenin `/api/` çağrısı yapmadığını, sayfa ve aydınlatmanın dar ekranda taşmadığını, mobil menüyü ve alternatif bağlantıları kontrol eder.

16 Aralık 2026'da kurumun kendi Chrome profilinde ayrıca gerçek uçtan uca kontrol yapıldı: Geçersiz telefon ve eksik beyan reddedildi. **TEST KAYDI - Lutfen aramayin** ve kurumun herkese açık telefonu ile gönderilen tek yanıt için Google onay ekranı ve özel e-tabloda aynı isim/telefon satırı görüldü. Bu test kaydı silinmedi. E-tablo **yalnızca bana özel**, katılımcı sonuç özeti kapalıdır.

Bu kontroller teknik akışı doğrular; kurumun hukuki/idari uygunluğuna dair sertifikasyon değildir. İşletmenin resmî veri sorumlusu kimliği, aktarım şartları ve saklama/silme takvimi kurum tarafından belirlenmelidir. Kullanıcının verdiği **Mehmet Serif Bozaslan — Kurum Merkezi Müdürü** bilgisi irtibat kişisi olarak yazıldı.
