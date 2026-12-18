# Pusula Lounge — Kapsamlı Performans, SEO, CTR ve GEO Bakım Raporu

**Tarih:** 19 Aralık 2026  
**Kapsam:** 60 kanonik URL, 291 yapılandırılmış veri (JSON-LD) düğümü, 133 görsel site haritası kaydı, 4 dilde 76 menü kalemi / 84 fiyat teklifi, 10 SRI/CSP mühürlü script hash'i, Speculation Rules API, Core Web Vitals (`content-visibility` + LCP önceliklendirme) ve üretken yapay zekâ (`llms.txt` + `llms-full.txt`) keşif mimarisi.

---

## 1. Teşhis ve Kök Neden Bulguları (Search Console & Kod Tabanı Denetimi)

1. **Yüksek Gösterim / Düşük Tıklama Oranı (CTR) Darboğazı:**
   - Search Console verilerinde `taksim yol tarifi` (2.623 gösterim · 1 tık), `pusula lounge reviews` (399 gösterim · 1 tık), `taksim waffle` (205 gösterim · 0 tık) ve üretken yapay zekâ raporundaki kişi başı serpme kahvaltı sorguları (55 gösterim · 0 tık) 8,2 ortalama konumda görünmesine rağmen sonuç başlıklarında **doğrudan fiyat, kapı numarası (`Sinek Çıkmazı No:3`) ve ulaşım hattı (`M2` / `F1`)** yer almadığı için tıklama kaçırıyordu.
   - 5 blog sayfasının `<title>` etiketi 61–63 karakter sınırında olduğu için mobil SERP'te kesiliyordu.
2. **Üretim Hattı (Build Pipeline) ve Şema Sızıntısı Onarımları:**
   - `build_traveller_guides.py` ana `build_release.py` zincirine bağlı değildi; bu nedenle 9 gezgin rehberinde ve `/en/blog/` dizininde **çift `ads-measurement.js` yüklemesi**, **önbellek versiyonsuz (`?v=` eksik) görseller**, **`WebPage` şema düğümü eksikliği**, **`BlogPosting` üzerinde eksik `wordCount` / `speakable` / `articleSection` alanları** ve makale sayfalarına sızan **`Restaurant.makesOffer` ile `has-ad-hero` / `has-sticky-bar` sınıfları** tespit edildi.
   - Blog makale sayfalarının üst menüsünde `aria-current="page"` yanlışlıkla `/blog/` ve `/en/blog/` dizin bağlantısında kalıyordu; `/en/blog/` dizinindeki 3 kart görselinin `alt` metni boştu.

---

## 2. Uygulanan Kapsamlı İyileştirmeler

### A. CTR (Tıklama Oranı) ve Arama Görünümü Yükseltmesi (20 Ana Giriş Sayfası + Tüm Blog Başlıkları)
- **Fiyat, Kapı Numarası ve Hat Odaklı SERP Başlıkları (`scripts/build_search_appearance.py`):**
  - `/` → `Pusula Lounge Taksim · Serpme Van Kahvaltısı 1.500 TL`
  - `/menu/` → `Taksim Kahvaltı Menüsü · 2 Kişi Serpme 1.500 TL | Pusula`
  - `/konum/` → `Taksim Yol Tarifi · Sinek Çıkmazı No:3 | Pusula Lounge` (açıklamada M2 metro ve F1 füniküler yaya rotası)
  - `/blog/taksimde-aksam-yemegi-waffle-kahve/` → `Taksim Waffle, Kahve & Akşam Yemeği · İstiklal | Pusula`
  - `/en/` → `Pusula Lounge Taksim · Reviews & Van Breakfast 1,500 TL`
  - `/en/menu/` → `Taksim Breakfast Menu · 1,500 TL for Two | Pusula Lounge`
  - `/en/location/` → `Taksim Square Directions · Sinek Çıkmazı No:3 | Pusula`
  - `/en/blog/dinner-waffle-coffee-taksim/` → `Taksim Waffles, Coffee & Dinner Near İstiklal | Pusula`
  - `/ru/`, `/ru/menu/`, `/ru/location/`, `/ar/`, `/ar/menu/`, `/ar/location/` sayfalarının tamamı kendi dilinde `1,500 TL` iki kişilik fiyat ve `Sinek Çıkmazı No:3` konum sinyalleriyle güncellendi.
- Tüm 60 sayfanın `<title>` uzunluğu ≤60 karakter bandına çekildi; görünür `<h1>` ve `BlogPosting.headline` bire bir korundu.
- Tüm snippet fiyat ve saat iddiaları derleme sırasında doğrudan Türkçe menü kaynağından hesaplanıp görünür sayfa metninde doğrulandı.

### B. 4 Dilli (TR · EN · AR · RU) İçerik Genişletmesi (+3 Yeni Türkçe Rehber → Toplam 60 Kanonik Sayfa)
- Daha önce yalnızca İngilizce, Arapça ve Rusça olarak yayında olan 3 yüksek dönüşüm niyetli rehberin Türkçe karşılıkları yazılarak 4 dilli `hreflang` (`tr`, `en`, `ar`, `ru`, `x-default`) kümesi tamamlandı:
  1. `/blog/taksimde-tek-kisilik-kahvalti/` (`Taksim’de Tek Kişilik Kahvaltı · 500 TL Tabak | Pusula`)
  2. `/blog/sultanahmet-karakoy-taksim-kahvalti-ulasim/` (`Sultanahmet & Karaköy’den Taksim Kahvaltı Ulaşımı | Pusula`)
  3. `/blog/taksimde-kahvalti-siparisi-rehberi/` (`Taksim’de Kahvaltı Siparişi: Serpme & Tabak | Pusula`)
- `build_traveller_guides.py` doğrudan `build_release.py` üretim zincirine entegre edildi. 12 gezgin rehberinin tamamı temiz makale şablonuna geçirildi; çift script yüklemesi kaldırıldı, tüm görseller `?v=` önbellek hash'li `400w / 600w / 1200w` duyarlı `srcset` yapısına kavuşturuldu ve 4 kahvaltı açılış sayfası + TR/EN blog dizinleri + site haritalarıyla bağlandı.

### C. Zengin Yapılandırılmış Veri (Schema.org) ve GEO / AI Keşif Mimarisi
- **Ana Sayfa `FAQPage` Şeması:** Türkçe ana sayfadaki (`index.html`) görünür 8 SSS maddesi otomatik olarak `FAQPage` JSON-LD düğümüne dönüştürüldü.
- **Kahvaltı Sözlüğü `DefinedTermSet` Şeması:** `/kahvalti-rehberi/` ve `/en/breakfast-guide/` sayfalarındaki 6 temel Türk kahvaltısı kavramı (`Serpme Van kahvaltısı`, `Kahvaltı tabağı`, `Pişi`, `Gözleme`, `Menemen`, `Kaşarlı omlet`) `DefinedTermSet` / `DefinedTerm` olarak işaretlendi.
- **Rusça ve Arapça Konum SSS (`FAQPage`):** `/ru/location/` ve `/ar/location/` sayfalarına yerel dilde görünür `<details>` SSS bölümü ve bire bir eşleşen `FAQPage` şeması eklendi.
- **Zenginleştirilmiş `Restaurant` & `BlogPosting` Varlıkları:** Tüm 60 sayfada `Restaurant` düğümüne `publicAccess: true` ve doğrulanmış `amenityFeature` özellikleri (24 saat açık, serpme kahvaltıda sınırsız çay, 4 dilde menü) eklendi; `makesOffer` sızıntısı yalnızca 4 kahvaltı açılış sayfasıyla sınırlandı. Tüm 30 makalede `wordCount`, yerel dilde `articleSection` ve `SpeakableSpecification` (`h1`, `.lead`) doğrulandı.
- **`llms.txt` (44 bağlantı) & `llms-full.txt` (60 sayfa + 4 dil tam menü + 4 dil SSS):** Yapay zekâ arama motorları (`OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Claude-SearchBot`, `Googlebot`, `Bingbot`, `Applebot`) için eksiksiz ve güncel referans dosyaları üretildi.

### D. Performans, Core Web Vitals (LCP / CLS / INP) ve Speculation Rules API
- **Speculation Rules API (Anında Sayfa Geçişi):** Tüm 60 indekslenebilir sayfaya `eagerness: "moderate"` ile aynı kaynaklı (`/*`) bağlantıları ön-yükleyen `<script type="speculationrules">` eklendi ve SHA-256 hash'i `vercel.json` Content-Security-Policy `script-src` listesine mühürlendi.
- **LCP & Görsel Önceliklendirme:** `/kahvalti-rehberi/`, `/en/breakfast-guide/`, `/ru/`, `/ar/` ve tüm 12 gezgin rehberinin ilk ekran görsellerine `fetchpriority="high"` tanımlandı; ana sayfadaki gizli mobil çekmece görseli `loading="lazy" fetchpriority="low"` ile kritik ağ yolundan çıkarıldı.
- **Ekran Altı Render Erteleme (`content-visibility: auto`):** Ana sayfa SSS ve altbilgi bölümleri ile tüm ziyaret sayfalarının `.visit-footer` alanlarına `content-visibility: auto` ve uygun `contain-intrinsic-size` eklenerek ilk ekran boyama (rendering) maliyeti düşürüldü.
- **Çok Dilli 404 Kurtarma Sayfası ve Tipografi Temizliği:** `404.html` sayfası Türkçe + İngilizce kurtarma eylemleri ve 4 dil seçiciyle yenilendi; `visit.css` üzerindeki aşırı harf aralığı ve kalın sol şerit kenarlıklar temizlendi.

---

## 3. Doğrulama Özeti

- **Deterministik Derleme:** `python3 scripts/build_release.py .` ardışık iki çalıştırmada tüm depo dosyalarında %100 aynı SHA-256 çıktısını üretti.
- **8 Python SEO/GEO Denetimi:** `check_tourism_seo.py` (60 sayfa, 291 şema düğümü, 0 hata), `check_international_seo.py`, `check_reservations.py`, `check_search_growth.py`, `check_menu_budget.py`, `check_search_metadata.py` (133 görsel kaydı), `check_search_appearance.py` ve `check_geo_seo_upgrade.py` eksiksiz geçti.
- **3 JSDOM Birim Testi:** `test_reservations.cjs` (6 dil), `test_seo_events.cjs`, `test_ads_form.cjs` (Consent Mode v2 allow/decline) geçti.
- **4 Chrome Playwright Tarayıcı Paketi (Gerçek CSP Başlıklarıyla):** 320px, 390px, 768px ve 1440px görünüm genişliklerinde **240 uluslararası sayfa/ekran kontrolü**, **16 ulaşım/kopyalama/yazdırma testi**, **24 arama kararı / JS-kapalı testi** ve **32 menü bütçe / klavye testi** sıfır konsol, ağ, taşma veya CSP hatasıyla geçti.
