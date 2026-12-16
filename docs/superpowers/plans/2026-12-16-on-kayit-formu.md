> Bu ilk API/SMTP taslağı artık kullanılmıyor. Kullanıcının seçimiyle Google Formlar ve özel bağlı Google E-Tablolar listesine geçildi. Güncel kullanım: `docs/ON-KAYIT-YONETIM.md`.

# Ön Kayıt Formu Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Mobil uyumlu ön kayıt sayfası, ayrı aydınlatma taslağı ve güvenli e-posta teslim bağlantısı hazırlamak.

**Architecture:** Mevcut statik üreticiye iki sayfa eklenir. Form aynı kaynakta çalışan küçük bir Python API'sine JSON POST yapar; API yalnızca sabit kurum adresine TLS kullanan SMTP ile teslim eder. Hukuki bilgiler ve SMTP tamamlanmadan API gerçek veri kabul etmez.

**Tech Stack:** HTML, CSS, JavaScript; Python standart kitaplığı; mevcut statik site üreticisi.

**Spec:** `docs/superpowers/specs/2026-12-16-on-kayit-formu-design.md`

## Global Constraints

- Alıcı: `kuantumsayisalakademi@gmail.com`; ziyaretçinin verisi alıcı seçemez.
- Alanlar: ad-soyad, Türkiye telefon numarası, isteğe bağlı e-posta; kimlik/sağlık/serbest metin yok.
- Kesin kayıt, ödeme veya kontenjan garantisi yok; resmî KVKK onayı iddiası yok.
- Resmî veri sorumlusu kimliği, saklama süresi, aktarım açıklaması ve SMTP eksikse başvuru kabulü kapalı.
- Form alanları analitik, URL veya tarayıcı kalıcı depolamasına yazılmaz.

## Review Focus

- Yanlış/eksik altyapıda sahte başarı verilmemesi.
- HTML/e-posta başlığı enjeksiyonu ve aşırı uzun veya beklenmeyen alanların reddi.
- Başka bir kaynaktan POST ve mükerrer/yoğun gönderimlerin reddi.
- Mobil klavyede, uzun etiketlerde ve klavye odağında taşma/erişim sorunu olmaması.
- E-posta teslim hatasında veya aydınlatma sürümü değiştiğinde talebin kabul edilmiş sayılmaması.

## Task 1: Sayfalar ve aydınlatma taslağı

**Files:** `site-src/pages/on-kayit/index.html.template`, `site-src/pages/on-kayit/aydinlatma/index.html.template`, `assets/kuantum/pre-registration.css`, `assets/kuantum/pre-registration.js`, `site-src/pre-registration.json`, üretici/SEO/sayfa manifestleri ve kayıt sayfasındaki bağlantı.

- [x] Mevcut marka renkleri ve yerel yazı tipleriyle kısa form ve ayrı aydınlatma hazırlansın.
- [x] Görünür etiketler, dokunma alanları, hata özeti ve durum bildirimleri uygulansın.
- [x] Bağlantı veya hukuki bilgi eksikse gönderim kapalı kalsın; ziyaretçiye telefon alternatifi verilsin.

## Task 2: Kontrollü e-posta API'si

**Files:** `scripts/pre_registration_server.py`, `scripts/test_pre_registration.py`, `server/on-kayit.env.example` ve kurulum notları.

**Interfaces:** `GET /api/on-kayit/status` → `{ready, notice_version}`; `POST /api/on-kayit` → `{accepted:true, receipt_id}` veya anlamlı hata kodu. Gerçek başvuru yalnızca yapılandırma hazırsa kabul edilir.

- [x] Eksik yapılandırma, alan doğrulaması, başka kaynak, eski aydınlatma sürümü ve SMTP hatası için testler yazılsın ve önce hata verdiği görülsün.
- [x] Aynı kaynak/JSON/boyut kontrolü, sabit alıcı, TLS, sınırlı istek sayısı ve hassas veri yazmayan hata davranışı uygulansın.
- [x] Standart kitaplık testleri geçsin; gerçek kişisel veri veya gerçek e-posta gönderimi kullanılmasın.

## Task 3: Üretim ve görünüm kontrolü

- [x] Site üretimi, bağlantı ve mevcut SEO/adres testleri geçsin.
- [x] 360, 390 ve 1440 pikselde görünüm; boş, hatalı, bekleyen, başarısız ve başarılı gönderim durumları yerelde test edilsin.
- [x] Ekran görüntüleri ve kontrol sonuçları kaydedilsin; canlı gönderim için kalan eksikler açıkça bildirilsin.

## Sonuç ve sınırlar

Yerel uygulama, 9 API testi, 6 adres/üretim testi, 2 SEO testi ve yalıtılmış mobil/masaüstü akış kontrolleri tamamlandı. Canlı yayın veya gerçek e-posta teslimi yapılmadı; veri sorumlusu kimliği, saklama/aktarım koşulları ve SMTP bağlantısı eksik olduğu için başvuru kabulü kapalı kalıyor.
