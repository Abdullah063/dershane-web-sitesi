# Yerel ön kayıt kontrolleri

`evidence.json` ve PNG dosyaları izole bir başsız tarayıcıda, geçici profil ve uydurma verilerle üretilmiştir. Kullanıcının Chrome profili veya gerçek e-posta servisi kullanılmaz. Başarı ekranındaki `ON-ABCDEF123456` yalnızca bir test yanıtıdır; gerçek başvuru numarası değildir.

- `form-360.png`, `form-390.png`, `form-1440.png`: API hazır varsayılan yerel arayüz görünümü; canlı kabul açık anlamına gelmez.
- `validation-390.png`: Eksik alanlar için metinli hatalar ve ilk alana odak.
- `delivery-error-390.png`: Teslim başarısızken değerler korunur; sahte başarı yok.
- `success-390.png`: Geçerli kabul yanıtından sonra kesin kayıt iddiası içermeyen başarı görünümü.
- `closed-390.png`: Gerçek mevcut yapılandırmanın davranışı; alanlar ve gönderim kapalı, telefon alternatifi var.
- `notice-320.png`: Dar ekranda ayrı aydınlatma taslağı; uzun metin/sürüm satırı yatay taşmaz.

Görsel inceleme sırasında mobil başlıktaki eksik boşluk ve giriş sınırlarının kontrastı düzeltildi. Son renk hesapları ana metin için 10,35:1, düğme için 16,51:1, giriş sınırı için 3,65:1 düzeyindedir. Bunlar tüm site için erişilebilirlik sertifikasyonu değildir.

Bağımsız kod incelemesinde bulunan yanıt gövdesi zaman aşımı eksikliği düzeltildi. Tarayıcı testi, başlıklar geldikten sonra yanıtın takılması durumunu da gerçek e-posta göndermeden sınar.

Gerçek SMTP/Gmail teslimi, hosting ters vekili ve kurumun hukuki/idari uygunluğu henüz doğrulanmadı. Resmî veri sorumlusu bilgileri tamamlanmadan form etkinleştirilmez.

## Proje tasarımına uyarlama

Kullanıcının tasarım geri bildirimi üzerine ayrı sade menü/alt bilgi kaldırıldı. Sayfalar artık gerçek `header` / `footer` ortak parçalarını ve mevcut tema CSS'ini kullanıyor. Referans kayıt sayfasındaki 94/121 px menü ve 32/48 px başlık ölçüleri temel alındı; `updated-390.png` / `updated-1440.png` normal ilk ekran görünümleridir. Tam sayfa çekimlerde sabit alt gezinmenin ilk viewport yüksekliğinde görünmesi ekran görüntüsü yönteminin sonucudur.

Krem başlık, DM Sans, lacivert iletişim kutusu ve mevcut mobil alt gezinme kullanılır. Mobilde form önce gelir. Açılır menü, alt menü taşması ve Escape ile kapatma kontrol edilir. Ortak footer kullanılsa da bu iki sayfada analitik yüklenmez. Eksik ikon fontuna bağımlılık yerine yerel satır içi SVG kullanılır.

## Ön kayıt kısayolu ve kar efekti

Üst menüde Instagram simgesinin yerinde, bütün sayfalarda görünen “Ön Kayıt” bağlantısı bulunur. Mobilde en az 44 px yüksekliği korunur; 320 px ekranda logo ve menüyle birlikte sığar. Ortak mevsimsel kar efekti ön kayıt ve aydınlatma sayfalarına da eklenmiştir. Kar katmanı tıklamaları engellemez; azaltılmış hareket tercihiyle gizlenir. Form alanlarını okumaz, ağ isteği oluşturmaz ve analitik yüklemez.

Son kontrol: Ana sayfa ve ön kayıt sayfasında 320/390/1100/1440 px genişliklerinde kısayol görünür ve tıklanabilir; logo ile çakışmıyor. `snow-390.png` ve `snow-1440.png` normal hareket tercihiyle kar efektini gösterir. Azaltılmış hareket tercihiyle gizlenmesi ayrıca doğrulandı.

Buton belirginliği: Altın geçişli zemin, koyu çerçeve, hafif gölge ve kalın büyük harf kullanılır. Masaüstü yüksekliği 50 px, mobil yüksekliği 46 px. Son yerleşimde görünür menü bağlantılarıyla çakışmadığı ve tıklanabildiği de kontrol edildi.
