# Pusula Lounge — SEO, GEO ve Tıklama Oranı (CTR) Optimizasyonu

**Tarih:** 30 Kasım 2026  
**Kapsam:** Arama sonucu görünümü (favicon, site adı, fiyat ve saat odaklı snippet'ler), yapılandırılmış veri (`priceRange`, `alternateName`, `logo`), ana sayfa `<h1>` metin ayrımı ve AI arama keşfi (`llms.txt`).

## Araştırma Bulguları ve Yapılan İyileştirmeler

1. **Google Arama Sonucu Favicon Seti (CTR ve Marka Güveni):**
   - Canlı sitede `/favicon.ico` 404 dönüyordu ve tek ikon olarak ince hatlı, `?v=` sorgu parametreli `/assets/pusula-amblem.png` kullanılıyordu.
   - Resmî logodaki pusula + "P" amblemi 16px ve 48px ölçekte okunabilir olacak şekilde kare biçimde hazırlandı; kök dizine sabit URL'li `/favicon.ico` (16/32/48px), `/favicon-96x96.png`, `/favicon-192x192.png` ve `/apple-touch-icon.png` (180x180) eklendi. Tüm 47 HTML sayfasının `<head>` bölümü sorgu parametresiz sabit bağlantılarla güncellendi.

2. **Site Adı ve Marka Sinyalleri (`WebSite` + `Restaurant` Schema & `<h1>`):**
   - `WebSite` düğümüne `alternateName: ["Pusula Lounge Taksim", "pusulalounge.com"]` eklendi.
   - `Restaurant` düğümüne canlı menüden otomatik türetilen `priceRange: "₺250–₺3000"` ve `512x512` yüksek çözünürlüklü `/assets/pusula-lounge-logo-512.png` eklendi.
   - Ana sayfa `<h1>` içindeki bitişik `<span>` yapısı nedeniyle metin çıkarıcıların `PUSULALOUNGE` olarak okuduğu başlığa görsel düzeni bozmadan boşluk eklendi (`PUSULA LOUNGE`).

3. **Fiyat, Sınırsız Çay ve Saat Odaklı Snippet Optimizasyonu (13 Temel Sayfa):**
   - `scripts/build_search_appearance.py` ile TR, EN, RU ve AR dillerindeki 13 yüksek niyetli giriş sayfasının (ana sayfalar, menüler, kahvaltı açılış sayfaları, konum sayfaları ve porsiyon/fiyat rehberleri) `<title>`, `meta description`, Open Graph, Twitter ve `WebPage` JSON-LD alanları güncellendi.
   - `/kahvalti/` ve `/en/breakfast/` başlıklarına doğrudan iki kişilik serpme Van kahvaltısı fiyatı (`1.500 TL` / `1,500 TL`) eklendi.
   - Tüm fiyat, sınırsız çay ve saat (`08:00–17:00`, `24 saat`) iddiaları derleme sırasında doğrudan menü verisinden hesaplanıyor ve ilgili sayfanın görünür metninde bulunduğu doğrulanıyor.

4. **GEO / AI Arama Erişilebilirliği (`llms.txt`):**
   - Kök dizine gerçek adres, telefon, Google Maps bağlantısı, güncel menü fiyatları, servis saatleri ve 18 temel sayfa bağlantısını içeren `llms.txt` dosyası otomatik üretim hattına eklendi.
   - `robots.txt` tüm standart arama ve AI arama tarayıcılarına (`OAI-SearchBot` dahil) açık durumda tutuldu.

## Doğrulama

- `scripts/build_release.py .` iki kez çalıştırılarak tam idempotency doğrulandı.
- `check_tourism_seo.py`, `check_international_seo.py`, `check_reservations.py`, `check_search_growth.py`, `check_menu_budget.py`, `check_search_metadata.py` ve yeni `check_search_appearance.py` (46 indekslenebilir sayfa, 18 `llms.txt` bağlantısı) hatasız geçti.

## Yayın Sonrası İzleme (28 Gün)

- Google Search Console'da `/`, `/menu/`, `/kahvalti/`, `/konum/`, `/en/`, `/en/menu/`, `/en/breakfast/`, `/ru/menu/` ve `/ar/menu/` sayfalarının CTR, tıklama ve ortalama konum değişimini önceki 28 günle karşılaştırın.
- Google İşletme Profili (GBP) ile web menü fiyatlarının, çalışma saatlerinin ve rezervasyon bağlantılarının bire bir aynı kalmasını sağlayın.
- Yayın sonrası `scripts/submit_reservation_indexnow.py` veya Bing Webmaster Tools üzerinden IndexNow bildirimi ile Bing / ChatGPT Search dizinini hızla güncelleyin.
