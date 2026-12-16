# Siteyi düzenleme

Bu yapı mevcut HTML, CSS ve animasyonları korur. WordPress, Node.js veya yeni bir framework kurulumu gerekmez.

## Hangi dosya düzenlenir?

- Adres, telefon, e-posta, WhatsApp ve harita: `site-src/site.json`
- Üst menü ve ortak header: `site-src/partials/header.html.template`
- Ortak alt bölüm: `site-src/partials/footer.html.template`
- Ana sayfa içeriği: `site-src/pages/index.html.template`
- Diğer sayfalar: `site-src/pages/` altında aynı sayfa yolu + `.template`
- Marka renkleri: `assets/kuantum/brand-theme.css`
- Üst slider ve ders şeridi stilleri: `assets/kuantum/hero.css`
- Üst slider davranışı: `assets/kuantum/hero.js`

`{{include:header}}` ve `{{include:footer}}` ortak parçaları yerleştirir.
`{{root}}` alt klasörlerdeki bağlantıların doğru çalışması için otomatik hesaplanır.
Diğer şablon alanları `site-src/pages.json` içindeki mevcut sayfa durumlarını korur (aktif menü, görsel yükleme önceliği gibi). Bunlar normal metin düzenlemesinde değiştirilmez.

## Değişikliği uygulama

Proje klasöründe:

```sh
python3 scripts/build_site.py
python3 scripts/check_site.py
```

Ana dizindeki ve sayfa klasörlerindeki `.html` dosyaları yayımlanabilir çıktıdır. Kalıcı düzenlemeler için önce `site-src` kaynaklarını değiştirin; çıktı dosyasını doğrudan değiştirmek sonraki üretimde üzerine yazılmasına neden olur.

Yalnızca çıktıların güncel olup olmadığını kontrol etmek için:

```sh
python3 scripts/build_site.py --check
```

Önizleme:

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

## Bağımlılıklar

- Elementor 4.3.5 dinamik parçaları, aynı sürümün resmî WordPress dağıtımından tamamlandı. Ana `frontend.min.js` dosyasıyla paket sürümü birebir doğrulandı.
- Elementor Pro 3.35.1 galeri parçası, mevcut çalışma zamanı dosyasının istediği tam dosya adıyla kaynak sitenin herkese açık statik kopyasından tamamlandı.
- Bu dosyalar yerelden yüklenir. Eski kurumun API'sine veya sunucusuna çalışma zamanı bağımlılığı eklenmedi.
- Tasarım ve animasyon bağımlılıklarını topluca silmeyin; sürüm yükseltmelerini ayrı bir iş olarak değerlendirin.
- Formlar kaldırıldı; backend hazır olunca eklenecektir.

## Temiz sayfa adresleri

Üretici tüm sayfa bağlantılarını uzantısız dizin adreslerine dönüştürür:

- `9-sinif-egitim-kursu.html` kaynağı → `9-sinif-egitim-kursu/index.html` çıktısı → `/9-sinif-egitim-kursu/`
- `iletisim/index.html` kaynağı → `/iletisim/`
- Ana sayfa → `/`

Kaynak şablon adları aynı kalır. Kaynaklarda mevcut HTML bağlantıları kullanılabilir; üretici sayfa bağlantılarını, görselleri, fontları ve JavaScript varlık yollarını yeni konuma göre hesaplar. CSS ve animasyon ayarları değiştirilmez.

Eski kök `.html` dosyaları yönlendirme sayfalarıdır; silmeyin. Apache ve `mod_rewrite` destekleyen hosting için üretilen `.htaccess` dosyasını da yükleyin. Bu dosya eski `.html` ve açık `index.html` isteklerini 301 ile temiz adreslere yönlendirir. Yerel Python sunucusu `.htaccess` çalıştırmaz; eski kök adreslerdeki HTML/JavaScript yedek yönlendirmesi çalışır. Nginx gibi `.htaccess` okumayan sunucularda 301 kuralları hosting yapılandırmasına ayrıca eklenmelidir. Temiz dizin adresleri için framework gerekmez.

Cloudflare üzerinden 301 vermek için `python3 scripts/cloudflare_redirects.py > /tmp/kuantum-redirects.csv` komutuyla güncel listeyi oluşturun. Cloudflare hesabında **Bulk Redirects** altında CSV’yi bir listeye aktarın ve o listeyi kullanan kuralı etkinleştirin. Liste, bilinen eski adresleri ilgili güncel sayfaya taşır. `www` için yol ve sorgu dizesi korunur. Bu kuralın çalışması için `www` trafiği Cloudflare proxy’sinden geçmelidir. Etkinleştirdikten sonra `curl -I 'https://www.kuantumsayisalakademi.com/iletisim/?kaynak=test'` ile 301 yanıtını ve `Location` başlığını kontrol edin.

Dosyaları çift tıklamak yerine HTTP önizleme sunucusunu kullanın. Yayına yeni sayfa klasörleri ve `.htaccess` dahil tüm üretilen çıktıları birlikte yükleyin.

Adres dönüşümü regresyon kontrolü:

```sh
python3 scripts/test_clean_urls.py
```

## Performance and accessibility build

- `scripts/optimize_page.py` maps optimized images, adds dimensions and accessible link/image names, and corrects the home page heading outline without changing heading styles.
- CSS cascade order is retained in content-hashed bundles. All scripts (including inline configuration) retain their order and run with defer. Upload `assets/kuantum/generated`; do not edit its generated files.
- Original images are retained. Mapping: `site-src/image-optimizations.json`. To regenerate from originals, run `python3 scripts/optimize_images.py` from the project root (requires cwebp).
- `assets/kuantum/site-quality.css` expands pagination touch targets. The loading overlay no longer blocks the content; page animations remain enabled. `site-quality.js` corrects the dynamically created modal's ARIA role.
- Font Awesome 7.0.1 CSS/fonts are served locally with font-display:swap.
- `site-src/hosting-performance.conf` is included in the generated `.htaccess`. Apache must support mod_deflate, mod_expires/mod_headers. Nginx requires equivalent server configuration. Legacy filenames with literal version query suffixes receive proper MIME types.
- Compressed local preview: `python3 scripts/preview_site.py` at http://127.0.0.1:8081/
- `sitemap.xml` uses canonical URLs; `robots.txt` references it. Production domain: kuantumsayisalakademi.com.
- Local audit summary: `site-src/performance-audit.json`. Initial server had no gzip; final preview uses the compression configured for hosting. This is not a live PageSpeed score. LCP is still above target and needs a production retest.

## Yerel arama motoru optimizasyonu

- Sayfa başlıkları, açıklamalar, sayfa türleri ve indeks ayarları `site-src/seo.json` içindedir. Bu dosya ana sayfa, 9-12. sınıf ve YKS sayfalarına özgün Eskişehir/Odunpazarı odaklı açıklamalar sağlar.
- `aliases` aynı kursun diğer adreslerini ana kurs sayfasının canonical adresine bağlar. Ziyaretçi sayfaları korunur; site içi bağlantılar ana adreslere yönelir.
- Arama, yazar, doğrulanmamış öğretmen profili, kategori arşivleri ve aydınlatma sayfası `noindex, follow` kullanır. Robots.txt bu sayfaların taranmasını engellemez; böylece noindex etiketi okunabilir. Site haritası yalnızca 18 asıl indekslenebilir sayfayı listeler.
- `scripts/local_seo.py`, aynı `site.json` adres/telefon verilerinden LocalBusiness/EducationalOrganization, WebSite, WebPage ve BreadcrumbList JSON-LD verisi üretir. Kurs sayfalarında Course bilgisi de bulunur. Yapısal veri, zengin sonuç veya sıralama garantisi değildir.
- Çalışma saatleri, koordinatlar, yorumlar, puanlar ve Google İşletme Profili URL'si doğrulanmadığı için eklenmedi. Bu bilgiler kurum müdüründen teyit edildikten sonra hem görünen içerikle hem yapısal veriyle tutarlı olarak eklenmelidir.
- Kontrol: `python3 scripts/test_local_seo.py`. Başlık/açıklama özgünlüğü, canonical hedefleri, indeks ayarları, JSON-LD içeriği ve site haritası kontrol edilir.
- Yayın sonrasında Google Search Console alan adı doğrulaması, site haritası gönderimi ve ana/kurs/iletişim sayfalarında URL denetimi yapılmalıdır. Google İşletme Profili kaydı kurum yetkilisiyle oluşturulmalı veya mevcut kayıt doğrulanmalıdır. Gerçek kurum fotoğrafları, güncel program bilgileri ve doğal kullanıcı yorumları zamanla tamamlanmalıdır. Sahte yorum veya sıralama garantisi kullanılmaz.

## Eğitim görselleri ve güncel kurum bilgileri

- Kurumun tam adı, posta kodu ve adresi `site-src/site.json` üzerinden yönetilir. Bu bilgi ortak alt bölüm, iletişim sayfası, harita ve JSON-LD kurum verilerine birlikte yansır.
- Güncel adres: Kurtuluş Mahallesi, Yunus Emre Caddesi No:106, Kat:7, Daire:14, 26090 Odunpazarı / Eskişehir. Eski Asarcık Sokak, Doğruyol Plaza ve 8. kat ifadeleri kullanılmaz.
- Sayfalara göre eğitim görselleri `assets/kuantum/egitim-gorselleri/` altındadır. `gorsel-kaynaklari.json` boyut ve kaynak türlerini kaydeder; yeni sahneler yapay zekâ ile oluşturulmuş temsilî görsellerdir, kurumun gerçek sınıflarını veya öğrencilerini göstermez.
- 9. sınıf, 11. sınıf, mentörlük, deneme, 6 kişilik grup ve ana sayfa için altı yeni sahne vardır. 10. sınıf, 12. sınıf ve mezun YKS görselleri mevcut arşivden ayrı dosyalar olarak düzenlenmiştir.
- İlgili kursun kartı ve ayrıntı sayfasında aynı görselin kullanılması amaçlıdır. Marka logoları ve kesintisiz kayan şeridin erişilebilir kopyaları korunur. Hakkımızda sayfasındaki sekiz eğitim sahnesi birbirinden farklıdır.
- Görsel değiştirmek için ilgili şablondaki `img src` ve görsele bağlı `a href` birlikte güncellenmelidir. Yeni `srcset` yoksa eski dosyaları gösteren `srcset` bırakılmamalıdır. Resim boyutları ve `alt` metni de güncellenmelidir.
- Ders programlarının kesin saatleri, yayın anlaşmaları, danışmanlık unvanları veya başarı sayıları teyit edilmeden eklenmez. Program bilgileri 6 kişilik gruplar, birebir soru çözümü, mentörlük ve Kuantum Mobil takibi üzerinden açıklanır.


## Kurum paylaşımları ve gerçek fotoğraflar — 2 Aralık 2026

- Kullanıcının paylaştığı kurum tanıtım metinleri; 9. sınıf, deneme kulübü, mentörlük, ana sayfa ve hakkımızda içeriklerine dağıtıldı. Instagram arayüzü veya ekran görüntüsü metin yerine kullanılmaz.
- 9. sınıfın yedi ders kapsamı ana kurs şablonunda açıklanır: matematik, fizik, kimya, biyoloji, Türk Dili ve Edebiyatı, İngilizce ve Almanca. Diğer sınıfların ders kapsamına otomatik olarak genellenmez.
- Ortak dijital takip bölümü: `site-src/partials/veli-takibi.html.template`. Ana sayfa ve mentörlük sayfasında görünür.
- Ortak kütüphane, çalışma ve kantin bilgileri: `site-src/partials/kurum-olanaklari.html.template`. Ana sayfa ve hakkımızda sayfasında görünür.
- Bu bölümlerin mobil/masaüstü stilleri `assets/kuantum/academy-content.css` içindedir; mevcut slider, ders şeridi ve Elementor animasyon ayarları korunur.
- Gerçek kurum fotoğrafları `assets/kuantum/kurum-fotograflari/` altındadır. `kaynaklar.json` kaynak türünü, boyutları ve dosya doğrulama bilgisini kaydeder. Fotoğraflar içerikleri değiştirilmeden, WebP ve ekran boyutuna uygun iki çözünürlükte hazırlanmıştır.
- Yeşil sandalyeli fotoğraf sınıfı, geniş sınıf fotoğrafı etüt/çalışma alanını, dart bulunan fotoğraf mola alanını gösterir. Mola fotoğrafı kantin veya kütüphane fotoğrafı olarak adlandırılmaz.
- Galeride büyük görsel bağlantısı, küçük görsel, açıklama ve erişilebilir ad birlikte güncellenmiştir. Galeri mobilde de açıktır.
- Kuantum Mobil alanında kullanıcının sağladığı gerçek uygulama ekranı kullanılır. İndirme bağlantısı veya yeni bir giriş sistemi eklenmez.
- Koçluk, anlık veli bildirimi, yapay zekâ destekli deneme analizleri, kütüphane ve kantin bilgileri kullanıcının bu tarihte paylaştığı kurum içeriklerine dayanır. Kurumun verdiği hizmet değişirse ilgili sayfa ve ortak bölümler birlikte güncellenmelidir.

## Yayın paketi

`python3 scripts/package_site.py` yalnızca ziyaretçiye gereken dosyaları `yayin/` klasörüne kopyalar. Sunucuya bu klasörün içeriği yüklenir; `site-src` ve `scripts` yüklenmez. Kaldırılan adresler `seo.json` içindeki `aliases` ile en yakın sayfaya yönlenir.

## Ön kayıt / iletişim formu — 16 Aralık 2026

- `/on-kayit/`: Ad-soyad, Türkiye telefon numarası ve isteğe bağlı e-posta. Kesin kayıt, ödeme ve pazarlama izni oluşturmaz.
- Kaynaklar: `site-src/pages/on-kayit/`, `assets/kuantum/pre-registration.css` ve `.js`. Form verileri analitiğe, URL'ye veya tarayıcının kalıcı depolamasına yazılmaz. Bu iki sayfada analitik yüklenmez; sitenin ortak, veri toplamayan kar efekti kullanılır.
- Ön kayıt ve aydınlatma sayfaları sitenin ortak `header`/`footer` parçalarını, tema stillerini ve mobil alt gezinmesini kullanır; sayfa gezinmesi `pre-registration-navigation.js` ile çalışır. Ortak footer bu sayfalarda analitik betiğini yüklemez.
- Başvuru alıcısı yalnızca `kuantumsayisalakademi@gmail.com`. Genel kurum e-postası ve mobil uygulama gizlilik sayfası değiştirilmedi.
- Ayrı aydınlatma `on-kayit/aydinlatma/` adresindedir. Kurumun gerçek kişi/şirket unvanı, saklama süresi ve aktarım şartları doğrulanmadığından metin **taslak**, başvuru kabulü **kapalı**dır. İki sayfa hazırlık aşamasında `noindex, follow` kullanır.
- `site-src/pre-registration.json` yalnızca kamuya açık form/aydınlatma ayarlarını içerir; SMTP kimlik bilgileri ortam değişkenlerinde ve web kökü dışında tutulur. Ayar bayrağını değiştirmek tek başına formu açmaz; yayımlanmış güncel aydınlatmanın da onaylı durumda olması gerekir.
- E-posta API'si ve hosting bağlantısı ayrı kurulum gerektirir. Yalnızca `yayin/` yüklemek e-posta gönderimini açmaz. Ayrıntılar: `server/ON-KAYIT-KURULUM.md`.
- Yerel önizleme: `python3 scripts/pre_registration_server.py --with-site`, ardından http://127.0.0.1:8092/on-kayit/ . Yapılandırma eksikken form kapalıdır ve telefon alternatifi gösterir.
- Sınama: `python3 scripts/test_pre_registration.py`; izole arayüz kontrolü: `node scripts/test_pre_registration_browser.mjs` (Chrome ve Node 22+, yalnız uydurma veriler; gerçek e-posta göndermez). Ekran görüntüleri/kontrol kaydı `docs/qa/on-kayit/` altındadır.
