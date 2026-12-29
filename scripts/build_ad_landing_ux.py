"""Build high-converting mobile above-the-fold heroes and sticky action bars for ad landing pages.

Runs after build_search_growth.py and before build_visitor_quality.py so asset integrity
and CSP hashes are sealed automatically and metadata/image discovery stays aligned.
Prices are always derived from the published Turkish menu.
"""
from html import escape
from pathlib import Path
from urllib.parse import quote
import hashlib
import re
import sys
from bs4 import BeautifulSoup
from business_entity import WALKING_DIRECTIONS

ROOT = Path(sys.argv[1]).resolve()
WHATSAPP_NUMBER = '905078162994'

WHATSAPP_SVG = (
    '<svg class="ad-btn-icon" viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">'
    '<path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38'
    'c1.45.79 3.08 1.21 4.74 1.21 5.46 0 9.91-4.45 9.91-9.91S17.5 2 12.04 2zm5.79 14.01'
    'c-.24.68-1.41 1.3-1.95 1.38-.5.08-1.13.11-1.82-.11-.42-.13-.96-.31-1.65-.61-2.9-1.25-4.79-4.18'
    '-4.94-4.38-.14-.2-1.18-1.57-1.18-2.99s.75-2.12 1.01-2.41c.27-.29.58-.36.77-.36h.56'
    'c.18 0 .42-.07.66.5.24.58.83 2.02.9 2.17.07.15.12.32.02.52-.1.2-.15.32-.29.49-.15.17-.31.38'
    '-.44.51-.15.15-.3.31-.13.6.17.29.76 1.25 1.63 2.03 1.12 1 2.06 1.31 2.35 1.46.29.15.46.12'
    '.63-.07.17-.2.73-.85.92-1.14.19-.29.39-.24.66-.14.27.1 1.7.8 1.99.95.29.15.49.22.56.34'
    '.07.12.07.7-.17 1.38z"/></svg>'
)

PIN_SVG = (
    '<svg class="ad-btn-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 21s-6-5.3-6-10a6 6 0 1 1 12 0c0 4.7-6 10-6 10z"/><circle cx="12" cy="11" r="2.2"/></svg>'
)

PHONE_SVG = (
    '<svg class="ad-btn-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 '
    '19.8 19.8 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.12.9.33 1.78.63 2.62a2 2 0 0 1-.45 2.11L8.09 9.91'
    'a16 16 0 0 0 6 6l1.46-1.2a2 2 0 0 1 2.11-.45c.84.3 1.72.51 2.62.63A2 2 0 0 1 22 16.92z"/></svg>'
)


def asset_url(path):
    digest = hashlib.sha256((ROOT / path.lstrip('/')).read_bytes()).hexdigest()[:12]
    return f'{path}?v={digest}'


def two_person_price():
    menu = BeautifulSoup((ROOT / 'menu/index.html').read_text(), 'html.parser')
    for row in menu.select('#serpme-van-kahvaltisi .portion-prices > span'):
        if row.small.get_text().split()[0] == '2':
            return int(re.sub(r'\D', '', row.b.get_text()))
    raise RuntimeError('Could not read 2-person Van breakfast price from menu/index.html')


def build_css():
    return """/* High-converting mobile above-the-fold hero and sticky action bar.
   Uses Pusula Lounge's warm paper, deep green, burgundy and sun palette; strictly non-serif. */
body.has-ad-hero {
  --burgundy: #7a1f2b;
  --cream: #fffaf2;
}
body.has-ad-hero .visit-intro h1 {
  font-family: 'Source Sans 3', system-ui, -apple-system, sans-serif;
  font-weight: 700;
  font-size: clamp(28px, 4.2vw, 46px);
  line-height: 1.12;
  letter-spacing: -0.015em;
  margin: 0 0 12px;
  color: var(--green);
  text-wrap: balance;
}
body.has-ad-hero:lang(ru) .visit-intro h1 {
  font-family: 'Pusula Cyrillic Sans', system-ui, -apple-system, sans-serif;
  font-weight: 700;
  font-size: clamp(26px, 4vw, 42px);
}
body.has-ad-hero:lang(ar) .visit-intro h1 {
  font-family: 'Pusula Arabic', Tahoma, sans-serif;
  font-weight: 700;
  font-size: clamp(28px, 4.2vw, 44px);
  line-height: 1.28;
  letter-spacing: 0;
}
.ad-hero-media {
  margin: 10px 0 14px;
  border-radius: 10px;
  overflow: hidden;
  border: 2px solid var(--green);
  background: var(--green);
  box-shadow: 0 6px 20px rgba(25, 61, 39, 0.12);
}
.ad-hero-media img {
  display: block;
  width: 100%;
  height: auto;
  aspect-ratio: 3 / 2;
  object-fit: cover;
  border-radius: 0;
}
.ad-trust-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  list-style: none;
  margin: 10px 0 14px;
  padding: 0;
}
.ad-trust-pills li {
  display: inline-flex;
  align-items: center;
  padding: 5px 11px;
  border-radius: 999px;
  background: var(--cream);
  border: 1px solid rgba(25, 61, 39, 0.28);
  color: var(--ink);
  font-size: 14px;
  font-weight: 600;
  line-height: 1.3;
  font-variant-numeric: tabular-nums;
}
body.has-ad-hero:lang(ar) .ad-trust-pills li {
  font-size: 16px;
}
.ad-hero-address {
  margin: 0 0 12px;
  font-size: 14px;
  line-height: 1.4;
  color: var(--muted, #46534a);
  font-weight: 500;
}
body.has-ad-hero:lang(ar) .ad-hero-address {
  font-size: 16px;
}
.ad-hero-ctas {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin: 12px 0 14px;
}
.ad-cta-whatsapp,
.ad-cta-directions {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-block-size: 48px;
  padding: 11px 18px;
  border-radius: 8px;
  font-weight: 700;
  font-size: 16px;
  line-height: 1.25;
  text-decoration: none;
  transition: transform 0.15s ease, background-color 0.15s ease;
}
body.has-ad-hero:lang(ar) .ad-cta-whatsapp,
body.has-ad-hero:lang(ar) .ad-cta-directions {
  font-size: 18px;
}
.ad-cta-whatsapp {
  background: var(--green);
  color: #fff;
  border: 2px solid var(--green);
  flex: 1 1 210px;
}
.ad-cta-whatsapp:hover {
  background: #102b1a;
  border-color: #102b1a;
  text-decoration: none;
}
.ad-cta-directions {
  background: var(--sun);
  color: var(--ink);
  border: 2px solid var(--green);
  flex: 1 1 185px;
}
.ad-cta-directions:hover {
  background: #f0ca59;
  color: var(--ink);
  text-decoration: none;
}
.ad-btn-icon {
  flex: 0 0 auto;
}
/* Desktop 2-column hero composition */
@media (min-width: 769px) {
  body.has-ad-hero .visit-intro {
    max-width: none;
    padding: 28px 0 34px;
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
    column-gap: 36px;
    align-items: start;
  }
  body.has-ad-hero .visit-intro > :not(.ad-hero-media) {
    grid-column: 1;
  }
  body.has-ad-hero .visit-intro > .ad-hero-media {
    grid-column: 2;
    grid-row: 1 / span 7;
    margin: 0;
    align-self: center;
  }
  body.has-ad-hero .visit-intro .lead {
    font-size: 19px;
    margin-bottom: 12px;
  }
  body.has-ad-hero .visit-intro .visit-actions {
    margin-top: 6px;
  }
  .mobile-sticky-bar {
    display: none;
  }
}
/* Mobile above-the-fold density + sticky bottom bar */
@media (max-width: 768px) {
  body.has-ad-hero .visit-header {
    padding: 12px 16px;
  }
  body.has-ad-hero .visit-brand {
    font-size: 28px;
  }
  body.has-ad-hero .visit-brand span {
    margin-top: 2px;
    font-size: 13px;
  }
  body.has-ad-hero .visit-header nav {
    margin-top: 10px;
    gap: 2px 14px;
    font-size: 15px;
  }
  body.has-ad-hero .visit-page main,
  body.has-ad-hero main {
    padding-inline: 16px;
  }
  body.has-ad-hero .seo-breadcrumb {
    margin: 10px 0 0;
    font-size: 13px;
  }
  body.has-ad-hero .visit-intro {
    padding: 12px 0 18px;
    display: flex;
    flex-direction: column;
  }
  body.has-ad-hero .visit-intro .eyebrow {
    order: 1;
    margin: 0 0 4px;
    font-size: 13px;
  }
  body.has-ad-hero .visit-intro h1 {
    order: 2;
    margin: 0 0 8px;
  }
  body.has-ad-hero .visit-intro .ad-hero-media {
    order: 3;
    margin: 2px 0 10px;
  }
  body.has-ad-hero .visit-intro .ad-hero-media img {
    aspect-ratio: 16 / 9;
    max-height: 176px;
  }
  body.has-ad-hero .visit-intro .ad-trust-pills {
    order: 4;
    margin: 0 0 8px;
    gap: 6px;
  }
  body.has-ad-hero .visit-intro .ad-trust-pills li {
    padding: 4px 9px;
    font-size: 13px;
  }
  body.has-ad-hero:lang(ar) .visit-intro .ad-trust-pills li {
    font-size: 15px;
  }
  body.has-ad-hero .visit-intro .ad-hero-address {
    order: 5;
    margin: 0 0 10px;
    font-size: 13.5px;
  }
  body.has-ad-hero:lang(ar) .visit-intro .ad-hero-address {
    font-size: 15.5px;
  }
  body.has-ad-hero .visit-intro .ad-hero-ctas {
    order: 6;
    margin: 0 0 10px;
    gap: 8px;
  }
  body.has-ad-hero .visit-intro .lead {
    order: 7;
    font-size: 17px;
    line-height: 1.45;
    margin: 0 0 10px;
  }
  body.has-ad-hero:lang(ar) .visit-intro .lead {
    font-size: 19px;
  }
  body.has-ad-hero .visit-intro .visit-actions {
    order: 8;
    margin-block: 4px 0;
    gap: 8px 16px;
  }
  html {
    scroll-padding-bottom: calc(84px + env(safe-area-inset-bottom, 0px));
  }
  body.has-sticky-bar {
    padding-bottom: calc(78px + env(safe-area-inset-bottom, 0px));
  }
  .mobile-sticky-bar {
    position: fixed;
    inset-inline: 0;
    bottom: 0;
    z-index: 40;
    display: grid;
    grid-template-columns: 1.25fr 1fr 0.85fr;
    gap: 8px;
    padding: 8px max(12px, env(safe-area-inset-right, 0px)) max(10px, env(safe-area-inset-bottom, 0px)) max(12px, env(safe-area-inset-left, 0px));
    background: #fffaf2;
    border-top: 2px solid var(--green);
    box-shadow: 0 -4px 18px rgba(25, 61, 39, 0.16);
  }
  .mobile-sticky-bar a {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    min-block-size: 46px;
    min-inline-size: 0;
    padding: 8px 8px;
    border-radius: 8px;
    font-family: 'Source Sans 3', system-ui, -apple-system, sans-serif;
    font-size: 14px;
    font-weight: 700;
    line-height: 1.15;
    text-decoration: none;
    text-align: center;
    white-space: nowrap;
  }
  body:lang(ru) .mobile-sticky-bar a {
    font-family: 'Pusula Cyrillic Sans', system-ui, sans-serif;
    font-size: 13px;
  }
  body:lang(ar) .mobile-sticky-bar a {
    font-family: 'Pusula Arabic', Tahoma, sans-serif;
    font-size: 16px;
  }
  .mobile-sticky-bar .sticky-wa {
    background: var(--green);
    color: #fff;
  }
  .mobile-sticky-bar .sticky-dir {
    background: var(--sun);
    color: var(--ink);
  }
  .mobile-sticky-bar .sticky-call {
    background: var(--burgundy);
    color: #fff;
  }
  .mobile-sticky-bar a:focus-visible {
    outline: 3px solid var(--green);
    outline-offset: 2px;
  }
}
@media (max-width: 360px) {
  .mobile-sticky-bar {
    gap: 6px;
    padding-inline: 8px;
  }
  .mobile-sticky-bar a {
    font-size: 12.5px;
    padding: 8px 5px;
    gap: 4px;
  }
  body:lang(ru) .mobile-sticky-bar a {
    font-size: 11.5px;
  }
  .mobile-sticky-bar .ad-btn-icon {
    width: 15px;
    height: 15px;
  }
}
/* Clean footer privacy disclosure */
footer .ads-privacy-controls {
  margin-top: 18px;
  padding: 10px 0 0;
  border-top: 1px solid rgba(255, 255, 255, 0.2);
  border-bottom: 0;
  font-size: 14px;
}
footer .ads-privacy-controls summary {
  min-height: 44px;
  display: inline-flex;
  align-items: center;
  font-weight: 600;
}
footer .ads-privacy-controls button {
  min-height: 44px;
  padding: 8px 14px;
  margin-top: 6px;
  margin-inline-end: 8px;
  border-radius: 6px;
  border: 1px solid currentColor;
  background: transparent;
  color: inherit;
  font: inherit;
  cursor: pointer;
}
@media (prefers-reduced-motion: reduce) {
  .ad-cta-whatsapp,
  .ad-cta-directions {
    transition: none;
  }
}
.visit-intro .portion-picker { order: 4; margin: 5px 0 12px; text-align: start; color: var(--green); }
.visit-intro .portion-picker .party-question { display: inline-block; padding-block: 8px; color: var(--burgundy); text-decoration: underline; font-weight: 700; }
@media(max-width: 760px) {
  body.has-ad-hero .visit-intro .ad-trust-pills li:nth-child(2),
  body.has-ad-hero .visit-intro .ad-trust-pills li:nth-child(4) { display:none; }
  body.has-ad-hero .visit-intro .ad-trust-pills { margin-block: 0 3px; }
  body.has-ad-hero .visit-intro .ad-hero-media img { max-height: 153px; }
}
.portion-picker > strong { font-size: 1rem; line-height: 1.45; }
.portion-picker > div { display: flex; margin-top: 6px; border-block: 1px solid #af9773; background: #fffaf2; }
.visit-intro .portion-picker a {
  flex: 1; display: grid; align-content: center; text-align: center; min-height: 62px;
  text-decoration: none; font-size: .87rem; line-height: 1.5; color: var(--green); padding: 5px 1px;
}
.visit-intro .portion-picker a + a { border-inline-start: 1px solid #d1bf9f; }
.visit-intro .portion-picker bdi { font-size: clamp(.88rem, 4vw, 1.15rem); color: var(--burgundy); font-weight: 700; white-space: nowrap; }
.visit-intro .portion-picker a:hover, .visit-intro .portion-picker a:focus-visible { background: #ffe7a7; }
.visit-intro .portion-picker a:focus-visible { outline: 3px solid var(--green); outline-offset: 1px; }
.portion-picker small { display:block; margin-top: 5px; font-size:.84rem; line-height:1.45; }
@media print {
  .mobile-sticky-bar {
    display: none !important;
  }
}
"""


def build_hero_picture(alt_text):
    sizes = '(max-width: 768px) calc(100vw - 32px), 460px'
    avif = ', '.join(
        f'{asset_url("/assets/gallery/pusula-sofrasi" + suffix + ".avif")} {w}w'
        for suffix, w in [('-screen-400', 400), ('-screen-600', 600), ('-screen-800', 800), ('-1200', 1200)]
    )
    webp = ', '.join(
        f'{asset_url("/assets/gallery/pusula-sofrasi" + suffix + ".webp")} {w}w'
        for suffix, w in [('-screen-400', 400), ('-screen-600', 600), ('-screen-800', 800), ('-1200', 1200)]
    )
    src = asset_url('/assets/gallery/pusula-sofrasi-1200.webp')
    return (
        f'<figure class="ad-hero-media"><picture>'
        f'<source type="image/avif" srcset="{avif}" sizes="{sizes}">'
        f'<img fetchpriority="high" src="{src}" srcset="{webp}" sizes="{sizes}" '
        f'alt="{escape(alt_text, quote=True)}" width="1200" height="800" decoding="async">'
        f'</picture></figure>'
    )


def lang_config(p2):
    tr_price = f'{p2:,}'.replace(',', '.') + ' TL'
    intl_price = f'{p2:,} TL'
    return {
        'tr': {
            'photoAlt': 'Pusula Lounge’da kırmızı kareli örtülü serpme Van kahvaltısı sofrası',
            'pills': [
                ('', f'Kişi başı {p2//2} TL'),
                ('', f'2 kişi {tr_price} · Sınırsız çay'),
                ('', '08:00–17:00'),
                ('', 'İstiklal yakınında'),
            ],
            'addressNote': 'Sinek Çıkmazı No:3, Küçük Parmakkapı Sk. · Taksim Meydanı & İstiklal’e yürüyüş mesafesinde',
            'waMessage': "Merhaba, serpme Van kahvaltısı için masanız müsait mi?\nTarih: …\nSaat: …\nKişi sayısı: …",
            'waHeroLabel': 'WhatsApp ile Masa İste',
            'dirHeroLabel': 'Yürüyüş Yol Tarifi',
            'barAria': 'Hızlı iletişim çubuğu',
            'barWa': 'WhatsApp',
            'barDir': 'Yol Tarifi',
            'barCall': 'Ara',
        },
        'en': {
            'photoAlt': 'Shared Van-style Turkish breakfast table with red checked tablecloth at Pusula Lounge',
            'pills': [
                ('', f'{p2//2} TL per guest'),
                ('', f'{intl_price} for 2 · Unlimited tea'),
                ('', '08:00–17:00'),
                ('', 'Near İstiklal'),
            ],
            'addressNote': 'Sinek Çıkmazı No:3, Küçük Parmakkapı St. · Walking distance from Taksim Square & İstiklal St.',
            'waMessage': 'Hello, is a table available for Van breakfast in Taksim?\nDate: …\nTime: …\nGuests: …',
            'waHeroLabel': 'Book Table on WhatsApp',
            'dirHeroLabel': 'Walking Directions',
            'barAria': 'Quick actions',
            'barWa': 'WhatsApp',
            'barDir': 'Directions',
            'barCall': 'Call',
        },
        'ar': {
            'photoAlt': 'مائدة فطور فان التركي على مفرش أحمر مربّع في Pusula Lounge تقسيم',
            'pills': [
                ('', f'<span><bdi dir="ltr">{p2//2} TL</bdi> للشخص</span>'),
                ('', f'<span><bdi dir="ltr">{intl_price}</bdi> لشخصين</span>'),
                ('', '<bdi dir="ltr">08:00–17:00</bdi>'),
                ('', 'قرب شارع الاستقلال'),
            ],
            'addressNote': 'Sinek Çıkmazı No:3، بيوغلو · خطوات من ميدان تقسيم وشارع الاستقلال',
            'waMessage': 'مرحباً، أود حجز طاولة لفطور فان في تقسيم. هل الطاولة متاحة؟\nالتاريخ: …\nالساعة: …\nعدد الأشخاص: …',
            'waHeroLabel': 'اطلب طاولة عبر واتساب',
            'dirHeroLabel': 'اتجاهات المشي',
            'barAria': 'إجراءات سريعة',
            'barWa': 'واتساب',
            'barDir': 'الاتجاهات',
            'barCall': 'اتصال',
            'rawPills': True,
        },
        'ru': {
            'photoAlt': 'Ванский турецкий завтрак на столе с красной клетчатой скатертью в Pusula Lounge',
            'pills': [
                ('', f'На двоих {intl_price} · Безлимитный чай'),
                ('', '08:00–17:00'),
                ('', 'Рядом с Истикляль'),
            ],
            'addressNote': 'Sinek Çıkmazı No:3, Бейоглу · Пешком от площади Таксим и улицы Истикляль',
            'waMessage': 'Здравствуйте, хочу уточнить наличие столика на турецкий завтрак в Pusula Lounge Таксим.',
            'waHeroLabel': 'Забронировать в WhatsApp',
            'dirHeroLabel': 'Пеший маршрут',
            'barAria': 'Быстрые действия',
            'barWa': 'WhatsApp',
            'barDir': 'Маршрут',
            'barCall': 'Позвонить',
        },
    }


def portion_picker(lang):
    from build_geo_seo_upgrade import menu_facts
    facts = menu_facts()
    label, groups, hint = {
        'ar': ('اختَر عدد الضيوف لمتابعة الحجز', ['شخصان','٣ أشخاص','٤ أشخاص'], 'السعر الإجمالي مع شاي بلا حدود. اختر موعدك في الخطوة التالية.'),
        'en': ('Choose your table size', ['2 guests','3 guests','4 guests'], 'Total for the spread with unlimited tea. Pick your arrival time next.'),
        'tr': ('Masanız kaç kişilik?', ['2 kişi','3 kişi','4 kişi'], 'Sınırsız çay dahil toplam fiyat. Kişi sayısına dokunup saatinizi seçin.'),
        'ru': ('На сколько гостей нужен столик?', ['2 гостя','3 гостя','4 гостя'], 'Общая цена с чаем без ограничений. Выберите число гостей, затем время.')
    }[lang]
    route = '/rezervasyon/' if lang == 'tr' else f'/{lang}/reservation/'
    options = ''
    for size, group in enumerate(groups, 2):
        amount = format(facts['p' + str(size)], ',')
        if lang == 'tr':
            amount = amount.replace(',', '.')
        options += (f'<a href="{route}?visit=breakfast&amp;guests={size}">'
                    f'<span>{group}</span><bdi dir="ltr">{amount} TL</bdi></a>')
    prompt, message = {
        'ar': ('٥ أشخاص أو أكثر؟ اسأل عن الكمية والسعر',
               'مرحباً، نودّ حجز طاولة لفطور فان في تقسيم.\nعدد الضيوف: …\nالتاريخ: …\nالساعة: …\nهل تتوفر طاولة لنا معاً؟ كم وجبة مشاركة تقترحون وما التكلفة الإجمالية؟'),
        'en': ('5 or more guests? Ask about portions',
               'Hello, can we sit together for Van breakfast in Taksim?\nGuests: …\nDate: …\nTime: …\nHow many spreads would you recommend and what would the total be?'),
        'tr': ('5 kişi ve üzeri için porsiyon ve fiyat sorun',
               'Merhaba, serpme Van kahvaltısı için aynı masada yer var mı?\nKişi sayısı: …\nTarih: …\nSaat: …\nKaç porsiyon önerirsiniz, toplam fiyat ne olur?'),
        'ru': ('От 5 гостей? Узнайте, сколько порций заказать',
               'Здравствуйте! Можно ли сесть за один стол на ванский завтрак?\nЧисло гостей: …\nДата: …\nВремя: …\nСколько порций вы посоветуете и сколько это будет стоить?')
    }[lang]
    target = f'https://wa.me/{WHATSAPP_NUMBER}?text=' + quote(message, safe='')
    return (f'<div class="portion-picker" id="choose-table"><strong>{label}</strong>'
            f'<div>{options}</div><small>{hint}</small>'
            f'<a class="party-question" rel="noreferrer" href="{target}">{prompt} · WhatsApp</a></div>')


def render_hero_fragment(cfg, lang):
    wa_href = f'https://wa.me/{WHATSAPP_NUMBER}?text={quote(cfg["waMessage"], safe="")}'
    dir_href = escape(WALKING_DIRECTIONS, quote=True)
    raw = cfg.get('rawPills', False)
    pills_html = ''.join(
        f'<li' + (f' class="{cls}"' if cls else '') + '>' + (text if raw else escape(text)) + '</li>'
        for cls, text in cfg['pills']
    )
    return (
        '<!-- AD-HERO:START -->'
        + build_hero_picture(cfg['photoAlt'])
        + f'<ul class="ad-trust-pills">{pills_html}</ul>'
        + portion_picker(lang)
        + f'<p class="ad-hero-address">{escape(cfg["addressNote"])}</p>'
        + '<p class="ad-hero-ctas">'
        + f'<a class="ad-cta-whatsapp" href="{wa_href}">{WHATSAPP_SVG}<span>{escape(cfg["waHeroLabel"])}</span></a>'
        + f'<a class="ad-cta-directions" href="{dir_href}">{PIN_SVG}<span>{escape(cfg["dirHeroLabel"])}</span></a>'
        + '</p>'
        + '<!-- AD-HERO:END -->'
    )


def render_sticky_bar(cfg):
    wa_href = f'https://wa.me/{WHATSAPP_NUMBER}?text={quote(cfg["waMessage"], safe="")}'
    dir_href = escape(WALKING_DIRECTIONS, quote=True)
    return (
        '<!-- STICKY-BAR:START -->'
        f'<nav class="mobile-sticky-bar" aria-label="{escape(cfg["barAria"], quote=True)}">'
        f'<a class="sticky-wa" href="{wa_href}">{WHATSAPP_SVG}<span>{escape(cfg["barWa"])}</span></a>'
        f'<a class="sticky-dir" href="{dir_href}">{PIN_SVG}<span>{escape(cfg["barDir"])}</span></a>'
        f'<a class="sticky-call" href="tel:+{WHATSAPP_NUMBER}">{PHONE_SVG}<span>{escape(cfg["barCall"])}</span></a>'
        '</nav>'
        '<!-- STICKY-BAR:END -->'
    )


def ensure_body_classes(text, classes):
    def patch(match):
        tag = match.group(0)
        cls_match = re.search(r'class="([^"]*)"', tag)
        if cls_match:
            existing = cls_match.group(1).split()
            merged = ' '.join(dict.fromkeys([*existing, *classes]))
            return tag[:cls_match.start()] + f'class="{merged}"' + tag[cls_match.end():]
        return tag[:-1] + f' class="{" ".join(classes)}">'

    return re.sub(r'<body\b[^>]*>', patch, text, count=1)


def demote_below_fold_spread_image(text):
    """Keep fetchpriority=high solely on the above-the-fold hero image."""
    def patch_spread(match):
        block = match.group(0)
        block = re.sub(r'\s*fetchpriority="high"', '', block)
        if 'loading=' not in block:
            block = block.replace('<img ', '<img loading="lazy" ', 1)
        return block

    return re.sub(r'<section class="visit-spread">.*?</section>', patch_spread, text, flags=re.S)


def main():
    css = build_css()
    (ROOT / 'landing-cta.css').write_text(css)
    configs = lang_config(two_person_price())

    targets = [
        ('kahvalti/index.html', 'tr'),
        ('en/breakfast/index.html', 'en'),
        ('ru/breakfast/index.html', 'ru'),
        ('ar/breakfast/index.html', 'ar'),
    ]

    for rel, lang in targets:
        path = ROOT / rel
        if not path.exists():
            raise FileNotFoundError(f'Missing ad landing page: {rel}')
        text = path.read_text()
        cfg = configs[lang]

        # Idempotent cleanup
        text = re.sub(r'<!-- AD-HERO:START -->.*?<!-- AD-HERO:END -->', '', text, flags=re.S)
        text = re.sub(r'<!-- STICKY-BAR:START -->.*?<!-- STICKY-BAR:END -->', '', text, flags=re.S)
        text = re.sub(r'<link\b[^>]*href="/landing-cta\.css(?:\?[^"]*)?"[^>]*>', '', text)

        hero = render_hero_fragment(cfg, lang)
        text, count = re.subn(r'(<div class="visit-intro">.*?</h1>)', lambda m: m.group(1) + hero, text, count=1, flags=re.S)
        assert count == 1, f'Could not place AD-HERO after h1 in {rel}'
        text = demote_below_fold_spread_image(text)
        # Link stylesheet (SRI & ?v= sealed subsequently by build_visitor_quality.py)
        text = text.replace('</head>', '<link rel="stylesheet" href="/landing-cta.css"></head>', 1)
        text = ensure_body_classes(text, ['has-ad-hero', 'has-sticky-bar'])
        text = text.replace('</body>', render_sticky_bar(cfg) + '</body>', 1)
        path.write_text(text)

    print(f'Updated {len(targets)} ad landing pages with above-the-fold hero, trust pills, 1-tap WhatsApp CTA & sticky mobile bar.')


if __name__ == '__main__':
    main()
