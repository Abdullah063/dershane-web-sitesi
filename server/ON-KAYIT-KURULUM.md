# Ön kayıt formunu etkinleştirme

Sayfa: `/on-kayit/`. Ayrı aydınlatma: `/on-kayit/aydinlatma/`.
Kullanıcının doğruladığı tek başvuru alıcısı: **kuantumsayisalakademi@gmail.com**.

## Şu anki durum

Sayfa ve e-posta teslim API'si hazırlandı; gerçek başvuru kabulü kapalıdır.
Resmî veri sorumlusu unvanı, saklama süresi, gerçek hizmet sağlayıcılar ve uygulanabilir aktarım şartları henüz doğrulanmadı. E-posta gönderim hesabı yapılandırılmadı. Hiçbir gerçek başvuru veya test e-postası gönderilmedi.

Mevcut mobil uygulama gizlilik politikası değiştirilmedi; ön kayıt için ayrı taslak hazırlandı. Aydınlatmayı okundu işaretlemesi açık rıza değildir. Form pazarlama izni toplamaz.

## Yayın öncesinde tamamlanacak bilgiler

1. `site-src/pre-registration.json`: Kurumu işleten gerçek kişi veya tüzel kişinin **tam resmî unvanı**, kurumun belirleyeceği saklama süresi ve gerçek aktarım açıklaması doldurulmalı.
2. `site-src/pages/on-kayit/aydinlatma/index.html.template`: Kurumun hukuk değerlendirmesine göre metin son hâline getirilmeli. Taslak uyarısı ve taslak ifadeleri kaldırılmalı; işleme amaçları somut hukuki sebeplerle eşleştirilmeli; başvuru yolları ve gerçek veri akışı açıklanmalı. Gmail alıcısı ve diğer altyapılar bakımından KVKK m.9 aktarım şartlarının ayrıca sağlanması gerekir. Bir onay kutusu bu şartların yerine geçmez.
3. Metin gerçekten tamamlanıp kurum tarafından uygun bulunduğunda şablondaki `data-notice-state="draft"`, `approved` yapılmalı; JSON'daki `legal_approved` ve `enabled` ancak bu aşamada `true` olmalı. Bu değerleri değiştirerek hukuki uygunluk elde edilmiş olmaz.
4. Statik site yeniden üretilmeli. API, yayımlanan aydınlatma dosyasının onaylı durumunu ve güncel sürümünü de kontrol eder; yalnızca yapılandırma bayrağını değiştirmek başvuru kabulünü açmaz.

## E-posta ve sunucu bağlantısı

`on-kayit.env.example` içindeki değişkenleri web kökünün dışında, yalnız servis kullanıcısının okuyabildiği bir ortam dosyasında tanımlayın. Gerçek şifreleri sohbet, HTML, JavaScript, Git veya `yayin/` içine koymayın. Standart hesap parolası yerine sağlayıcının desteklediği güvenli uygulama/SMTP kimlik bilgilerini kullanın.

API yalnızca TLS kullanan 465 veya STARTTLS kullanan 587 portunu destekler. Alıcı, tarayıcıdan gönderilen bir alanla değiştirilemez. SMTP sunucusunun kabul etmediği talep başarı olarak gösterilmez. SMTP kabulü, mesajın alıcı kutusunda sonradan spam olarak sınıflandırılmayacağını garanti etmez.

API'yi servis yöneticisiyle ve özel ortam dosyasıyla başlatın:

```sh
python3 scripts/pre_registration_server.py --port 8092
```

Bu bir loopback API'sidir; doğrudan internete açılmamalıdır. Statik dosyalar mevcut hosting üzerinden sunulur. Hosting yönetimi `/api/on-kayit` ve `/api/on-kayit/status` yollarını `127.0.0.1:8092` adresine yönlendirmelidir. Mevcut hosting Python servisi / ters vekil desteklemiyorsa bu API'nin uygun bir sunucuda çalıştırılması ve aynı kaynak yönlendirmesinin ayrıca kurulması gerekir; yalnız `yayin/` yüklemek e-posta gönderimini etkinleştirmez.

Üretim ters vekili HTTPS, istek gövdesi ve bağlantı/istek sınırları uygulamalıdır. İstek gövdesi en fazla 4096 bayt; işlem zaman aşımı 30 saniye veya ihtiyaca uygun sınırlı bir süre olmalıdır. API'nin kendi sınırı kaynak başına 60 saniyede bir, saatte 5; servis genelinde saatte 40 gönderim denemesidir. Bu sayaçlar süreç belleğindedir; birden çok süreç çalıştırılacaksa ortak bir sınırlandırma katmanı kullanılmalıdır. Servis yeniden başlatıldığında sayaçlar sıfırlanır.

Gerçek istemci IP'si kullanılacaksa `ON_KAYIT_TRUSTED_PROXY` yalnızca API'nin doğrudan karşısındaki güvenilen vekil adresini göstermelidir. Vekil `X-Real-IP` başlığını kendisi yazmalı; ziyaretçinin sağladığı başlığa güvenilmemelidir. Cloudflare arkasındaki gerçek IP yapılandırması hostingin güvenilir ağ listesine göre yapılmalıdır.

Kurum e-posta hesabında MFA, sınırlı erişim, çalışan ayrılınca yetki iptali ve e-posta/yedek silme süreci ayrıca düzenlenmelidir. API dosyaları yayın paketine dahil edilmez; SMTP sırları web üzerinden erişilebilir değildir.

## Yerel kontrol

```sh
python3 scripts/build_site.py
python3 scripts/check_site.py
python3 scripts/test_pre_registration.py
python3 scripts/test_local_seo.py
python3 scripts/test_clean_urls.py
python3 scripts/pre_registration_server.py --with-site
```

Yerel sayfa: http://127.0.0.1:8092/on-kayit/

Yapılandırma eksikken alanlar ve gönderim kapalı kalır; ziyaretçiye telefon alternatifi gösterilir. Arayüzün hata/başarı testleri yalnız test ağı taklitleri ve uydurma bilgilerle yapılır. Gerçek kişisel veri girilmez.

İki yeni sayfa taslak oldukları için `noindex, follow` kullanır; mevcut 18 sayfalık site haritası korunur. Başvuru sayfasının indekslenmesi istenirse nihai yayında SEO ayarı ayrıca değiştirilebilir; aydınlatma metni taranabilir kalır.

## Kontrol sınırları

Yerel testler API doğrulamasını ve tarayıcı durumlarını sınar. Canlı SMTP teslimi, gerçek Gmail kutusuna ulaşma, hosting ters vekili, kurumun hukuk değerlendirmesi ve veri saklama/silme uygulaması henüz doğrulanmadı. “KVKK onaylı” veya tam hukuki uygunluk iddiası yapılmaz.
