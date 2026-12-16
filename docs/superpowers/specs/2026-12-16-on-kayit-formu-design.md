> Bu ilk API/SMTP taslağı artık kullanılmıyor. Kullanıcının seçimiyle Google Formlar ve özel bağlı Google E-Tablolar listesine geçildi. Güncel kullanım: `docs/ON-KAYIT-YONETIM.md`.

# Ön kayıt / iletişim talebi sayfası

Durum: Kullanıcı başvuru alıcısını `kuantumsayisalakademi@gmail.com` olarak doğruladı. İstenen sayfa yerelde hazırlanacak. Veri sorumlusunun resmî kimliği ve gönderim sunucusu tamamlanana kadar canlı başvuru kabulü kapalı kalacak. Bu eksikler sayfanın görünümünün hazırlanmasını engellemiyor.

## Amaç

Kuantum Sayısal Akademi için mobil uyumlu, ad-soyad ve iletişim bilgileriyle bir ön kayıt talebi oluşturan yeni sayfa hazırlanacak. Form kesin kayıt, kontenjan garantisi, eğitim sözleşmesi veya ödeme işlemi oluşturmayacak. Sayfada bu ayrım açıkça yazacak.

## Mevcut yapı ve tasarım kararı

Site Python ile üretilen statik HTML/CSS/JavaScript kullanıyor. Kaynak şablonlar `site-src/pages/`, ortak parçalar `site-src/partials/` altında. Başvuru kabul eden bir API veya sunucu uygulaması bulunmuyor. Yeni sayfa aynı üretim ve yayın paketine dahil edilecek; tasarım mevcut lacivert, altın ve sıcak beyaz renkleri, yerel marka görsellerini ve yazı tiplerini kullanacak. Yeni framework gerekmiyor.

Yeni adres önerisi: `/on-kayit/`. Ön kayda özel ayrı aydınlatma adresi: `/on-kayit/aydinlatma/`. Mevcut mobil uygulama gizlilik politikası, bu formun aydınlatması yerine kullanılmayacak.

Mevcut `header` ve `footer` ortak parçaları, EduSmart/Elementor tema stilleri, DM Sans ve krem/lacivert marka teması kullanılır. Ayrı bir sayfa kabuğu oluşturulmaz. Referans kayıt sayfasında menü yüksekliği mobilde yaklaşık 94 px, masaüstünde 121 px; ana başlık 32/48 px olarak ölçüldü. Masaüstünde mevcut iletişim kutusu dilinde açıklama ve form iki sütun; mobilde form açıklama kutusundan önce, alanları tek sütun olacak. Ortak mobil alt gezinme de korunur. Büyük reklam görseli yerine ilk ekranda başvuru amacı ve form görünecek. Formdan siteye geri dönülebilecek.

## Yaklaşımlar

1. **Güvenli sunucu üzerinden kurum e-postasına teslim:** Önerilen seçenek. Ziyaretçi formu sayfadan gönderir; teslim kabul edilmeden başarı gösterilmez. Uygun barındırma, e-posta gönderim bağlantısı ve ilgili veri aktarımı bilgileri netleştirilmeli.
2. **Mevcut kurum API'si veya yönetim paneli:** Kullanıcı çalışır bir uç nokta ve erişim sözleşmesi sağlarsa aynı arayüz bu sisteme bağlanabilir. Projede böyle bir bağlantı tespit edilmedi.
3. **Önce sayfa, ardından gönderim bağlantısı:** Görünüm ve aydınlatma taslağı hazırlanabilir; bağlantı tamamlanana kadar gerçek kişisel veri kabul edilmez ve gönderilmiş gibi başarı gösterilmez.

Kullanıcı başvuruların Gmail adresine ulaşacağını bildirdi; e-posta teslimi esas alınacak. Alıcı adresinin yazımı, gönderim sunucusu ve kullanılan e-posta hizmetinin veri aktarımı şartları doğrulanmalı. WhatsApp veya `mailto:` üzerinden otomatik aktarım bu formun teslim yöntemi olarak varsayılmayacak.

## Alanlar ve kullanıcı akışı

- Başvuranın ad ve soyadı: zorunlu; görünür etiket ve `autocomplete="name"`.
- Telefon: zorunlu; `type="tel"`, telefon klavyesi ve biçim yardımı. Girilen değer kullanıcıya açıklanmadan değiştirilmez; ulusal/uluslararası biçim doğrulanır.
- E-posta: isteğe bağlı; `type="email"`, `autocomplete="email"`.
- 18 yaşından küçük öğrenci için veli/yasal temsilcinin kendi iletişim bilgileriyle başvurması istenecek. Çocuğun kimlik belgesi, sağlık verisi veya doğum tarihi toplanmayacak.
- Aydınlatma metni form gönderilmeden erişilebilir olacak. Okundu bilgisinin alınması, açık rıza ile karıştırılmayacak. Hukuki sebep netleştirilmeden genel veya zorunlu bir açık rıza metni uydurulmayacak.
- Pazarlama izni, ödeme, dosya yükleme ve serbest metin alanı eklenmeyecek.
- Gönderim düğmesi: “Ön kayıt talebimi gönder”. Başarı mesajı yalnızca talebin alındığını ve kurumun geri dönüş yapacağını söyleyecek; kesin kayıt onayı vermeyecek.

## Aydınlatmanın gerçek veri akışıyla eşleşmesi

Aydınlatma; veri sorumlusunun tam kimliği, iletişim bilgileri, işlenen veri kategorileri, amaç ve somut hukuki sebep, veri toplama yöntemi, gerçek alıcı/hizmet sağlayıcı grupları, varsa yurt dışı aktarımı, saklama/silme yaklaşımı ve KVKK m.11 hakları ile başvuru yöntemini kapsayacak.

Projede kurumun adı ve iletişim bilgileri mevcut; sahibi olan gerçek kişi veya şirketin tam resmî unvanı doğrulanmadı. Kullanıcının doğruladığı başvuru alıcısı `kuantumsayisalakademi@gmail.com`. Saklama süresi ve hizmet sağlayıcıların konumu hakkında doğrulanmamış taahhüt yazılmayacak. “KVKK onaylı”, “tam uyum garantisi” veya “veriler kesinlikle yurt dışına çıkmaz” ifadeleri kullanılmayacak.

Sayfada form verileri URL sorgularına, tarayıcı kalıcı depolamasına, analitik olaylarına veya günlük çıktısına yazılmayacak. Form alanlarını izleyen analitik kodu yüklenmeyecek. Sunucu bağlantısı seçilirse sunucu doğrulaması, alan/uzunluk sınırları, aynı kaynak kontrolü, istek limiti ve e-posta başlığı enjeksiyonuna karşı koruma uygulanacak. Gizli anahtarlar HTML veya yayın paketine eklenmeyecek.

## Erişilebilirlik ve kontrol durumları

Hedef genişlikler: 360, 390 ve 1440 piksel. Dar ekranda yatay kayma olmayacak; metin büyütüldüğünde içerik yeniden akacak. Alanların görünür etiketleri, en az 44 piksel dokunma hedefleri, görünür klavye odağı ve yeterli kontrastı bulunacak. Aydınlatma bir modal yerine kalıcı bağlantıyla açılabilecek; girilen veriler kaybolmayacak.

- Boş: Açıklayıcı etiketler; hangi alanların zorunlu olduğu görünür.
- Doğrulama hatası: Alanla ilişkili metin; ilk hataya odak; yalnız renkle anlatım yok.
- Gönderiliyor: İlerleme bilgisi; mükerrer gönderim engellenir.
- Teslim hatası: Başarısızlığın açık ifadesi; tekrar deneme ve telefonla ulaşma yolu; form değerleri yalnız mevcut sayfada korunur.
- Başarı: Sunucu tarafından kabul edilen talep; kesin kayıt olmadığı tekrar belirtilir.
- Bağlantı eksik: Gerçek veri kabul edilmez; sahte başarı veya sahte kayıt numarası üretilmez.

## Doğrulama ve yayın sınırı

Kaynak üretimi, site kontrolleri ve mevcut SEO/adres testleri çalıştırılacak. Yeni formun doğrulama, teslim hatası, çift gönderim ve başarı davranışları gerçek kişisel veri kullanılmadan sınanacak. Mobil ve masaüstü görünüm ekran görüntüleriyle incelenecek. Canlı teslim bağlantısı ve aydınlatma için eksik kurum bilgileri tamamlanmadan kişisel veri toplayan yayın etkinleştirilmeyecek.

## Resmî referanslar

- KVKK Aydınlatma Yükümlülüğü: https://www.kvkk.gov.tr/Icerik/2033/Aydinlatma-Yukumlulugu-
- Aydınlatma ve açık rızanın ayrılması, 18.02.2026 tarihli 2026/347 sayılı ilke kararı: https://www.kvkk.gov.tr/Icerik/8710/veri-sorumlulari-tarafindan-acik-riza-ve-aydinlatma-metinlerinin-ayri-ayri-duzenlenmesi-gerektigi-hakkinda-kisisel-verileri-koruma-kurulunun-18-02-2026-tarihli-ve-2026-347-sayili-ilke-kararina-iliskin-kamuoyu-duyurusu
