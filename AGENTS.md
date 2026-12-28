# Kuantum tanıtım sitesi

Bu klasör `uygulam/web/` bağımsız Git deposudur. Mobil (`../mobil`) ve Java backend/personel paneli (`../backend`) ayrı depolardır. Üst klasördeki AGENTS.md ortak düzeni açıklar.

- Statik HTML/CSS/JS kaynakları `site-src/`; kalıcı sayfa düzenlemeleri burada yapılır.
- `python3 scripts/build_site.py --check`, `python3 scripts/check_site.py` ile doğrula.
- Mevcut Google Formlar ön kayıt akışını ve statik sayfaları koru. Web sitesi eğitim kayıtlarını veya hesapları doğrudan açmaz.
- Reklam yönetiminin ana uygulaması artık Java backend ve `../backend/design/admin-preview/` personel panelidir. Yeni yönetim özelliklerini burada ikinci bir Python paneline ekleme.
- `server/billboard/` eski Python sistemini kayıpsız aktarım ve geri dönüş için korur. Veriler aktarılıp canlı yönlendirme doğrulanmadan eski veritabanı, görseller veya servis silinmez.
- `/q/BB01`–`/q/BB11` kalıcı domain bağlantıları değişmez. Arşivli kodlar yeniden kullanılamaz. Canlı doğrulama ve fiziksel prova olmadan baskı onayı verilmez.
- `scripts/export_billboard_to_panel.py` salt okunur SQLite aktarımı yapar. Parola, IP ve geçici koruma anahtarları aktarılmaz. Çıktı özel dizinde tutulur; Git'e veya web köküne konmaz.
- Sunucu geçişi yalnız backend dalı açıkça canlıya alındıktan ve mevcut panelde kayıtlar hazırlandıktan sonra `server/deploy/connect-panel.sh` ile elle yapılır.
- Bu web deposunda sunucu güncellemesi manuel `git pull` ile yapılır; backend'in main push'u ise otomatik canlıya çıkabilir. Backend AGENTS.md kuralını ayrıca uygula.
- .env, parolalar, canlı SQLite/JSON aktarımları, yüklenen fotoğraflar ve anahtarlar Git'e girmez.
