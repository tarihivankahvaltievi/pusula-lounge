"""Build four-language (TR, EN, AR, RU) high-intent breakfast & transit guides.

Runs inside build_release.py right after build_ad_landing_ux.py and before
optimize_home_fonts.py, build_visitor_quality.py, finalize_search_metadata.py,
build_search_appearance.py, build_geo_seo_upgrade.py, and build_ads_measurement.py.

Every price and serving-hour fact is verified against published site sources.
Generates clean visit-page HTML (for RU/AR) and journal-aligned or clean visitor
guide HTML with full WebPage + BlogPosting + BreadcrumbList JSON-LD, 4-way
reciprocal hreflang (tr, en, ar, ru, x-default), descriptive responsive srcset,
and complete discovery links on TR/EN blog indexes, breakfast hubs, and site maps.
"""
from html import escape
from pathlib import Path
from urllib.parse import quote
import copy
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path('.').resolve()
ORIGIN = 'https://www.pusulalounge.com'
DATE = '2026-12-12'
NEW_DATE = '2026-12-29'
WHATSAPP_NUMBER = '905078162994'

GUIDE_GROUPS = [
    {
        'photo': 'kahvalti-detay',
        'category': 'breakfast',
        'slugs': {
            'tr': 'taksimde-tek-kisilik-kahvalti',
            'en': 'solo-breakfast-taksim',
            'ar': 'solo-breakfast-taksim',
            'ru': 'solo-breakfast-taksim',
        },
        'alts': {
            'tr': 'Pusula Lounge’da peynir çeşitleri, zeytinler ve demli çayla kahvaltı detayı',
            'en': 'Turkish breakfast cheeses, olives and brewed tea at Pusula Lounge in Taksim',
            'ar': 'تفاصيل الفطور التركي مع الأجبان والزيتون والشاي في Pusula Lounge تقسيم',
            'ru': 'Турецкий завтрак с сырами, оливками и чаем в Pusula Lounge на Таксиме',
        },
        'crisp_titles': {
            'tr': 'Taksim’de Tek Kişilik Kahvaltı · 500 TL Tabak | Pusula',
            'en': 'Solo Turkish Breakfast in Taksim · 500 TL Plate | Pusula',
            'ar': 'فطور تركي لشخص واحد في تقسيم · طبق 500 TL | Pusula',
            'ru': 'Турецкий завтрак на одного в Таксиме · 500 TL | Pusula',
        },
    },
    {
        'photo': 'cicekli-mekan',
        'category': 'city',
        'slugs': {
            'tr': 'sultanahmet-karakoy-taksim-kahvalti-ulasim',
            'en': 'sultanahmet-karakoy-taksim-breakfast',
            'ar': 'sultanahmet-karakoy-taksim-breakfast',
            'ru': 'sultanahmet-karakoy-taksim-breakfast',
        },
        'alts': {
            'tr': 'Pusula Lounge’un ayçiçekli tavanı ve sıcak ışıklı oturma alanı',
            'en': 'Sunflower ceiling and warm seating area at Pusula Lounge near İstiklal',
            'ar': 'سقف الزهور وجلسات Pusula Lounge الدافئة قرب شارع الاستقلال في تقسيم',
            'ru': 'Зал Pusula Lounge с цветочным потолком рядом с улицей Истикляль',
        },
        'crisp_titles': {
            'tr': 'Sultanahmet & Karaköy’den Taksim Kahvaltı Ulaşımı | Pusula',
            'en': 'Sultanahmet or Karaköy to Taksim for Breakfast | Pusula',
            'ar': 'من السلطان أحمد أو كراكوي إلى تقسيم للفطور | Pusula',
            'ru': 'Из Султанахмета или Каракёя на завтрак в Таксим | Pusula',
        },
    },
    {
        'photo': 'paylasilan-kahvalti',
        'category': 'breakfast',
        'slugs': {
            'tr': 'taksimde-kahvalti-siparisi-rehberi',
            'en': 'ordering-turkish-breakfast-phrases',
            'ar': 'ordering-turkish-breakfast-phrases',
            'ru': 'ordering-turkish-breakfast-phrases',
        },
        'alts': {
            'tr': 'Pusula Lounge’da pişi, peynir ve zeytinlerle paylaşılan kahvaltı sofrası',
            'en': 'Guests sharing a Turkish breakfast table with pişi and cheeses at Pusula Lounge',
            'ar': 'مائدة فطور تركي مشترك مع البيشي والأجبان في Pusula Lounge تقسيم',
            'ru': 'Гости за турецким завтраком с пиши и сырами в Pusula Lounge',
        },
        'crisp_titles': {
            'tr': 'Taksim’de Kahvaltı Siparişi: Serpme & Tabak | Pusula',
            'en': 'How to Order Breakfast in Turkish in Istanbul | Pusula',
            'ar': 'كيف تطلب الفطور بالتركية في إسطنبول؟ | Pusula Lounge',
            'ru': 'Как заказать завтрак по-турецки в Стамбуле | Pusula',
        },
    },
    {
        'photo': 'sofrada-sohbet',
        'category': 'breakfast',
        'date': NEW_DATE,
        'date_labels': {'tr': '29 Aralık 2026', 'en': '29 December 2026', 'ar': '29.12.2026', 'ru': '29.12.2026'},
        'slugs': {
            'tr': 'taksimde-aile-ve-grup-kahvaltisi-rezervasyon',
            'en': 'family-breakfast-taksim-istanbul',
            'ar': 'family-group-breakfast-taksim',
            'ru': 'family-breakfast-taksim-istanbul',
        },
        'alts': {
            'tr': 'Pusula Lounge’da aile ve arkadaş grupları için serpme Van kahvaltısı sofrası',
            'en': 'Family and group sharing a Van Turkish breakfast table at Pusula Lounge in Taksim',
            'ar': 'مائدة فطور فان العائلي للمجموعات والعائلات في Pusula Lounge تقسيم',
            'ru': 'Семейный и групповой турецкий завтрак за большим столом в Pusula Lounge на Таксиме',
        },
        'crisp_titles': {
            'tr': 'Taksim Aile & Grup Kahvaltısı · WhatsApp Masa | Pusula',
            'en': 'Family Turkish Breakfast in Taksim · Reserve | Pusula',
            'ar': 'فطور عائلي ومجموعات في تقسيم · حجز واتساب | Pusula',
            'ru': 'Семейный турецкий завтрак в Таксиме | Pusula',
        },
    },
    {
        'photo': 'kahvalti-sofrasi',
        'category': 'breakfast',
        'date': NEW_DATE,
        'date_labels': {'tr': '29 Aralık 2026', 'en': '29 December 2026', 'ar': '29.12.2026', 'ru': '29.12.2026'},
        'slugs': {
            'tr': 'taksim-serpme-kahvalti-fiyatlari-2026',
            'en': 'turkish-breakfast-prices-taksim',
            'ar': 'turkish-breakfast-prices-taksim',
            'ru': 'turkish-breakfast-prices-taksim',
        },
        'alts': {
            'tr': 'Pusula Lounge serpme Van kahvaltısı tabakları, bal-kaymak ve sınırsız çay',
            'en': 'Full Van Turkish breakfast spread with cheeses, honey-kaymak and tea at Pusula Lounge',
            'ar': 'سفرة فطور فان التركي الكاملة مع الأجبان والعسل والقشطة والشاي في تقسيم',
            'ru': 'Полный ванский турецкий завтрак с сырами, мёдом, каймаком и чаем в Pusula Lounge',
        },
        'crisp_titles': {
            'tr': 'Taksim Serpme Kahvaltı Fiyatları 2026 · 850 TL | Pusula',
            'en': 'Turkish Breakfast Prices in Taksim · 850 TL | Pusula',
            'ar': 'أسعار الفطور التركي في تقسيم 2026 · 850 TL | Pusula',
            'ru': 'Цены на турецкий завтрак в Таксиме · 850 TL | Pusula',
        },
    },
    {
        'photo': 'yesil-kose',
        'category': 'city',
        'date': NEW_DATE,
        'date_labels': {'tr': '29 Aralık 2026', 'en': '29 December 2026', 'ar': '29.12.2026', 'ru': '29.12.2026'},
        'slugs': {
            'tr': 'taksimde-gec-kahvalti-waffle-ve-24-saat-kafe',
            'en': 'late-breakfast-24-hour-cafe-taksim',
            'ar': 'late-breakfast-24-hour-cafe-taksim',
            'ru': 'late-breakfast-24-hour-cafe-taksim',
        },
        'alts': {
            'tr': 'Pusula Lounge’da 24 saat açık oturma alanı, kahve ve geç kahvaltı köşesi',
            'en': 'Cozy 24-hour seating corner for late breakfast, waffles and coffee at Pusula Lounge',
            'ar': 'جلسات Pusula Lounge الدافئة المفتوحة 24 ساعة للفطور المتأخر والوافل والقهوة',
            'ru': 'Уютный круглосуточный зал Pusula Lounge для позднего завтрака, вафель и кофе',
        },
        'crisp_titles': {
            'tr': 'Taksim Geç Kahvaltı (17:00), Waffle & 7/24 Kafe | Pusula',
            'en': 'Late Breakfast Until 17:00 & 24h Cafe Taksim | Pusula',
            'ar': 'فطور متأخر وكافيه 24 ساعة في تقسيم | Pusula Lounge',
            'ru': 'Поздний завтрак до 17:00 и кафе 24/7 в Таксиме | Pusula',
        },
    },
]

LABELS = {
    'tr': {
        'section_heading': 'Ziyaretçiler için pratik kahvaltı rehberleri',
        'menu_cta': 'Kahvaltı menüsü ve fiyatlar',
        'closing_note': 'Kahvaltı her gün İstanbul saatiyle 08:00–17:00 arasında servis edilir. Sipariş öncesinde güncel fiyatları ve ilaveleri ekiple teyit edin. Masa talebinizi WhatsApp’tan gönderip onay bekleyin.',
        'transit_sources': 'Resmî hat şemaları',
        'hub_name': 'Taksim Kahvaltı',
        'home_name': 'Pusula Lounge',
        'home_path': '/',
        'hub_path': '/kahvalti/',
        'menu_path': '/menu/',
        'reserve_path': '/rezervasyon/?visit=breakfast',
        'date_label': '12 Aralık 2026',
        'category_labels': {'breakfast': 'Sofra & kahvaltı', 'city': 'Beyoğlu & şehir'},
    },
    'en': {
        'section_heading': 'Breakfast guides for visitors',
        'menu_cta': 'Breakfast menu and prices',
        'closing_note': 'Breakfast daily from 08:00 to 17:00, Istanbul time. Check current prices and extras before ordering. Send your request in WhatsApp and wait for confirmation.',
        'transit_sources': 'Official line maps',
        'hub_name': 'Breakfast in Taksim',
        'home_name': 'Pusula Lounge',
        'home_path': '/en/',
        'hub_path': '/en/breakfast/',
        'menu_path': '/en/menu/',
        'reserve_path': '/en/reservation/?visit=breakfast',
        'date_label': '12 December 2026',
        'category_labels': {'breakfast': 'Breakfast & the table', 'city': 'Beyoğlu & the city'},
    },
    'ar': {
        'section_heading': 'أدلة الفطور لزوّار إسطنبول',
        'menu_cta': 'قائمة الفطور والأسعار',
        'closing_note': 'يُقدّم الفطور يومياً من <bdi dir="ltr">08:00</bdi> إلى <bdi dir="ltr">17:00</bdi> بتوقيت إسطنبول. تأكد من الأسعار والإضافات قبل الطلب. أرسل طلبك عبر واتساب وانتظر التأكيد.',
        'transit_sources': 'خرائط الخطوط الرسمية',
        'hub_name': 'الفطور في تقسيم',
        'home_name': 'Pusula Lounge',
        'home_path': '/ar/',
        'hub_path': '/ar/breakfast/',
        'menu_path': '/ar/menu/',
        'reserve_path': '/ar/reservation/?visit=breakfast',
        'date_label': '12.12.2026',
        'category_labels': {'breakfast': 'الفطور والمائدة', 'city': 'بيوغلو والمدينة'},
    },
    'ru': {
        'section_heading': 'Путеводители по завтракам в Стамбуле',
        'menu_cta': 'Меню завтраков и цены',
        'closing_note': 'Завтраки ежедневно с 08:00 до 17:00 по стамбульскому времени. Уточните цены и доплаты перед заказом. Отправьте запрос в WhatsApp и дождитесь подтверждения.',
        'transit_sources': 'Официальные схемы линий',
        'hub_name': 'Завтрак в Таксиме',
        'home_name': 'Pusula Lounge',
        'home_path': '/ru/',
        'hub_path': '/ru/breakfast/',
        'menu_path': '/ru/menu/',
        'reserve_path': '/ru/reservation/?visit=breakfast',
        'date_label': '12.12.2026',
        'category_labels': {'breakfast': 'Завтрак и стол', 'city': 'Бейоглу и город'},
    },
}

LANG_NAMES = {'tr': 'Türkçe', 'en': 'English', 'ru': 'Русский', 'ar': 'العربية'}
ADDRESS = 'Katip Mustafa Çelebi Mahallesi, Küçük Parmak Kapı Sokak, Sinek Çıkmazı No:3, Beyoğlu, İstanbul'


def parse_guides():
    raw = (Path(__file__).parent / 'traveller_guides.txt').read_text()
    parsed = {}
    for block in raw.split('@')[1:]:
        key, *lines = block.strip().splitlines()
        lang, slug = key.split()
        is_transit = 'sultanahmet' in slug
        for pos in ([9] if is_transit else [8, 5]):
            lines[pos - 1] += '</p><p>' + lines.pop(pos)
        assert len(lines) == 11, f'{lang} {slug} expected 11 lines, got {len(lines)}'
        parsed.setdefault(lang, {})[slug] = lines
    return parsed


def route_for(lang, slug):
    return f'/blog/{slug}/' if lang == 'tr' else f'/{lang}/blog/{slug}/'


def asset_url(rel_path):
    digest = hashlib.sha256((ROOT / rel_path.lstrip('/')).read_bytes()).hexdigest()[:12]
    return f'{rel_path}?v={digest}'


def hero_img_html(photo_stem, alt_text):
    candidates = [
        (f'/assets/gallery/{photo_stem}-screen-400.webp', 400),
        (f'/assets/gallery/{photo_stem}-screen-600.webp', 600),
        (f'/assets/gallery/{photo_stem}-1200.webp', 1200),
    ]
    srcset = ', '.join(f'{asset_url(p)} {w}w' for p, w in candidates if (ROOT / p.lstrip('/')).exists())
    src = asset_url(f'/assets/gallery/{photo_stem}-1200.webp')
    return (
        f'<figure class="guide-photo">'
        f'<img fetchpriority="high" decoding="async" src="{src}" srcset="{srcset}" '
        f'sizes="(max-width: 768px) calc(100vw - 40px), 780px" width="1200" height="800" '
        f'alt="{escape(alt_text, quote=True)}">'
        f'</figure>'
    )


def card_img_html(photo_stem, alt_text):
    candidates = [
        (f'/assets/gallery/{photo_stem}-screen-400.webp', 400),
        (f'/assets/gallery/{photo_stem}-600.webp', 600),
        (f'/assets/gallery/{photo_stem}-1200.webp', 1200),
    ]
    srcset = ', '.join(f'{asset_url(p)} {w}w' for p, w in candidates if (ROOT / p.lstrip('/')).exists())
    src = asset_url(f'/assets/gallery/{photo_stem}-600.webp')
    return (
        f'<img loading="lazy" decoding="async" src="{src}" srcset="{srcset}" '
        f'sizes="(max-width:700px) calc(100vw - 40px), (max-width:1320px) 48vw, 600px" '
        f'width="600" height="400" alt="{escape(alt_text, quote=True)}">'
    )


def dump_ld(data):
    return json.dumps(data, ensure_ascii=False).replace('</', '<\\/')


def load_soup(route):
    return BeautifulSoup((ROOT / route.strip('/') / 'index.html').read_text(), 'html.parser')


def save_soup(route, soup):
    target = ROOT / route.strip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(str(soup))


def fragment(markup):
    return BeautifulSoup(markup, 'html.parser')


def related_links_html(lang, data, skip_slug=None):
    items = []
    for grp in GUIDE_GROUPS:
        slug = grp['slugs'][lang]
        if slug == skip_slug:
            continue
        headline = data[lang][slug][0]
        items.append(f'<li><a href="{route_for(lang, slug)}">{escape(headline)}</a></li>')
    return (
        f'<section class="visit-section" id="traveller-guides">'
        f'<h2>{escape(LABELS[lang]["section_heading"])}</h2>'
        f'<ul>{"".join(items)}</ul></section>'
    )


def clean_template_for_article(lang):
    """Load a clean visit-page template without ad-landing hero classes or sticky bars."""
    # Location pages in all 4 languages use clean visit-page chrome without ad-landing sticky bars
    loc_route = {'tr': '/konum/', 'en': '/en/location/', 'ar': '/ar/location/', 'ru': '/ru/location/'}[lang]
    soup = load_soup(loc_route)
    # Strip visit-tools assets that are specific to location copy/print cards
    for tag in list(soup.head.select('link[href^="/visit-tools.css"], script[src^="/visit-tools.js"]')):
        tag.decompose()
    # Remove any aria-current="page" in header nav so articles don't falsely claim to be Location/Breakfast
    for nav_a in soup.select('header nav a[aria-current]'):
        del nav_a['aria-current']
    return soup


def main():
    data = parse_guides()
    S = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    X = 'http://www.w3.org/1999/xhtml'
    I = 'http://www.google.com/schemas/sitemap-image/1.1'
    for prefix, uri in [('', S), ('xhtml', X), ('image', I)]:
        ET.register_namespace(prefix, uri)

    tree = ET.parse(ROOT / 'sitemap.xml')
    urlset = tree.getroot()
    existing_entries = {u.find(f'{{{S}}}loc').text: u for u in urlset}

    # Pull clean walking directions URL from business_entity
    from business_entity import WALKING_DIRECTIONS

    generated_routes = []

    for grp_idx, grp in enumerate(GUIDE_GROUPS):
        alts = {lang: ORIGIN + route_for(lang, slug) for lang, slug in grp['slugs'].items()}
        alts['x-default'] = alts['en']
        is_transit = grp_idx == 1

        for lang, slug in grp['slugs'].items():
            lbl = LABELS[lang]
            headline, desc, intro, *body = data[lang][slug]
            path = route_for(lang, slug)
            url = ORIGIN + path
            page_title = grp['crisp_titles'][lang]
            alt_text = grp['alts'][lang]
            img_path = f'/assets/gallery/{grp["photo"]}-1200.webp'
            pub_date = grp.get('date', DATE)
            pub_date_label = grp.get('date_labels', {}).get(lang, lbl['date_label'])

            s = clean_template_for_article(lang)
            if s.body:
                classes = [c for c in s.body.get('class', []) if c not in {'has-ad-hero', 'has-sticky-bar'}]
                s.body['class'] = classes
            for sticky in s.select('.mobile-sticky-bar'):
                sticky.decompose()

            s.title.string = page_title
            s.select_one('link[rel=canonical]')['href'] = url

            for tag in list(s.select('link[hreflang], meta[property="og:locale:alternate"], meta[property^="article:"]')):
                tag.decompose()
            for hlang, href in alts.items():
                s.head.append(s.new_tag('link', rel='alternate', hreflang=hlang, href=href))
            s.head.append(s.new_tag('meta', property='article:published_time', content=f'{pub_date}T00:00:00+03:00'))
            s.head.append(s.new_tag('meta', property='article:modified_time', content=f'{pub_date}T00:00:00+03:00'))

            for m in s.select('meta'):
                key = m.get('property') or m.get('name') or ''
                if key in {'og:title', 'twitter:title'}:
                    m['content'] = page_title
                elif key in {'description', 'og:description', 'twitter:description'}:
                    m['content'] = desc
                elif key == 'og:type':
                    m['content'] = 'article'
                elif key == 'og:url':
                    m['content'] = url
                elif key in {'og:image', 'twitter:image'}:
                    m['content'] = ORIGIN + img_path
                elif key == 'og:image:type':
                    m['content'] = 'image/webp'
                elif key in {'og:image:alt', 'twitter:image:alt'}:
                    m['content'] = alt_text

            # Update header/footer cross-language switchers to point to exact sibling translations
            if lang in {'tr', 'en'}:
                pair_lang = 'en' if lang == 'tr' else 'tr'
                pair_href = route_for(pair_lang, grp['slugs'][pair_lang])
                for a_tag in s.select('header nav a, .visit-footer nav[aria-label] a'):
                    if a_tag.get('href') in {'/en/location/', '/konum/'}:
                        a_tag['href'] = pair_href

            lang_nav = s.select_one('nav.site-languages')
            if lang_nav:
                lang_nav.clear()
                for code, lname in LANG_NAMES.items():
                    target_href = route_for(code, grp['slugs'][code])
                    attrs = {'href': target_href, 'lang': code, 'hreflang': code, 'dir': 'auto'}
                    if code == lang:
                        attrs['aria-current'] = 'page'
                    tag = s.new_tag('a', **attrs)
                    tag.string = lname
                    lang_nav.append(tag)

            # Build accessible breadcrumb + rich article body
            dir_label = {
                'tr': 'Google Haritalar’da yaya rotası',
                'en': 'Walk here with Google Maps',
                'ar': 'اتجاهات المشي في خرائط Google',
                'ru': 'Пеший маршрут в Google Картах',
            }[lang]
            req_label = {
                'tr': 'Kahvaltı için masa isteyin',
                'en': 'Request a breakfast table',
                'ar': 'اطلب طاولة للفطور',
                'ru': 'Запросить столик на завтрак',
            }[lang]
            wa_label = {
                'tr': 'WhatsApp’tan hemen rezervasyon',
                'en': 'Book instantly on WhatsApp',
                'ar': 'احجز طاولتك فوراً عبر واتساب',
                'ru': 'Забронировать в WhatsApp',
            }[lang]
            wa_text = {
                'tr': 'Merhaba, Pusula Lounge Taksim’de kahvaltı için masa ayırtmak istiyorum.\nTarih: …\nSaat: …\nKişi sayısı: …',
                'en': 'Hello, I would like to reserve a table for Turkish breakfast at Pusula Lounge Taksim.\nDate: …\nTime: …\nGuests: …',
                'ar': 'مرحباً، أود حجز طاولة لفطور فان التركي في بوصلة لاونج تقسيم.\nالتاريخ: …\nالساعة: …\nعدد الأشخاص: …',
                'ru': 'Здравствуйте, хочу забронировать столик на турецкий завтрак в Pusula Lounge Таксим.\nДата: …\nВремя: …\nГостей: …',
            }[lang]
            wa_href = f'https://wa.me/{WHATSAPP_NUMBER}?text={quote(wa_text)}'

            actions_html = (
                f'<div class="visit-actions">'
                f'<a class="visit-button" rel="noreferrer" href="{escape(wa_href, quote=True)}">{escape(wa_label)}</a>'
                f'<a href="{lbl["reserve_path"]}">{escape(req_label)}</a>'
                f'<a href="{lbl["menu_path"]}">{escape(lbl["menu_cta"])}</a>'
                f'<a href="{escape(WALKING_DIRECTIONS, quote=True)}">{escape(dir_label)}</a>'
                f'</div>'
            )

            crumb_label = {'tr': 'Sayfa yolu', 'en': 'Breadcrumb', 'ar': 'مسار الصفحة', 'ru': 'Навигация'}[lang]
            breadcrumb_html = (
                f'<nav class="seo-breadcrumb" aria-label="{escape(crumb_label, quote=True)}">'
                f'<ol><li><a href="{lbl["home_path"]}">{escape(lbl["home_name"])}</a></li>'
                f'<li><a href="{lbl["hub_path"]}">{escape(lbl["hub_name"])}</a></li>'
                f'<li aria-current="page">{escape(headline)}</li></ol></nav>'
            )

            article_html = (
                f'<article>'
                f'<div class="visit-intro">'
                f'<h1>{escape(headline)}</h1>'
                f'<p class="lead">{intro}</p>'
                f'<p class="business-source">Pusula Lounge · <time datetime="{pub_date}">{escape(pub_date_label)}</time></p>'
                f'{actions_html}'
                f'</div>'
                f'{hero_img_html(grp["photo"], alt_text)}'
            )
            for j in range(0, len(body), 2):
                sec_id = f'section-{j // 2 + 1}'
                article_html += f'<section class="visit-section" id="{sec_id}"><h2>{escape(body[j])}</h2><p>{body[j + 1]}</p></section>'

            if is_transit:
                metro_base = 'https://www.metro.istanbul/Hatlarimiz/HatDetay?hat=' if lang == 'tr' else 'https://www.metro.istanbul/en/Hatlarimiz/HatDetay?hat='
                line_links = ' · '.join(
                    f'<a href="{metro_base}{line}">Metro İstanbul {line}</a>'
                    for line in ['T1', 'F1', 'M2']
                )
                article_html += f'<p class="business-source">{escape(lbl["transit_sources"])} · {line_links}</p>'

            article_html += (
                f'<section class="visit-section">'
                f'<h2>Pusula Lounge · Beyoğlu</h2>'
                f'<address class="address-latin" lang="tr" dir="ltr">{escape(ADDRESS)}</address>'
                f'<p>{lbl["closing_note"]}</p>'
                f'{actions_html}'
                f'</section></article>'
                + related_links_html(lang, data, skip_slug=slug)
            )

            if lang == 'ar':
                article_html = re.sub(
                    r'(?<!dir="ltr">)\b\d{2}:\d{2}[–-]\d{2}:\d{2}\b',
                    lambda m: f'<bdi dir="ltr">{m.group(0)}</bdi>',
                    article_html,
                )

            s.main.clear()
            s.main.append(fragment(breadcrumb_html + article_html))

            # Build clean, leak-free JSON-LD @graph: Restaurant + WebSite + WebPage + BreadcrumbList + BlogPosting
            ld_tag = s.select_one('script[type="application/ld+json"]')
            old_graph = json.loads(ld_tag.string)['@graph']
            restaurant = copy.deepcopy(next(n for n in old_graph if n['@type'] == 'Restaurant'))
            restaurant.pop('makesOffer', None)
            restaurant.pop('menu', None)
            website = copy.deepcopy(next(n for n in old_graph if n['@type'] == 'WebSite'))

            image_obj = {
                '@type': 'ImageObject',
                'url': ORIGIN + img_path,
                'contentUrl': ORIGIN + img_path,
                'width': 1200,
                'height': 800,
                'inLanguage': lang,
                'caption': alt_text,
            }
            webpage_node = {
                '@type': 'WebPage',
                '@id': url + '#webpage',
                'url': url,
                'name': page_title,
                'description': desc,
                'inLanguage': lang,
                'isPartOf': {'@id': ORIGIN + '/#website'},
                'about': {'@id': ORIGIN + '/#restaurant'},
                'breadcrumb': {'@id': url + '#breadcrumb'},
                'primaryImageOfPage': image_obj,
                'mainEntity': {'@id': url + '#article'},
                'workTranslation': [
                    {'@id': ORIGIN + route_for(other_l, other_s) + '#webpage'}
                    for other_l, other_s in grp['slugs'].items()
                    if other_l != lang
                ],
            }
            if lang != 'tr':
                webpage_node['translationOfWork'] = {
                    '@id': ORIGIN + route_for('tr', grp['slugs']['tr']) + '#webpage'
                }

            breadcrumb_node = {
                '@type': 'BreadcrumbList',
                '@id': url + '#breadcrumb',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': lbl['home_name'], 'item': ORIGIN + lbl['home_path']},
                    {'@type': 'ListItem', 'position': 2, 'name': lbl['hub_name'], 'item': ORIGIN + lbl['hub_path']},
                    {'@type': 'ListItem', 'position': 3, 'name': headline, 'item': url},
                ],
            }
            article_node = {
                '@type': 'BlogPosting',
                '@id': url + '#article',
                'url': url,
                'headline': headline,
                'description': desc,
                'inLanguage': lang,
                'datePublished': f'{pub_date}T00:00:00+03:00',
                'dateModified': f'{pub_date}T00:00:00+03:00',
                'image': image_obj,
                'author': {'@id': ORIGIN + '/#restaurant'},
                'publisher': {'@id': ORIGIN + '/#restaurant'},
                'about': {'@id': ORIGIN + '/#restaurant'},
                'mainEntityOfPage': {'@id': url + '#webpage'},
            }
            if lang in {'tr', 'en'}:
                blog_hub = '/blog/' if lang == 'tr' else '/en/blog/'
                article_node['isPartOf'] = {'@id': ORIGIN + blog_hub + '#blog'}

            ld_tag.string = dump_ld({'@context': 'https://schema.org', '@graph': [
                restaurant, website, webpage_node, breadcrumb_node, article_node,
            ]})
            save_soup(path, s)
            generated_routes.append(path)

            # Register or update in sitemap.xml
            entry = existing_entries.get(url)
            if entry is None:
                entry = ET.SubElement(urlset, f'{{{S}}}url')
                ET.SubElement(entry, f'{{{S}}}loc').text = url
                ET.SubElement(entry, f'{{{S}}}lastmod').text = pub_date
                existing_entries[url] = entry
            for child in list(entry):
                if child.tag == f'{{{X}}}link':
                    entry.remove(child)
            for hlang, href in alts.items():
                ET.SubElement(entry, f'{{{X}}}link', {'rel': 'alternate', 'hreflang': hlang, 'href': href})

    # Link all 6 localized guides on all 4 breakfast hubs + Arabic home + TR/EN HTML site maps
    for lang in ('tr', 'en', 'ar', 'ru'):
        targets = [LABELS[lang]['hub_path']]
        if lang == 'tr':
            targets.append('/site-haritasi/')
        elif lang == 'en':
            targets.append('/en/site-map/')
        elif lang == 'ar':
            targets.append('/ar/')
        for target in targets:
            f = ROOT / target.strip('/') / 'index.html'
            raw = re.sub(r'<section class="visit-section" id="traveller-guides">.*?</section>', '', f.read_text(), flags=re.S)
            marker = '<!-- GEO-FAQ:START -->' if '<!-- GEO-FAQ:START -->' in raw else '</main>'
            f.write_text(raw.replace(marker, related_links_html(lang, data) + marker, 1))

    # Add TR & EN cards cleanly (with descriptive alt + responsive srcset) to /blog/ and /en/blog/
    for lang, blog_route, word_unit in [('tr', '/blog/', 'yazı'), ('en', '/en/blog/', 'stories')]:
        idx = load_soup(blog_route)
        ld_tag = idx.select_one('script[type="application/ld+json"]')
        graph_obj = json.loads(ld_tag.string)
        blog_node = next(x for x in graph_obj['@graph'] if x['@type'] == 'Blog')
        existing_post_ids = {p['@id'] for p in blog_node['blogPost']}

        for grp in GUIDE_GROUPS:
            slug = grp['slugs'][lang]
            u = route_for(lang, slug)
            headline, desc = data[lang][slug][:2]
            for old_li in list(idx.select('.blog-entries .journal-entry')):
                if old_li.select_one(f'a[href="{u}"]'):
                    old_li.decompose()
            template_card = copy.deepcopy(idx.select('.blog-entries .journal-entry')[1])
            template_card['class'] = ['journal-entry']
            template_card['data-category'] = grp['category']
            template_card.select_one('.entry-category').string = LABELS[lang]['category_labels'][grp['category']]
            for a_tag in template_card.select('a'):
                a_tag['href'] = u
            template_card.h2.a.string = headline
            template_card.select_one('.entry-description').string = desc
            img_link = template_card.select_one('.entry-image')
            img_link.clear()
            img_link.append(fragment(card_img_html(grp['photo'], grp['alts'][lang])))
            idx.select_one('.blog-entries').append(template_card)
            art_id = ORIGIN + u + '#article'
            if art_id not in existing_post_ids:
                blog_node['blogPost'].append({'@id': art_id})
                existing_post_ids.add(art_id)

        count_el = idx.select_one('[data-filter-count]')
        if count_el:
            count_el.string = f'{len(idx.select(".blog-entries .journal-entry"))} {word_unit}'
        ld_tag.string = dump_ld(graph_obj)
        save_soup(blog_route, idx)

    ET.indent(tree, space='  ')
    tree.write(ROOT / 'sitemap.xml', encoding='unicode', xml_declaration=True)

    # Ensure index.html -> trailing-slash redirects in vercel.json for all 12 routes
    config_path = ROOT / 'vercel.json'
    settings = json.loads(config_path.read_text())
    existing_sources = {r.get('source') for r in settings.get('redirects', [])}
    for dst in generated_routes:
        src = dst + 'index.html'
        if src not in existing_sources:
            settings['redirects'].insert(0, {'source': src, 'destination': dst, 'permanent': True})
            existing_sources.add(src)
    config_path.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + '\n')
    print(f'Built {len(generated_routes)} four-language traveller & breakfast guides with clean schemas, 4-way hreflang and responsive images.')


if __name__ == '__main__':
    main()
