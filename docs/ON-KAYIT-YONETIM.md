# Ön kayıt listesini kullanma

Ön kayıt sayfası, kurumun **kuantumsayisalakademi@gmail.com** hesabında oluşturulan Google Formu gösterir. Bu statik sitenin kendi sunucu uygulaması, e-posta gönderme servisi veya veritabanı yoktur.

## Başvuruları görme

1. Kurumun Google hesabıyla [Google Formlar](https://docs.google.com/forms/) sayfasını açın.
2. **Kuantum Sayısal Akademi - Ön Kayıt Talepleri** formunu seçin.
3. **Yanıtlar → E-Tablolar'da göster** düğmesini kullanın.
4. **Kuantum Sayısal Akademi - Ön Kayıt Talepleri (Yanıtlar)** dosyasında zaman, ad-soyad, telefon ve beyanı görün. Kişileri listedeki telefonlardan arayın.

Form ve bağlı e-tablo aynı kurum hesabına aittir. E-tablonun **yalnızca bana özel** olduğu kontrol edildi. Katılımcıların sonuç özetini görmesi kapalıdır. Yanıt dosyasını **web'de yayımlamayın** ve genel erişimini **bağlantıya sahip herkes** yapmayın. Katılımcı formunun herkese açık olması, kayıt listesinin herkese açık olması demek değildir.

## Form ayarları

Ad-soyad ve telefon zorunludur. Telefon alanı Türkiye numarası biçimini denetler. Yetişkin/veli başvurusu ve aydınlatmanın okunduğu beyanı zorunludur. E-posta, kimlik belgesi, ödeme ve sağlık bilgisi alınmaz. Google hesabıyla giriş ve tek yanıt zorunluluğu kapalıdır; taslak yanıtların otomatik kaydı kapalıdır. Gönderimden sonra yalnız ön kayıt talebinin kaydedildiği bildirilir.

Alanları veya kabul durumunu değiştirmek için formu bu hesapta düzenleyin. Katılımcı URL'si değişmedikçe siteyi yeniden üretmek gerekmez. Formu geçici kapatmak için Google Formlar'ın yayın/kabul ayarlarını kullanın.

## Silme ve kurum bilgileri

Bir kaydı silmek gerektiğinde hem **Formlar yanıtını** hem **bağlı e-tablo satırını** ele alın; bir taraftaki silme diğer kopyayı otomatik kaldırmaz. Saklama/silme takvimini kurum belirlemelidir. Gerçek veri sorumlusu kişi/tüzel kişi kimliği ve Google hizmetleri bakımından hukuki aktarım şartları kurumun sorumluluğundadır; site hazırlanması veya bir kutunun işaretlenmesi tek başına KVKK uygunluğu onayı değildir.

Kullanıcının bildirdiği başvuru/irtibat kişisi **Mehmet Serif Bozaslan — Kurum Merkezi Müdürü** olarak aydınlatmaya işlendi. Müdürlük unvanı tek başına işletmenin hukuki veri sorumlusu kimliği olarak varsayılmadı.

## Teknik bağlantı ve kontrol

Herkese açık katılımcı URL'si `site-src/pre-registration.json` içindedir. Düzenleme/e-tablo bağlantıları ziyaretçiye gönderilen HTML'e konmaz. Form sayfası iframe ve ayrı sekme bağlantısıyla çalışır; SMTP, API anahtarı, yerel kayıt dosyası veya üçüncü taraf gönderim JavaScript'i yoktur.

**16 Aralık 2026:** Kurumun herkese açık telefon numarasıyla, **TEST KAYDI - Lutfen aramayin** isimli bir kontrol yanıtı gönderildi. Önce geçersiz telefonun ve eksik beyanın reddi, sonra Google onay ekranı ve aynı yanıtın özel e-tabloya yazılması Chrome üzerinden görüldü. Bu satır gerçek bir öğrenci başvurusu değildir. Test satırı silinmedi; talep eden kurum hesabında görünürdür.
