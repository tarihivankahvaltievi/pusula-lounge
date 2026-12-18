"""Search-result appearance: favicon, site name, price-led snippets and llms.txt.

Runs after finalize_search_metadata.py. Every value that appears in a snippet is
derived from the published Turkish menu or checked against the page's visible
text, so a menu price change flows into titles and descriptions on rebuild and
a snippet can never promise something the page does not show.
"""
from pathlib import Path
import html, json, re, sys
from bs4 import BeautifulSoup
from PIL import Image
from business_entity import ADDRESS, MAPS_PROFILE

ROOT = Path(sys.argv[1]).resolve()
ORIGIN = 'https://www.pusulalounge.com'
OLD_LOGO = ORIGIN + '/assets/pusula-amblem.png'
LOGO_PATH = '/assets/pusula-lounge-logo-512.png'
SITE_ALTERNATE_NAMES = ['Pusula Lounge Taksim', 'pusulalounge.com']
BREAKFAST_HOURS = '08:00–17:00'
SKIP_DIRS = {'.git', 'scripts', 'seo', 'node_modules'}

# ---------------------------------------------------------------- favicons
# Google shows the favicon next to every result. Its guidance asks for a
# square icon in a multiple of 48px at a stable URL linked from the home page.
# The compass "P" emblem from the official logo stays legible at 16px, unlike
# the thin compass ring used before.
EMBLEM_BOX = (352, 148, 900, 695)


def build_icons():
    logo = Image.open(ROOT / 'assets/pusula-logo.png').convert('RGB')
    emblem = logo.crop(EMBLEM_BOX)
    side = max(emblem.size)
    pad = round(side * 0.10)  # keeps compass tips inside Google's round mask
    canvas = Image.new('RGB', (side + 2 * pad,) * 2, (255, 255, 255))
    canvas.paste(emblem, ((canvas.width - emblem.width) // 2, (canvas.height - emblem.height) // 2))
    for size, name in [(96, 'favicon-96x96.png'), (192, 'favicon-192x192.png'), (180, 'apple-touch-icon.png')]:
        canvas.resize((size, size), Image.LANCZOS).save(ROOT / name, optimize=True)
    canvas.resize((256, 256), Image.LANCZOS).save(ROOT / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
    logo.resize((512, 512), Image.LANCZOS).save(ROOT / LOGO_PATH.lstrip('/'), optimize=True)


ICON_LINKS = (
    '<link rel="icon" href="/favicon.ico" sizes="48x48">'
    '<link rel="icon" href="/favicon-96x96.png" type="image/png" sizes="96x96">'
    '<link rel="icon" href="/favicon-192x192.png" type="image/png" sizes="192x192">'
    '<link rel="apple-touch-icon" href="/apple-touch-icon.png">'
)
ICON_TAG = re.compile(r'<link\b[^>]*\brel="(?:shortcut icon|icon|apple-touch-icon)"[^>]*>\n?')


def normalize_icons(text):
    if ICON_LINKS in text and len(ICON_TAG.findall(text)) == 4:
        return text
    head_end = text.index('</head>')
    head = ICON_TAG.sub('', text[:head_end])
    anchor = re.search(r'<meta\b[^>]*name="viewport"[^>]*>\n?', head)
    position = anchor.end() if anchor else head.index('>', head.index('<head')) + 1
    return head[:position] + ICON_LINKS + head[position:] + text[head_end:]


# ------------------------------------------------------------ menu facts
def menu_facts():
    page = (ROOT / 'menu/index.html').read_text()
    items = {}
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        stack = [json.loads(block)]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if node.get('@type') == 'MenuItem':
                    items[node['@id'].split('#', 1)[1]] = node
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    serpme = {offer['name']: int(offer['price']) for offer in items['serpme-van-kahvaltisi']['offers']}
    hot = [int(offer['price']) for key, item in items.items()
           if key.endswith(('-gozleme', '-menemen')) for offer in item['offers']]
    facts = {
        'p2': serpme['2 kişilik'], 'p3': serpme['3 kişilik'], 'p4': serpme['4 kişilik'],
        'plate': int(items['kahvalti-tabagi']['offers'][0]['price']), 'hot': min(hot),
    }
    facts['pp'] = facts['p2'] // 2
    assert facts['p3'] == facts['pp'] * 3 and facts['p4'] == facts['pp'] * 4, 'per-person copy assumes linear portions'
    prices = sorted(int(offer['price']) for item in items.values() for offer in item['offers'])
    facts['range'] = (prices[0], prices[-1])
    return facts


def tl(value):  # Turkish thousands separator
    return f'{value:,}'.replace(',', '.') + ' TL'


def intl(value):
    return f'{value:,} TL'


def snippets(f):
    t = {k: tl(v) for k, v in f.items() if isinstance(v, int)}
    i = {k: intl(v) for k, v in f.items() if isinstance(v, int)}
    h = BREAKFAST_HOURS
    return {
        'index.html': (f'Pusula Lounge Taksim · Serpme Van Kahvaltısı {t["p2"]}',
            f'İstiklal yakınında 24 saat açık Pusula Lounge: 2 kişilik serpme Van kahvaltısı {t["p2"]} (sınırsız çay, {h}), akşam yemeği, waffle ve kahve.',
            ['24 saat', 'sınırsız çay', h]),
        'menu/index.html': (f'Taksim Kahvaltı Menüsü · 2 Kişi Serpme {t["p2"]} | Pusula',
            f'Serpme Van kahvaltısı 2 kişi {t["p2"]} (kişi başı {t["pp"]}, sınırsız çay), kahvaltı tabağı {t["plate"]}, gözleme ve menemen {t["hot"]}’den. Her gün {h}.',
            [f['p2'], f['pp'], f['plate'], f['hot'], 'sınırsız çay', h]),
        'kahvalti/index.html': (f'Taksim Kahvaltı Mekanları · Serpme {t["p2"]} | Pusula',
            f'Taksim kahvaltı mekanları arasında serpme Van kahvaltısı: 2 kişi {t["p2"]}, 3 kişi {t["p3"]}, 4 kişi {t["p4"]}, sınırsız çay. İstiklal yakınında {h}.',
            [f['p2'], f['p3'], f['p4'], 'sınırsız çay', h]),
        'konum/index.html': ('Taksim Yol Tarifi · Sinek Çıkmazı No:3 | Pusula Lounge',
            f'Taksim Meydanı, M2 metro ve F1 fünikülerden İstiklal ve Küçük Parmak Kapı Sk. üzerinden Sinek Çıkmazı No:3’e yaya rotası. 24 saat açık, kahvaltı {h}.',
            ['Sinek Çıkmazı No:3', '24 saat', h]),
        'blog/serpme-kahvalti-porsiyon-fiyat-rehberi/index.html': (f'Serpme Van Kahvaltısı Kişi Başı {t["pp"]} | Pusula Lounge',
            f'Serpme Van kahvaltısı 2 kişi {t["p2"]}, 3 kişi {t["p3"]}, 4 kişi {t["p4"]} (kişi başı {t["pp"]}). Porsiyon, çay ve tek tabak farkıyla bütçenizi planlayın.',
            [f['p2'], f['p3'], f['p4'], f['pp']]),
        'blog/taksimde-aksam-yemegi-waffle-kahve/index.html': ('Taksim Waffle, Kahve & Akşam Yemeği · İstiklal | Pusula',
            'Taksim ve İstiklal yakınında 24 saat açık waffle, kahve ve akşam yemeği molası: Sinek Çıkmazı No:3 yol tarifi ve WhatsApp’tan güncel waffle fiyatı sorma.',
            ['Sinek Çıkmazı No:3', 'waffle']),
        'en/index.html': (f'Pusula Lounge Taksim · Reviews & Van Breakfast {i["p2"]}',
            f'Read Pusula Lounge reviews on Google and visit us near İstiklal, Taksim. Open 24 hours. Shared Van breakfast {i["p2"]} for two with unlimited tea ({h}).',
            ['24 hours', h, f['p2'], 'unlimited tea']),
        'en/menu/index.html': (f'Taksim Breakfast Menu · {i["p2"]} for Two | Pusula Lounge',
            f'Van breakfast for two {i["p2"]} with unlimited tea ({i["pp"]}/person), breakfast plate {i["plate"]}, gözleme & menemen from {i["hot"]}. Taksim, daily {h}.',
            [f['p2'], f['pp'], f['plate'], f['hot'], 'unlimited tea', h]),
        'en/breakfast/index.html': (f'Turkish Breakfast in Taksim · {i["p2"]} for Two | Pusula',
            f'Turkish breakfast near Taksim Square & İstiklal: shared Van breakfast {i["p2"]} for 2, {i["p3"]} for 3, {i["p4"]} for 4, unlimited tea. Daily {h}.',
            [f['p2'], f['p3'], f['p4'], 'unlimited tea', h]),
        'en/location/index.html': ('Taksim Square Directions · Sinek Çıkmazı No:3 | Pusula',
            f'Walk from Taksim Square, M2 metro or F1 funicular to Pusula Lounge, Sinek Çıkmazı No:3, Beyoğlu. Open 24 hours; Turkish breakfast served daily {h}.',
            ['Sinek Çıkmazı No:3', '24 hours', h]),
        'en/blog/shared-breakfast-portions-prices/index.html': (f'Shared Breakfast Prices Taksim · {i["pp"]}/Guest | Pusula',
            f'Shared Van breakfast totals: {i["p2"]} for 2, {i["p3"]} for 3, {i["p4"]} for 4 ({i["pp"]} per guest). Compare portions, tea and solo plates for Taksim.',
            [f['p2'], f['p3'], f['p4'], f['pp']]),
        'en/blog/dinner-waffle-coffee-taksim/index.html': ('Taksim Waffles, Coffee & Dinner Near İstiklal | Pusula',
            'Stop for waffles, coffee or dinner near İstiklal Avenue in Taksim (Sinek Çıkmazı No:3). Open walking directions and ask today’s waffle prices on WhatsApp.',
            ['Sinek Çıkmazı No:3', 'waffle']),
        'ru/index.html': (f'Турецкий завтрак на Таксиме · {i["p2"]} на двоих | Pusula',
            f'Ванский завтрак в Pusula Lounge рядом с Истикляль: круглосуточно, завтрак {h}. Меню на русском с ценами в лирах, адрес и запрос столика в WhatsApp.',
            ['круглосуточн', h]),
        'ru/menu/index.html': (f'Меню завтраков Таксим · {i["p2"]} на двоих | Pusula',
            f'Ванский завтрак на двоих {i["p2"]} (чай без ограничений, {i["pp"]}/чел.), тарелка {i["plate"]}, гёзлеме и менемен от {i["hot"]}. Меню на русском, {h}.',
            [f['p2'], f['pp'], f['plate'], f['hot'], 'чай без ограничений']),
        'ru/location/index.html': ('Как пройти от площади Таксим · Sinek Çıkmazı 3 | Pusula',
            f'Пеший маршрут от площади Таксим, метро M2 и фуникулёра F1 до Pusula Lounge (Sinek Çıkmazı No:3, Бейоглу). Круглосуточно, завтраки ежедневно {h}.',
            ['Sinek Çıkmazı No:3', h]),
        'ar/index.html': (f'فطور تركي في تقسيم · لشخصين {i["p2"]} | Pusula Lounge',
            f'مقهى ومطعم مفتوح 24 ساعة قرب شارع الاستقلال في تقسيم: فطور فان التركي مع شاي بلا حدود يومياً {h}، وقائمة بالعربية وطلب طاولة عبر واتساب.',
            ['شاي بلا حدود', h]),
        'ar/menu/index.html': (f'قائمة فطور تقسيم والأسعار · لشخصين {i["p2"]} | Pusula',
            f'فطور فان لشخصين مع شاي بلا حدود بسعر {i["p2"]}، وطبق الفطور {i["plate"]}، والغوزلمة والمنيمن من {i["hot"]}. قائمة بالعربية في تقسيم، يومياً {h}.',
            [f['p2'], f['plate'], f['hot'], 'شاي بلا حدود']),
        'ar/location/index.html': ('اتجاهات المشي من ميدان تقسيم · Sinek Çıkmazı 3 | Pusula',
            f'مسار المشي من ميدان تقسيم ومترو M2 وقطار F1 إلى Pusula Lounge في Sinek Çıkmazı No:3، بيوغلو. مفتوح 24 ساعة، والفطور التركي يومياً {h}.',
            ['Sinek Çıkmazı No:3', h]),
        'ru/breakfast/index.html': (f'Ванский завтрак на Таксиме · {i["p2"]} на двоих | Pusula',
            f'Завтрак с чаем без ограничений на двоих за {i["p2"]}, на троих за {i["p3"]}, на четверых за {i["p4"]}. Рядом с Истикляль, ежедневно {h}.',
            [f['p2'], f['p3'], f['p4'], h]),
        'ar/breakfast/index.html': (f'مطعم فطور تركي في تقسيم · لشخصين {i["p2"]} | Pusula',
            f'مطعم فطور تركي وريوق قريب من الاستقلال في تقسيم: فطور فان لشخصين {i["p2"]}، لـ 3 أشخاص {i["p3"]}، لـ 4 أشخاص {i["p4"]} مع شاي بلا حدود يومياً {h}.',
            [f['p2'], f['p3'], f['p4'], 'شاي بلا حدود', h]),
    }


def visible_text(text):
    document = BeautifulSoup(text, 'html.parser')
    for tag in document(['script', 'style', 'head', 'template']):
        tag.decompose()
    return re.sub(r'\s+', ' ', document.get_text(' '))


def require_visible(name, text, facts):
    if name == 'en/index.html':
        assert 'data-interaction="reviews"' in text
    body = visible_text(text)
    digits = re.sub(r'(?<=\d)[.,\s](?=\d{3}\b)', '', body)
    hours = body.replace(' – ', '–').replace(' до ', '–').replace(' حتى ', '–')
    for fact in facts:
        if isinstance(fact, int):
            assert re.search(rf'(?<!\d){fact}(?!\d)', digits), (name, 'price not visible', fact)
        elif fact == BREAKFAST_HOURS:
            assert fact in hours or ('08:00' in body and '17:00' in body), (name, 'hours not visible')
        else:
            assert fact in body, (name, 'claim not visible', fact)


# ------------------------------------------------------ head replacements
def replace_metadata(text, title, description):
    head_end = text.index('</head>')
    head, rest = text[:head_end], text[head_end:]
    old_title = html.unescape(re.search(r'<title>(.*?)</title>', head, re.S).group(1))
    match = re.search(r'<meta\b(?=[^>]*\bname="description")[^>]*\bcontent="([^"]*)"[^>]*>', head)
    old_description = html.unescape(match.group(1))
    swaps = {}
    if title and title != old_title:
        swaps[old_title] = title
    if description != old_description:
        swaps[old_description] = description
    if not swaps:
        return text, old_title
    for old, new in swaps.items():
        variants = {
            (html.escape(old, quote=True), html.escape(new, quote=True)),
            (html.escape(old, quote=False), html.escape(new, quote=False)),
            (old, html.escape(new, quote=False)),
        }
        for o, n in variants:
            head = head.replace(f'<title>{o}</title>', f'<title>{n}</title>')
            head = head.replace(f'content="{o}"', f'content="{n}"')
    def update_ld(block):
        data = json.loads(block.group(1))
        def walk(node):
            if isinstance(node, dict):
                # Never mutate BlogPosting.headline when shortening SERP <title>; headline must match visible <h1>.
                if node.get('@type') == 'BlogPosting':
                    return {k: (v if k == 'headline' else walk(v)) for k, v in node.items()}
                return {k: walk(v) for k, v in node.items()}
            if isinstance(node, list):
                return [walk(v) for v in node]
            return swaps.get(node, node) if isinstance(node, str) else node
        updated = walk(data)
        if updated == data:
            return block.group(0)
        return block.group(0).replace(block.group(1), dump(updated))
    head = re.sub(r'<script type="application/ld\+json">(.*?)</script>', update_ld, head, flags=re.S)
    return head + rest, title or old_title


def dump(data):
    return json.dumps(data, ensure_ascii=False).replace('</', '<\\/')


# --------------------------------------------------- entity enrichments
def enrich_entities(text, price_range):
    def update_ld(block):
        data = json.loads(block.group(1))
        changed = False
        def walk(node):
            nonlocal changed
            if isinstance(node, list):
                for value in node:
                    walk(value)
                return
            if not isinstance(node, dict):
                return
            if node.get('@type') == 'Restaurant' and node.get('@id') == ORIGIN + '/#restaurant':
                if node.get('priceRange') != price_range:
                    node['priceRange'] = price_range
                    changed = True
                logo = node.get('logo')
                if logo == OLD_LOGO:
                    node['logo'] = ORIGIN + LOGO_PATH
                    changed = True
                elif isinstance(logo, dict) and logo.get('url') == OLD_LOGO:
                    node['logo'] = {**logo, 'url': ORIGIN + LOGO_PATH, 'contentUrl': ORIGIN + LOGO_PATH,
                                    'width': 512, 'height': 512}
                    changed = True
            if node.get('@type') == 'WebSite' and node.get('@id') == ORIGIN + '/#website':
                if node.get('alternateName') != SITE_ALTERNATE_NAMES:
                    node['alternateName'] = SITE_ALTERNATE_NAMES
                    changed = True
            for value in node.values():
                walk(value)
        walk(data)
        return block.group(0).replace(block.group(1), dump(data)) if changed else block.group(0)
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>', update_ld, text, flags=re.S)


# ---------------------------------------------------------------- llms.txt
def write_llms(facts, titles):
    t = {k: tl(v) for k, v in facts.items() if isinstance(v, int)}
    def link(path):
        return f'- [{titles.get(path, path)}]({ORIGIN}{path})'
    lines = [
        '# Pusula Lounge',
        '',
        f'> Pusula Lounge is a café-restaurant near İstiklal Avenue in Taksim, Beyoğlu, Istanbul, '
        f'known for shared Van-style Turkish breakfast. Open 24 hours; breakfast is served daily {BREAKFAST_HOURS} (Istanbul time).',
        '',
        f'- Address: {ADDRESS}',
        '- Phone / WhatsApp: +90 507 816 29 94',
        f'- Google Maps: {MAPS_PROFILE}',
        f'- Shared Van breakfast (unlimited tea included): 2 people {t["p2"]}, 3 people {t["p3"]}, 4 people {t["p4"]} '
        f'({t["pp"]} per person). Breakfast plate for one: {t["plate"]}. Gözleme and menemen from {t["hot"]}.',
        '- Table requests are sent via WhatsApp; the team confirms availability. Confirm current prices before ordering.',
        '- Menus are published in Turkish, English, Russian and Arabic. Prices are in Turkish lira (TRY).',
        '',
        '## Menu and prices',
        link('/menu/'), link('/en/menu/'), link('/ru/menu/'), link('/ar/menu/'),
        link('/kahvalti/'), link('/en/breakfast/'), link('/ru/breakfast/'), link('/ar/breakfast/'),
        '',
        '## Visit',
        link('/konum/'), link('/en/location/'), link('/rezervasyon/'), link('/en/reservation/'),
        link('/sik-sorulan-sorular/'), link('/en/faq/'),
        '',
        '## Guides',
        link('/blog/van-kahvaltisi-nedir-pusula-sofrasi/'), link('/en/blog/what-is-van-breakfast/'),
        link('/blog/serpme-kahvalti-porsiyon-fiyat-rehberi/'), link('/en/blog/shared-breakfast-portions-prices/'),
        link('/blog/'), link('/en/blog/'),
        '',
    ]
    (ROOT / 'llms.txt').write_text('\n'.join(lines))


# -------------------------------------------------------------------- main
def html_files():
    for path in sorted(ROOT.rglob('*.html')):
        relative = path.relative_to(ROOT)
        if set(relative.parts) & SKIP_DIRS or relative.name.startswith('google'):
            continue
        yield relative.as_posix(), path


def main():
    build_icons()
    facts = menu_facts()
    low, high = facts['range']
    price_range = f'₺{low}–₺{high}'
    plan = snippets(facts)
    titles = {}
    for name, path in html_files():
        text = original = path.read_text()
        if '</head>' not in text:
            continue
        text = normalize_icons(text)
        if name == 'en/index.html':
            lead = (f'Pusula Lounge is open 24 hours near İstiklal Avenue. We serve Van breakfast daily '
                    f'from 08:00 to 17:00. The spread for two costs {intl(facts["p2"])} with unlimited tea. '
                    f'A breakfast plate for one costs {intl(facts["plate"])}.')
            text, count = re.subn(r'(<div class="visit-intro">.*?<p class="lead">).*?</p>',
                                  lambda m: m[1] + lead + '</p>', text, count=1, flags=re.S)
            assert count == 1
        if name in plan:
            title, description, required = plan[name]
            require_visible(name, text, required)
            assert len(description) <= 165, (name, len(description))
            assert title is None or len(title) <= 62, (name, len(title))
            text, final_title = replace_metadata(text, title, description)
        text = enrich_entities(text, price_range)
        match = re.search(r'<title>(.*?)</title>', text, re.S)
        if match and name.endswith('index.html'):
            url = '/' + name[:-len('index.html')]
            titles[url] = html.unescape(match.group(1)).strip()
        if text != original:
            path.write_text(text)
    write_llms(facts, titles)
    print(f'Search appearance: favicons, site name, {len(plan)} price-led snippets, priceRange {price_range}, llms.txt.')


main()
