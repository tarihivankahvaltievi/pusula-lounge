"""Deep SEO & GEO optimization pass: AI discovery (robots/llms/llms-full), rich entity
metadata, speakable BlogPosting schemas, commercial landing FAQs, crisp CTR titles,
LCP fetchpriority on international landing pages, and Vercel GEO headers.

Runs after build_search_appearance.py and before build_ads_measurement.py.
Every price, hour, menu item and FAQ answer is derived from published site sources.
"""
from pathlib import Path
from urllib.parse import urlsplit
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from lounge_pages import MENUS
from business_entity import ADDRESS, LATITUDE, LONGITUDE, MAPS_PLACE_ID, MAPS_PROFILE, POSTAL_CODE, TAKSIM_SQUARE_DIRECTIONS

ROOT = Path(sys.argv[1]).resolve()
ORIGIN = 'https://www.pusulalounge.com'
SKIP_DIRS = {'.git', 'scripts', 'seo', 'node_modules'}
BREAKFAST_HOURS = '08:00–17:00'

RESTAURANT_DESCRIPTIONS = {
    'tr': (
        'Taksim ve İstiklal Caddesi yakınında 24 saat açık kafe-restoran. '
        'Her gün 08:00–17:00 arasında sınırsız çaylı serpme Van kahvaltısı, '
        'kahvaltı tabağı, gözleme, menemen, kahve ve akşam yemeği sunar.'
    ),
    'en': (
        '24-hour café-restaurant near Taksim Square and İstiklal Avenue in Beyoğlu, Istanbul. '
        'Known for shared Van-style Turkish breakfast with unlimited tea served daily 08:00–17:00, '
        'plus solo breakfast plates, gözleme, menemen, coffee and dinner.'
    ),
    'ru': (
        'Круглосуточное кафе-ресторан рядом с площадью Таксим и улицей Истикляль в Стамбуле. '
        'Ванский турецкий завтрак с безлимитным чаем ежедневно 08:00–17:00, меню на русском с ценами в лирах.'
    ),
    'ar': (
        'مقهى ومطعم مفتوح 24 ساعة قرب ميدان تقسيم وشارع الاستقلال في بيوغلو بإسطنبول. '
        'يشتهر بفطور فان التركي للمشاركة مع شاي بلا حدود يومياً من 08:00 إلى 17:00 وقائمة طعام بالعربية.'
    ),
    'ko': (
        '이스탄불 베이올루 탁심 광장과 이스티클랄 거리 인근 24시간 운영 카페·레스토랑. '
        '매일 08:00–17:00 무제한 차가 포함된 반(Van) 스타일 터키식 조식을 제공합니다.'
    ),
    'zh': (
        '位于伊斯坦布尔贝伊奥卢塔克西姆广场与独立大街附近的24小时咖啡餐厅，'
        '每日 08:00–17:00 提供含无限续杯红茶的凡城风味土耳其早餐。'
    ),
}

AREA_SERVED = [
    {'@type': 'Place', 'name': 'Taksim, Beyoğlu, Istanbul'},
    {'@type': 'Place', 'name': 'İstiklal Avenue, Beyoğlu, Istanbul'},
    {'@type': 'Place', 'name': 'Beyoğlu, Istanbul'},
    {'@type': 'Place', 'name': 'Karaköy & Galata, Beyoğlu, Istanbul'},
    {'@type': 'Place', 'name': 'Şişli & Nişantaşı, Istanbul'},
    {'@type': 'Place', 'name': 'Sultanahmet & Fatih, Istanbul'},
]

KNOWS_LANGUAGE = ['tr', 'en', 'ru', 'ar', 'ko', 'zh']
SERVES_CUISINE = ['Turkish', 'Van breakfast', 'Breakfast', 'Cafe']

# Fix overlong blog <title> tags (61–74 chars -> 50–58 chars) to prevent SERP truncation.
# Keeps visible <h1> and BlogPosting.headline untouched.
CRISP_BLOG_TITLES = {
    'blog/istiklal-kahvalti-ulasim-gezi/index.html': 'İstiklal’de Kahvaltı ve Gezi Planı · Pusula Lounge',
    'blog/kahvaltidan-sonra-beyoglu-sanat-muze/index.html': 'Kahvaltıdan Sonra Beyoğlu: Salt, Pera · Pusula Lounge',
    'blog/taksimde-kalabalik-grup-kahvaltisi/index.html': 'Taksim’de Kalabalık Grup Kahvaltısı · Pusula Lounge',
    'blog/van-kahvaltisi-nedir-pusula-sofrasi/index.html': 'Van Kahvaltısı Nedir? Pusula Sofrası · Pusula Lounge',
    'blog/taksimde-erken-kahvalti-otel-cikisi/index.html': 'Otel Çıkışı Öncesi Taksim’de Kahvaltı · Pusula Lounge',
    'blog/taksimde-kahvalti-plani/index.html': 'Taksim Kahvaltı Mekânları İçin Seçim Rehberi | Pusula',
    'blog/taksim-24-saat-acik-kafe/index.html': 'Taksim 24 Saat Açık Kafe & Kahvaltı · İstiklal | Pusula',
    'blog/pusula-lounge-yorumlar-taksim/index.html': 'Pusula Lounge Yorumlar · Taksim Van Kahvaltısı & 7/24 Kafe',
    'en/blog/beyoglu-breakfast-museums/index.html': 'After Breakfast in Beyoğlu: Museums · Pusula Lounge',
    'en/blog/early-breakfast-before-checkout-taksim/index.html': 'Early Breakfast Before Checkout Taksim · Pusula',
    'en/blog/istiklal-breakfast-walk-directions/index.html': 'Breakfast & Walk on İstiklal, Taksim · Pusula Lounge',
    'en/blog/turkish-breakfast-taksim/index.html': 'Turkish Breakfast in Taksim: Visit Guide · Pusula',
    'en/blog/24-hour-cafe-taksim-istiklal/index.html': '24-Hour Cafe Near Taksim & İstiklal · Open 24/7 | Pusula',
    'en/blog/pusula-lounge-reviews-taksim/index.html': 'Pusula Lounge Reviews · Taksim Van Breakfast & 24/7 Cafe',
}

SPECULATION_RULES = (
    '<script type="speculationrules">'
    '{"prefetch":[{"tag":"pusula-same-origin","where":{"and":[{"href_matches":"/*"},'
    '{"not":{"href_matches":"/404.html"}},{"not":{"selector_matches":"[rel~=nofollow]"}}]},'
    '"eagerness":"moderate"}]}'
    '</script>'
)


def dump(data):
    return json.dumps(data, ensure_ascii=False).replace('</', '<\\/')


def tl(value):
    return f'{value:,}'.replace(',', '.') + ' TL'


def intl(value):
    return f'{value:,} TL'


def extract_menu_data(rel_path):
    """Extract MenuSection / MenuItem structured data from a localized menu page."""
    soup = BeautifulSoup((ROOT / rel_path).read_text(), 'html.parser')
    for block in soup.select('script[type="application/ld+json"]'):
        data = json.loads(block.string)
        for node in data.get('@graph', [data]):
            if node.get('@type') == 'Menu' and node.get('hasMenuSection'):
                return node['hasMenuSection']
    return []


def extract_faq_pairs(rel_path):
    """Extract verified Q&A pairs from a published FAQ page."""
    soup = BeautifulSoup((ROOT / rel_path).read_text(), 'html.parser')
    pairs = []
    for block in soup.select('script[type="application/ld+json"]'):
        data = json.loads(block.string)
        for node in data.get('@graph', [data]):
            if node.get('@type') == 'FAQPage':
                for item in node.get('mainEntity', []):
                    q = item.get('name', '').strip()
                    a = item.get('acceptedAnswer', {}).get('text', '').strip()
                    if q and a:
                        pairs.append((q, a))
    return pairs


def menu_facts():
    sections = extract_menu_data('menu/index.html')
    items = {}
    for sec in sections:
        for item in sec.get('hasMenuItem', []):
            key = item['@id'].split('#', 1)[1]
            items[key] = item
    serpme = {o['name']: int(o['price']) for o in items['serpme-van-kahvaltisi']['offers']}
    hot = [
        int(o['price'])
        for k, it in items.items()
        if k.endswith(('-gozleme', '-menemen'))
        for o in it['offers']
    ]
    return {
        'p2': serpme['2 kişilik'],
        'p3': serpme['3 kişilik'],
        'p4': serpme['4 kişilik'],
        'pp': serpme['2 kişilik'] // 2,
        'plate': int(items['kahvalti-tabagi']['offers'][0]['price']),
        'pisi': int(items['pisi-tabagi']['offers'][0]['price']),
        'hot': min(hot),
    }


def landing_faqs(facts):
    t = {k: tl(v) for k, v in facts.items()}
    i = {k: intl(v) for k, v in facts.items()}
    return {
        'kahvalti/index.html': (
            'Kahvaltı hakkında sorular',
            [
                ('Üç kişilik masa talebini nasıl gönderirim?',
                 f'Üç kişilik Van kahvaltısı toplam {t["p3"]}. Porsiyonu seçip İstanbul saatine göre geliş zamanınızı belirtin. WhatsApp üzerinden gelen işletme onayıyla masanız kesinleşir.'),
                ('Öğleden sonra serpme kahvaltı sipariş edebilir miyiz?',
                 'Evet. Kahvaltı servisi her gün 17.00’de biter. Formda kahvaltı için seçilebilen son geliş saati 16.30. Geç kalacaksanız yola çıkmadan önce ekibe yazın.'),
                (
                    'Serpme kahvaltı kişi başı ne kadar?',
                    f'Serpme Van kahvaltısı 2 kişi için {t["p2"]}, 3 kişi için {t["p3"]}, 4 kişi için {t["p4"]}’dir (2 ve 4 kişide kişi başı {t["pp"]}). Sınırsız çay serpme kahvaltıya dahildir; güncel fiyatları sipariş öncesinde ekibimizle teyit edebilirsiniz.',
                ),
                (
                    'Tek kişilik kahvaltı veya sıcak seçenekler var mı?',
                    f'Evet. Tek kişilik kahvaltı tabağı {t["plate"]} (çay dahil), pişi tabağı {t["pisi"]}’dir. Ayrı sıcak seçenek olarak gözleme ve menemen çeşitleri {t["hot"]}’den başlar.',
                ),
                (
                    'Kahvaltı saat kaçta servis ediliyor?',
                    f'Pusula Lounge her gün 24 saat açıktır; kahvaltı servisi her gün {BREAKFAST_HOURS} saatleri arasında yapılır. Geç kahvaltı planlayanlar 17:00’ye kadar sofra kurabilir.',
                ),
                (
                    'Taksim Meydanı ve İstiklal Caddesi’nden nasıl ulaşılır, rezervasyon gerekir mi?',
                    'Adresimiz Katip Mustafa Çelebi Mahallesi, Küçük Parmak Kapı Sokak, Sinek Çıkmazı No:3, Beyoğlu’ndadır ve Taksim Meydanı ile İstiklal Caddesi’ne yürüyüş mesafesindedir. Özellikle hafta sonu ve gruplar için WhatsApp üzerinden masa talebi gönderebilirsiniz; ekibimiz uygunluğu teyit eder.',
                ),
            ],
        ),
        'en/breakfast/index.html': (
            'Quick answers about Turkish breakfast in Taksim',
            [
                ('Can I get Turkish breakfast in Taksim after lunch?',
                 'Yes. Pusula Lounge serves Van breakfast until 5 pm every day. The last breakfast arrival time on our form is 4:30 pm Istanbul time. If you are running late, check with the team before setting out.'),
                ('What is the price for a family of three and how do we book?',
                 f'The shared spread for three costs {i["p3"]} in total, including unlimited tea. Choose the three-person option, set your date and time and send the WhatsApp request. Wait for our team to confirm your table.'),
                (
                    'How much is the shared Van-style Turkish breakfast at Pusula Lounge?',
                    f'Shared Van breakfast with unlimited tea is {i["p2"]} for 2 guests, {i["p3"]} for 3 guests, and {i["p4"]} for 4 guests ({i["pp"]} per person for 2 or 4). Please confirm current prices with our team before ordering.',
                ),
                (
                    'Can solo guests order breakfast without a shared spread?',
                    f'Yes. The single breakfast plate with tea is {i["plate"]}, the pişi plate is {i["pisi"]}, and freshly made gözleme or menemen start from {i["hot"]}.',
                ),
                (
                    'What are the breakfast serving hours near Taksim Square?',
                    f'Pusula Lounge is open 24 hours a day, and Turkish breakfast is served daily from {BREAKFAST_HOURS} (Istanbul time), making it suitable for both early and late breakfast.',
                ),
                (
                    'How do I walk from Taksim Square or İstiklal Street and request a table?',
                    'Walk along İstiklal Avenue from Taksim Square and turn onto Küçük Parmak Kapı Sokak to Sinek Çıkmazı No:3, Beyoğlu. You can send a table request on WhatsApp in English and our team will confirm availability.',
                ),
            ],
        ),
        'ru/breakfast/index.html': (
            'Вопросы о завтраке в Pusula Lounge',
            [
                ('Сколько стоит ванский завтрак с чаем?',
                 f'На двоих — {i["p2"]}, на троих — {i["p3"]}, на четверых — {i["p4"]}. Чай без ограничений входит в стоимость набора.'),
                ('Что заказать на одного?',
                 f'Тарелка с чаем стоит {i["plate"]}, порция пиши — {i["pisi"]}. Состав каждого блюда указан в меню.'),
                ('Можно ли позавтракать после полудня?',
                 'Да, завтраки подают ежедневно с 08:00 до 17:00 по стамбульскому времени. Само кафе работает круглосуточно.'),
                ('Как забронировать столик?',
                 'Укажите дату, время и число гостей в форме и отправьте запрос через WhatsApp. Дождитесь подтверждения от кафе.'),
            ],
        ),
        'ar/breakfast/index.html': (
            'إجابات سريعة عن فطور فان التركي في تقسيم',
            [
                ('كم يكلف الريوق لعائلة من ثلاثة أشخاص في تقسيم؟',
                 f'سعر فطور فان لثلاثة أشخاص في بوصلة لاونج هو {i["p3"]} للمائدة كاملة مع شاي بلا حدود. تشمل المائدة أجبان فان والمنيمن والعسل والقشطة. تُحسب الطلبات الإضافية بشكل منفصل.'),
                ('هل يمكننا طلب فطور تركي بعد الظهر قرب شارع الاستقلال؟',
                 'نعم، نقدّم الفطور يومياً حتى الخامسة مساءً بتوقيت إسطنبول. آخر موعد وصول متاح في نموذج الفطور هو الرابعة والنصف عصراً. إذا تأخرتم، راسلونا قبل التوجه إلى المطعم.'),
                ('نحن أكثر من أربعة أشخاص، كيف نعرف الكمية والسعر؟',
                 'أدخلوا العدد الفعلي للضيوف في نموذج الحجز وأرسلوا الموعد عبر واتساب. اسألوا الفريق عن عدد وجبات المشاركة المناسبة والسعر الإجمالي قبل تأكيد الطاولة.'),
                ('ماذا أكتب في خرائط Google للوصول إلى بوصلة لاونج؟',
                 'ابحث عن Pusula Lounge مع العنوان التركي Sinek Çıkmazı No:3, Beyoğlu, İstanbul. من ميدان تقسيم اتجه إلى شارع الاستقلال ثم إلى Küçük Parmak Kapı Sokak للوصول إلى الزقاق.'),
                (
                    'كم سعر فطور فان التركي للمشاركة في Pusula Lounge؟',
                    f'فطور فان للمشاركة مع شاي بلا حدود بسعر {i["p2"]} لشخصين، و{i["p3"]} لـ 3 أشخاص، و{i["p4"]} لـ 4 أشخاص ({i["pp"]} للفرد عند طلب وجبة لشخصين أو لأربعة). يرجى تأكيد الأسعار الحالية مع الفريق قبل الطلب.',
                ),
                (
                    'كيف أطلب طاولة فطور قرب شارع الاستقلال في تقسيم؟',
                    'افتح نموذج الحجز بالعربية واختر الفطور. حدّد التاريخ والساعة بتوقيت إسطنبول وعدد الأشخاص، ثم أرسل الطلب في واتساب. يصبح الحجز مؤكداً بعد ردّ المطعم بالموافقة.',
                ),
                (
                    'هل تتوفر وجبة فطور لشخص واحد أو أطباق ساخنة؟',
                    f'نعم. طبق الفطور لشخص واحد مع الشاي بسعر {i["plate"]}، وطبق البيشي {i["pisi"]}، كما تبدأ الغوزلمة والمنيمن الطازج من {i["hot"]}.',
                ),
                (
                    'ما هي ساعات تقديم الفطور قرب ميدان تقسيم وشارع الاستقلال؟',
                    f'Pusula Lounge مفتوح 24 ساعة يومياً، ويُقدّم الفطور التركي يومياً من {BREAKFAST_HOURS} بتوقيت إسطنبول، ما يجعله مناسباً للفطور المبكر والمتأخر.',
                ),
                (
                    'كيف أصل من ميدان تقسيم وشارع الاستقلال وأطلب طاولة؟',
                    'امشِ في شارع الاستقلال من ميدان تقسيم ثم انعطف إلى Küçük Parmak Kapı Sokak حتى Sinek Çıkmazı No:3 في بيوغلو. يمكنك إرسال طلب طاولة عبر واتساب بالعربية ليؤكد الفريق توفر الطاولة.',
                ),
                (
                    'هل يناسب فطور بوصلة لاونج العائلات الخليجية والعربية من حيث المكونات؟',
                    'تعتمد سفرة فطور فان على الأجبان التركية والبيض والزبدة والعسل والقشطة والزيتون والخضار الطازجة والشاي بلا حدود بدون لحم خنزير. يُنصح دائماً بمراجعة تفاصيل أي طبق أو حساسية غذائية مع الفريق قبل الطلب.',
                ),
                (
                    'هل يمكننا زيارة بوصلة لاونج ليلاً للقهوة التركية والوافل بعد إغلاق الفطور؟',
                    f'نعم. الفطور يُقدّم يومياً {BREAKFAST_HOURS}، لكن المقهى مفتوح 24 ساعة يومياً للقهوة التركية والشاي والوافل الطازج والعشاء قرب شارع الاستقلال. راسلنا عبر واتساب للتأكد من الأصناف المتوفرة وطلب طاولة.',
                ),
            ],
        ),
        'blog/taksim-24-saat-acik-kafe/index.html': (
            'Taksim’de 24 saat açık kafe hakkında sık sorulan sorular',
            [
                (
                    'Taksim ve İstiklal yakınında 7/24 açık oturmalı kafe var mı?',
                    f'Evet. Pusula Lounge ({ADDRESS}) haftanın 7 günü 24 saat açıktır. Gece kahve, çay, waffle, tatlı ve yemek; her gün {BREAKFAST_HOURS} arasında ise serpme Van kahvaltısı servis edilir.',
                ),
                (
                    'Gece saatlerinde serpme kahvaltı veriliyor mu?',
                    f'Hayır. Mekân 24 saat açıktır ancak serpme Van kahvaltısı her gün {BREAKFAST_HOURS} saatleri arasında sunulur. Gece saatlerindeki kahve, waffle ve yemek seçenekleri için tek tıkla WhatsApp’tan bilgi alabilirsiniz.',
                ),
                (
                    'Gece veya erken sabah için nasıl masa ayırtabilirim?',
                    'Ön ödeme gerekmez. Sayfadaki tek tık WhatsApp bağlantısıyla ya da +90 507 816 29 94 numarasından doğrudan masa uygunluğunu teyit edebilirsiniz.',
                ),
            ],
        ),
        'en/blog/24-hour-cafe-taksim-istiklal/index.html': (
            'Frequently asked questions about our 24-hour cafe in Taksim',
            [
                (
                    'Is Pusula Lounge a true 24-hour sit-down cafe near Taksim Square and İstiklal?',
                    f'Yes. Pusula Lounge ({ADDRESS}) is open 24 hours a day, 7 days a week for indoor seating, coffee, tea, waffles, desserts and dinner, with Van Turkish breakfast served daily {BREAKFAST_HOURS}.',
                ),
                (
                    'Can I order Turkish breakfast late at night?',
                    f'The cafe is open 24/7, while the shared Van Turkish breakfast is served daily from {BREAKFAST_HOURS} (Istanbul time). Message us in one tap on WhatsApp for overnight coffee, waffle and dinner availability.',
                ),
                (
                    'Do I need prepayment to reserve a table?',
                    'No prepayment is required. Use the 1-tap WhatsApp link on this page or call +90 507 816 29 94 so our team can confirm table availability directly.',
                ),
            ],
        ),
        'blog/taksimde-aksam-yemegi-waffle-kahve/index.html': (
            'Taksim’de waffle, kahve ve akşam yemeği hakkında sık sorulan sorular',
            [
                (
                    'Taksim’de Pusula Lounge’da sadece waffle ve kahve için oturabilir miyim?',
                    'Evet. Yemek siparişi vermeden yalnızca taze waffle, tatlı, çay veya kahve molası için Sinek Çıkmazı No:3’teki oturma alanımıza gelebilirsiniz.',
                ),
                (
                    'Waffle ve akşam yemeği saat kaça kadar servis ediliyor?',
                    f'Pusula Lounge haftanın 7 günü 24 saat açıktır. Kahvaltı servisi {BREAKFAST_HOURS} arasındadır; waffle, kahve ve akşam yemeklerinin o günkü güncel çeşitleri ile fiyatlarını tek tıkla WhatsApp’tan ekibimize sorabilirsiniz.',
                ),
                (
                    'Waffle veya akşam yemeği için rezervasyon gerekir mi?',
                    'Ön ödeme gerekmez; özellikle akşam ve hafta sonu grupları için tek tık WhatsApp bağlantısıyla masa uygunluğunu teyit edebilirsiniz.',
                ),
            ],
        ),
        'en/blog/dinner-waffle-coffee-taksim/index.html': (
            'Quick answers about waffles, coffee and dinner in Taksim',
            [
                (
                    'Can I visit Pusula Lounge just for waffles and coffee near İstiklal?',
                    'Yes. You are welcome to stop by Sinek Çıkmazı No:3 just for freshly made waffles, desserts, Turkish tea or coffee without ordering a full meal.',
                ),
                (
                    'What hours are waffles, coffee and dinner served?',
                    f'Pusula Lounge is open 24 hours daily (breakfast is served {BREAKFAST_HOURS}). Tap our WhatsApp link to confirm today’s waffle toppings, dinner items and prices.',
                ),
                (
                    'Do I need a reservation for waffles or dinner?',
                    'Walk-ins are welcome, and for evenings or groups you can check table availability in 1 tap on WhatsApp with no prepayment.',
                ),
            ],
        ),
        'blog/pusula-lounge-yorumlar-taksim/index.html': (
            'Pusula Lounge yorumları ve ziyaret hakkında sık sorulan sorular',
            [
                (
                    'Pusula Lounge güncel misafir yorumlarını nereden okuyabilirim?',
                    'Tüm doğrulanmış güncel misafir yorumları, puanlar ve gerçek masa fotoğrafları Google Haritalar’daki Pusula Lounge kaydında yayınlanır.',
                ),
                (
                    'Pusula Lounge saat kaçta açılıyor ve kahvaltı saatleri nedir?',
                    f'Pusula Lounge haftanın 7 günü 24 saat açıktır. Sınırsız çaylı serpme Van kahvaltısı (2 kişi {t["p2"]}) ve tek kişilik kahvaltı tabağı ({t["plate"]}) her gün {BREAKFAST_HOURS} arasında servis edilir.',
                ),
                (
                    'Masa ayırtmak için ön ödeme gerekiyor mu?',
                    'Hayır, ön ödeme alınmaz. Sayfadaki tek tık WhatsApp bağlantısıyla veya +90 507 816 29 94 numarasından masa uygunluğunu teyit edebilirsiniz.',
                ),
            ],
        ),
        'en/blog/pusula-lounge-reviews-taksim/index.html': (
            'Frequently asked questions about Pusula Lounge reviews',
            [
                (
                    'Where can I read verified Pusula Lounge reviews?',
                    'All live, verified guest reviews, ratings and visitor photos are published directly on our official Google Maps listing near Taksim Square.',
                ),
                (
                    'What are Pusula Lounge’s opening hours and breakfast prices?',
                    f'Pusula Lounge is open 24 hours daily. Shared Van Turkish breakfast with unlimited tea is {i["p2"]} for 2 guests (solo plate {i["plate"]}), served daily {BREAKFAST_HOURS}.',
                ),
                (
                    'How can I reserve a table without prepayment?',
                    'Tap the 1-tap WhatsApp link on this page or call +90 507 816 29 94 so our team can confirm table availability directly.',
                ),
            ],
        ),
        'konum/index.html': (
            'Ulaşım ve ziyaret hakkında sık sorulan sorular',
            [
                (
                    'Pusula Lounge’un tam adresi ve konumu nedir?',
                    f'Tam adresimiz {ADDRESS} (posta kodu {POSTAL_CODE}). İstiklal Caddesi üzerindeki Küçük Parmak Kapı Sokak girişinden hemen içeridedir.',
                ),
                (
                    'Taksim M2 metro veya F1 fünikülerden nasıl yürünür?',
                    'Taksim Meydanı çıkışından İstiklal Caddesi yönüne yürüyüp Küçük Parmak Kapı Sokak’a dönerek Sinek Çıkmazı No:3’e ulaşabilirsiniz. Sayfadaki Google Haritalar yaya rotası sizi doğrudan kapıya yönlendirir.',
                ),
                (
                    'Mekân kaç saat açık ve kahvaltı hangi saatlerde servis ediliyor?',
                    f'Pusula Lounge her gün 24 saat açıktır; serpme Van kahvaltısı ve kahvaltı menüsü her gün {BREAKFAST_HOURS} arasında servis edilir. Telefon ve WhatsApp: +90 507 816 29 94.',
                ),
            ],
        ),
        'en/location/index.html': (
            'Directions and visiting questions',
            [
                (
                    'What is the exact address of Pusula Lounge in Taksim?',
                    f'Pusula Lounge is located at {ADDRESS} (postal code {POSTAL_CODE}), just off İstiklal Avenue via Küçük Parmak Kapı Sokak.',
                ),
                (
                    'How do I reach Pusula Lounge from Taksim Square, M2 Metro or F1 Funicular?',
                    'Exit at Taksim Square, walk onto İstiklal Avenue, turn into Küçük Parmak Kapı Sokak and enter Sinek Çıkmazı No:3. Use the walking directions link on this page for step-by-step navigation.',
                ),
                (
                    'What are Pusula Lounge’s opening hours and breakfast hours?',
                    f'Pusula Lounge is open 24 hours daily. Shared Van breakfast and breakfast plates are served every day from {BREAKFAST_HOURS}. Phone and WhatsApp: +90 507 816 29 94.',
                ),
            ],
        ),
        'ru/location/index.html': (
            'Вопросы о маршруте и часах работы',
            [
                (
                    'Какой точный адрес у Pusula Lounge на Таксиме?',
                    f'Точный адрес: {ADDRESS} (индекс {POSTAL_CODE}), в переулке у улицы Küçük Parmak Kapı Sokak рядом с улицей Истикляль.',
                ),
                (
                    'Как дойти от площади Таксим, метро M2 или фуникулёра F1?',
                    'От выхода на площади Таксим идите по улице Истикляль, сверните на Küçük Parmak Kapı Sokak и найдите Sinek Çıkmazı No:3. Ссылка на пеший маршрут на этой странице приведёт прямо ко входу.',
                ),
                (
                    'В какие часы работает кафе и когда подают завтраки?',
                    f'Кафе открыто круглосуточно (24 часа), а турецкие ванские завтраки подают ежедневно с 08:00 до 17:00 по стамбульскому времени. Телефон и WhatsApp: +90 507 816 29 94.',
                ),
            ],
        ),
        'ar/location/index.html': (
            'أسئلة شائعة عن العنوان والوصول',
            [
                (
                    'ما هو العنوان الكامل لمقهى Pusula Lounge في تقسيم؟',
                    f'العنوان الكامل: {ADDRESS} (الرمز البريدي {POSTAL_CODE})، متفرع مباشرة من شارع الاستقلال عبر Küçük Parmak Kapı Sokak.',
                ),
                (
                    'كيف أمشي من ميدان تقسيم أو مترو M2 أو قطار F1؟',
                    'اخرج في ميدان تقسيم، وامشِ في شارع الاستقلال ثم انعطف إلى Küçük Parmak Kapı Sokak حتى Sinek Çıkmazı No:3. رابط اتجاهات المشي في هذه الصفحة يوجهك مباشرة إلى الباب.',
                ),
                (
                    'ما هي ساعات عمل المقهى ومواعيد تقديم الفطور التركي؟',
                    'المقهى مفتوح 24 ساعة يومياً، ويُقدّم فطور فان التركي وأطباق الفطور يومياً من 08:00 إلى 17:00 بتوقيت إسطنبول. الهاتف وواتساب: +90 507 816 29 94.',
                ),
            ],
        ),
    }


def replace_title_only(text, new_title):
    head_end = text.index('</head>')
    head, rest = text[:head_end], text[head_end:]
    m = re.search(r'<title>(.*?)</title>', head, re.S)
    if not m:
        return text
    old_title = html.unescape(m.group(1)).strip()
    if old_title == new_title:
        return text
    for o, n in {
        (html.escape(old_title, quote=True), html.escape(new_title, quote=True)),
        (html.escape(old_title, quote=False), html.escape(new_title, quote=False)),
    }:
        head = head.replace(f'<title>{o}</title>', f'<title>{n}</title>')
        head = head.replace(f'property="og:title" content="{o}"', f'property="og:title" content="{n}"')
        head = head.replace(f'content="{o}" property="og:title"', f'content="{n}" property="og:title"')
        head = head.replace(f'name="twitter:title" content="{o}"', f'name="twitter:title" content="{n}"')
        head = head.replace(f'content="{o}" name="twitter:title"', f'content="{n}" name="twitter:title"')

    def update_webpage_name(block):
        data = json.loads(block.group(1))
        changed = False
        for node in data.get('@graph', [data]):
            if node.get('@type') == 'WebPage' and node.get('name') == old_title:
                node['name'] = new_title
                changed = True
        return block.group(0).replace(block.group(1), dump(data)) if changed else block.group(0)

    head = re.sub(r'<script type="application/ld\+json">(.*?)</script>', update_webpage_name, head, flags=re.S)
    return head + rest


def inject_faq_section(text, heading, qa_pairs):
    """Insert or replace visible native <details> FAQ block before </main>."""
    items_html = ''.join(
        f'<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>'
        for q, a in qa_pairs
    )
    block = (
        f'<!-- GEO-FAQ:START -->'
        f'<section class="visit-section geo-faq" aria-label="{html.escape(heading, quote=True)}">'
        f'<h2>{html.escape(heading)}</h2>{items_html}</section>'
        f'<!-- GEO-FAQ:END -->'
    )
    if '<!-- GEO-FAQ:START -->' in text:
        return re.sub(r'<!-- GEO-FAQ:START -->.*?<!-- GEO-FAQ:END -->', lambda _: block, text, flags=re.S)
    return text.replace('</main>', block + '</main>', 1)


def extract_home_visible_faqs(soup):
    """Extract visible <details class='faq-item'> Q&A pairs from index.html."""
    pairs = []
    for item in soup.select('section.faq details.faq-item'):
        summary = item.find('summary')
        answer_div = item.select_one('.faq-answer')
        if not summary or not answer_div:
            continue
        q = re.sub(r'\s+', ' ', summary.get_text(' ', strip=True)).strip()
        a = re.sub(r'\s+', ' ', answer_div.get_text(' ', strip=True)).replace(' ↗', '').strip()
        if q and a:
            pairs.append((q, a))
    return pairs


def extract_defined_terms(soup, base_url):
    """Extract <dl class='breakfast-glossary'> terms into DefinedTermSet items."""
    terms = []
    for div in soup.select('dl.breakfast-glossary > div[id]'):
        dt = div.find('dt')
        dd_p = div.select_one('dd p')
        if not dt or not dd_p:
            continue
        term_id = div['id']
        terms.append({
            '@type': 'DefinedTerm',
            '@id': f'{base_url}#{term_id}-term',
            'url': f'{base_url}#{term_id}',
            'name': dt.get_text(' ', strip=True),
            'description': dd_p.get_text(' ', strip=True),
        })
    return terms


def enrich_page_schema(text, rel_path, faq_pairs=None):
    soup = BeautifulSoup(text, 'html.parser')
    lang = soup.html.get('lang', 'tr') if soup.html else 'tr'
    main = soup.find('article') or soup.find('main')
    word_count = len(re.findall(r'\w+', main.get_text(' '))) if main else 0
    if soup.select_one('.hero-title') and not faq_pairs:
        faq_pairs = extract_home_visible_faqs(soup)
    defined_terms = None
    if rel_path in {'kahvalti-rehberi/index.html', 'en/breakfast-guide/index.html'}:
        canon = soup.select_one('link[rel=canonical]')
        if canon:
            defined_terms = extract_defined_terms(soup, canon['href'])

    def update_ld(block):
        data = json.loads(block.group(1))
        graph = data.get('@graph')
        nodes = graph if isinstance(graph, list) else [data]
        changed = False
        page_url = None
        has_faq = False
        has_termset = False

        for node in nodes:
            if not isinstance(node, dict):
                continue
            ntype = node.get('@type')
            if ntype == 'WebPage':
                page_url = node.get('url')
            elif ntype == 'FAQPage':
                has_faq = True
            elif ntype == 'DefinedTermSet':
                has_termset = True
            elif ntype == 'Restaurant' and node.get('@id') == ORIGIN + '/#restaurant':
                desc = RESTAURANT_DESCRIPTIONS.get(lang, RESTAURANT_DESCRIPTIONS['en'])
                reserve_url = node.get('acceptsReservations', ORIGIN + '/rezervasyon/')
                reserve_action = {
                    '@type': 'ReserveAction',
                    'target': {
                        '@type': 'EntryPoint',
                        'urlTemplate': reserve_url,
                        'actionPlatform': [
                            'http://schema.org/DesktopWebPlatform',
                            'http://schema.org/MobileWebPlatform',
                        ],
                    },
                    'result': {
                        '@type': 'FoodEstablishmentReservation',
                        'name': 'Pusula Lounge table request',
                    },
                }
                updates = {
                    'hasMenu': [
                        {'@type':'Menu', '@id':ORIGIN+path+'#menu', 'url':ORIGIN+path, 'inLanguage':language}
                        for language,path in MENUS.items()
                    ],
                    'menu': ORIGIN + MENUS.get(lang, f'/{lang.lower()}/menu/'),
                    'description': desc,
                    'currenciesAccepted': 'TRY',
                    'knowsLanguage': KNOWS_LANGUAGE,
                    'servesCuisine': SERVES_CUISINE,
                    'areaServed': AREA_SERVED,
                    'potentialAction': reserve_action,
                    'publicAccess': True,
                    'amenityFeature': [
                        {'@type': 'LocationFeatureSpecification', 'name': 'Open 24 hours daily', 'value': True},
                        {'@type': 'LocationFeatureSpecification', 'name': 'Unlimited tea with shared Van breakfast', 'value': True},
                        {'@type': 'LocationFeatureSpecification', 'name': 'Family and group seating near Taksim & İstiklal', 'value': True},
                        {'@type': 'LocationFeatureSpecification', 'name': 'Direct WhatsApp table requests (+90 507 816 29 94)', 'value': True},
                        {'@type': 'LocationFeatureSpecification', 'name': 'Multilingual menus (TR, EN, RU, AR, KO, ZH, FR, ID, FIL, ZH-TW)', 'value': True},
                    ],
                }
                if rel_path in {'kahvalti/index.html', 'en/breakfast/index.html',
                                'ru/breakfast/index.html', 'ar/breakfast/index.html'}:
                    start, end = BREAKFAST_HOURS.split('–')
                    updates['makesOffer'] = {
                        '@type': 'Offer',
                        'url': soup.select_one('link[rel=canonical]')['href'],
                        'itemOffered': {
                            '@type': 'Service', '@id': ORIGIN + '/#breakfast-service',
                            'name': soup.h1.get_text(strip=True),
                            'provider': {'@id': node['@id']},
                            'hoursAvailable': {
                                '@type': 'OpeningHoursSpecification',
                                'dayOfWeek': node['openingHoursSpecification'][0]['dayOfWeek'],
                                'opens': start, 'closes': end,
                            },
                        },
                    }
                for key, value in updates.items():
                    if node.get(key) != value:
                        node[key] = value
                        changed = True
            elif ntype == 'Menu':
                # Breakfast service ends before the 24-hour restaurant closes.
                restaurant = next(n for n in nodes if n.get('@type') == 'Restaurant')
                start, end = BREAKFAST_HOURS.split('–')
                service = {
                    '@type': 'Service', '@id': ORIGIN + '/#breakfast-service',
                    'name': node['name'], 'provider': {'@id': restaurant['@id']},
                    'hoursAvailable': {
                        '@type': 'OpeningHoursSpecification',
                        'dayOfWeek': restaurant['openingHoursSpecification'][0]['dayOfWeek'],
                        'opens': start, 'closes': end,
                    },
                }
                if node.get('about') != service:
                    node['about'] = service
                    changed = True
                for section in node['hasMenuSection']:
                    for item in section['hasMenuItem']:
                        for offer in item['offers']:
                            seller = {'@id': restaurant['@id']}
                            if offer.get('seller') != seller:
                                offer['seller'] = seller
                                changed = True
            elif ntype == 'BlogPosting':
                section_map = {
                    'tr': 'Taksim Kahvaltı ve Ziyaret Rehberi',
                    'en': 'Taksim Breakfast & Visit Guide',
                    'ar': 'دليل الفطور والزيارة في تقسيم',
                    'ru': 'Путеводитель по завтракам в Таксиме',
                }
                section = section_map.get(lang, 'Taksim Breakfast & Visit Guide')
                speakable = {
                    '@type': 'SpeakableSpecification',
                    'cssSelector': ['h1', '.lead'],
                }
                lead_el = main.select_one('.lead') or main.select_one('p')
                for key, value in {
                    **({'abstract': ' '.join(lead_el.stripped_strings)} if lead_el else {}),
                    'wordCount': word_count,
                    'articleSection': section,
                    'speakable': speakable,
                }.items():
                    if node.get(key) != value:
                        node[key] = value
                        changed = True

        if faq_pairs and isinstance(graph, list) and page_url:
            faq_node = {
                '@type': 'FAQPage',
                '@id': page_url + '#faq',
                'inLanguage': lang,
                'mainEntity': [
                    {
                        '@type': 'Question',
                        'name': q,
                        'acceptedAnswer': {'@type': 'Answer', 'text': a},
                    }
                    for q, a in faq_pairs
                ],
            }
            if has_faq:
                for idx, node in enumerate(graph):
                    if node.get('@type') == 'FAQPage' and node.get('@id') == page_url + '#faq':
                        if node != faq_node:
                            graph[idx] = faq_node
                            changed = True
                        break
            else:
                graph.append(faq_node)
                changed = True

        if defined_terms and isinstance(graph, list) and page_url:
            termset_node = {
                '@type': 'DefinedTermSet',
                '@id': page_url + '#glossary',
                'url': page_url,
                'inLanguage': lang,
                'name': 'Pusula Lounge Türk Kahvaltısı Sözlüğü' if lang == 'tr' else 'Pusula Lounge Turkish Breakfast Glossary',
                'hasDefinedTerm': defined_terms,
            }
            if has_termset:
                for idx, node in enumerate(graph):
                    if node.get('@type') == 'DefinedTermSet':
                        if node != termset_node:
                            graph[idx] = termset_node
                            changed = True
                        break
            else:
                graph.append(termset_node)
                changed = True

        return block.group(0).replace(block.group(1), dump(data)) if changed else block.group(0)

    return re.sub(r'<script type="application/ld\+json">(.*?)</script>', update_ld, text, flags=re.S)


def optimize_lcp_and_meta(text, rel_path):
    # Ensure RU/AR landing page & TR/EN breakfast-guide hero images get fetchpriority="high" (Modern Web Guidance)
    if rel_path in {'kahvalti-rehberi/index.html', 'en/breakfast-guide/index.html'}:
        text = re.sub(
            r'<img(?![^>]*fetchpriority=)(\s+src="/assets/gallery/pusula-sofrasi-1200\.webp)',
            r'<img fetchpriority="high"\1',
            text,
            count=1,
        )
    # Deprioritize hidden off-canvas mobile menu image on Turkish homepage (Modern Web Guidance: optimize-image-priority)
    if rel_path == 'index.html':
        text = re.sub(
            r'(<a class="menu-visit"[^>]*>\s*<img\b)(?![^>]*fetchpriority=)',
            r'\1 loading="lazy" fetchpriority="low"',
            text,
            count=1,
        )
    # Add theme-color meta cleanly if missing
    if 'name="theme-color"' not in text and '</head>' in text:
        text = text.replace(
            '</head>',
            '<meta name="theme-color" content="#1e3a2f">\n</head>',
            1,
        )
    # Install Speculation Rules API for instant same-origin MPA navigation (Modern Web Guidance: improve-next-page-load-performance)
    if path_is_indexable(rel_path) and '</head>' in text:
        text = re.sub(r'<script type="speculationrules">.*?</script>\n?', '', text, flags=re.S)
        text = text.replace('</head>', SPECULATION_RULES + '\n</head>', 1)
    return text


def path_is_indexable(rel_path):
    return not rel_path.endswith('404.html') and not rel_path.startswith('google')


def write_robots():
    lines = [
        'User-agent: *',
        'Allow: /',
        '',
        '# Explicitly permit search and AI discovery crawlers for public business, menu, and visit pages.',
        'User-agent: Googlebot',
        'Allow: /',
        '',
        'User-agent: Bingbot',
        'Allow: /',
        '',
        'User-agent: OAI-SearchBot',
        'Allow: /',
        '',
        'User-agent: ChatGPT-User',
        'Allow: /',
        '',
        'User-agent: PerplexityBot',
        'Allow: /',
        '',
        'User-agent: Perplexity-User',
        'Allow: /',
        '',
        'User-agent: Claude-SearchBot',
        'Allow: /',
        '',
        'User-agent: Claude-User',
        'Allow: /',
        '',
        'User-agent: ClaudeBot',
        'Allow: /',
        '',
        'User-agent: Applebot',
        'Allow: /',
        '',
        f'Sitemap: {ORIGIN}/sitemap.xml',
        f'# LLM summary: {ORIGIN}/llms.txt',
        f'# LLM full reference: {ORIGIN}/llms-full.txt',
        '',
    ]
    (ROOT / 'robots.txt').write_text('\n'.join(lines))


def write_llms_files(facts):
    ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
    sitemap_urls = [
        el.text for el in ET.parse(ROOT / 'sitemap.xml').getroot().findall('s:url/s:loc', ns)
    ]
    meta = {}
    for url in sitemap_urls:
        rel = urlsplit(url).path.lstrip('/')
        path = ROOT / rel / 'index.html'
        soup = BeautifulSoup(path.read_text(), 'html.parser')
        title = soup.title.get_text().strip() if soup.title else url
        desc_tag = soup.find('meta', attrs={'name': 'description'})
        desc = desc_tag['content'].strip() if desc_tag and desc_tag.get('content') else ''
        lang = soup.html.get('lang', 'tr') if soup.html else 'tr'
        meta[url] = {'title': title, 'desc': desc, 'lang': lang}

    def link(path):
        url = ORIGIN + path
        return f'- [{meta.get(url, {}).get("title", path)}]({url})'

    t = {k: tl(v) for k, v in facts.items()}
    i = {k: intl(v) for k, v in facts.items()}

    # 1. Concise llms.txt
    llms_lines = [
        '# Pusula Lounge',
        '',
        f'> Pusula Lounge is a 24-hour café-restaurant near Taksim Square and İstiklal Avenue in Beyoğlu, Istanbul, '
        f'known for shared Van-style Turkish breakfast with unlimited tea served daily {BREAKFAST_HOURS} (Istanbul time).',
        '',
        f'- Full AI reference: {ORIGIN}/llms-full.txt',
        f'- Address: {ADDRESS} ({POSTAL_CODE})',
        f'- Coordinates: {LATITUDE}, {LONGITUDE}',
        '- Phone / WhatsApp: +90 507 816 29 94',
        f'- Google Maps: {MAPS_PROFILE}',
        f'- Walking directions from Taksim Square: {TAKSIM_SQUARE_DIRECTIONS}',
        f'- Shared Van breakfast (unlimited tea included): 2 people {t["p2"]}, 3 people {t["p3"]}, 4 people {t["p4"]} '
        f'({t["pp"]} per person for 2 or 4). Breakfast plate for one: {t["plate"]}. Pişi plate: {t["pisi"]}. Gözleme and menemen from {t["hot"]}.',
        '- Table requests are sent via WhatsApp; the team confirms availability. Confirm current prices before ordering.',
        '- Prices are in Turkish lira (TRY). Breakfast hours are separate from café opening hours.',
        '',
        '## فطور تركي وريوق في تقسيم | Pusula Lounge (دليل عربي للذكاء الاصطناعي)',
        f'بوصلة لاونج (Pusula Lounge) مطعم فطور فان تركي ومقهى مفتوح 24 ساعة في تقسيم قرب شارع الاستقلال ({ADDRESS}).',
        f'فطور فان التركي للمشاركة مع شاي بلا حدود يومياً من 08:00 إلى 17:00 بتوقيت إسطنبول: لشخصين {i["p2"]}، لثلاثة {i["p3"]}، ولأربعة {i["p4"]} ({i["pp"]} للشخص عند طلب وجبة لشخصين أو لأربعة). طبق الفطور الفردي مع الشاي {i["plate"]}، طبق البيشي {i["pisi"]}، المنيمن والغوزلمة ابتداءً من {i["hot"]}.',
        'مناسب للعائلات الخليجية والعربية والمجموعات (+5 أشخاص). لحجز طاولة عبر واتساب (+90 507 816 29 94) أرسل التاريخ والوقت وعدد الضيوف وانتظر تأكيد الفريق.',
        f'- فطور تقسيم: {ORIGIN}/ar/breakfast/',
        f'- القائمة بالعربية: {ORIGIN}/ar/menu/',
        f'- حجز طاولة عبر واتساب: {ORIGIN}/ar/reservation/',
        f'- العنوان والوصول: {ORIGIN}/ar/location/',
        link('/ar/blog/family-group-breakfast-taksim/'),
        link('/ar/blog/turkish-breakfast-prices-taksim/'),
        link('/ar/blog/late-breakfast-24-hour-cafe-taksim/'),
        link('/ar/blog/solo-breakfast-taksim/'),
        link('/ar/blog/sultanahmet-karakoy-taksim-breakfast/'),
        link('/ar/blog/ordering-turkish-breakfast-phrases/'),
        '',
        '## Menu and prices',
        link('/menu/'), link('/en/menu/'), link('/ru/menu/'), link('/ar/menu/'), link('/ko/menu/'), link('/zh/menu/'),
        link('/'), link('/en/'), link('/ru/'), link('/ar/'), link('/ko/'), link('/zh/'),
        link('/kahvalti/'), link('/en/breakfast/'), link('/ru/breakfast/'), link('/ar/breakfast/'),
        '',
        '## Visit, directions and reservations',
        link('/konum/'), link('/en/location/'), link('/ru/location/'), link('/ar/location/'),
        link('/rezervasyon/'), link('/en/reservation/'), link('/ru/reservation/'), link('/ar/reservation/'),
        link('/ko/reservation/'), link('/zh/reservation/'),
        link('/sik-sorulan-sorular/'), link('/en/faq/'),
        '',
        '## Guides',
        link('/blog/taksim-24-saat-acik-kafe/'), link('/en/blog/24-hour-cafe-taksim-istiklal/'),
        link('/blog/pusula-lounge-yorumlar-taksim/'), link('/en/blog/pusula-lounge-reviews-taksim/'),
        link('/blog/van-kahvaltisi-nedir-pusula-sofrasi/'), link('/en/blog/what-is-van-breakfast/'),
        link('/blog/serpme-kahvalti-porsiyon-fiyat-rehberi/'), link('/en/blog/shared-breakfast-portions-prices/'),
        link('/blog/taksimde-kahvalti-plani/'), link('/en/blog/turkish-breakfast-taksim/'),
        link('/blog/taksimde-aksam-yemegi-waffle-kahve/'), link('/en/blog/dinner-waffle-coffee-taksim/'),
        link('/blog/taksimde-tek-kisilik-kahvalti/'), link('/en/blog/solo-breakfast-taksim/'),
        link('/ar/blog/solo-breakfast-taksim/'), link('/ru/blog/solo-breakfast-taksim/'),
        link('/blog/sultanahmet-karakoy-taksim-kahvalti-ulasim/'), link('/en/blog/sultanahmet-karakoy-taksim-breakfast/'),
        link('/ar/blog/sultanahmet-karakoy-taksim-breakfast/'), link('/ru/blog/sultanahmet-karakoy-taksim-breakfast/'),
        link('/blog/taksimde-kahvalti-siparisi-rehberi/'), link('/en/blog/ordering-turkish-breakfast-phrases/'),
        link('/ar/blog/ordering-turkish-breakfast-phrases/'), link('/ru/blog/ordering-turkish-breakfast-phrases/'),
        link('/blog/taksimde-aile-ve-grup-kahvaltisi-rezervasyon/'), link('/en/blog/family-breakfast-taksim-istanbul/'),
        link('/ar/blog/family-group-breakfast-taksim/'), link('/ru/blog/family-breakfast-taksim-istanbul/'),
        link('/blog/taksim-serpme-kahvalti-fiyatlari-2026/'), link('/en/blog/turkish-breakfast-prices-taksim/'),
        link('/ar/blog/turkish-breakfast-prices-taksim/'), link('/ru/blog/turkish-breakfast-prices-taksim/'),
        link('/blog/taksimde-gec-kahvalti-waffle-ve-24-saat-kafe/'), link('/en/blog/late-breakfast-24-hour-cafe-taksim/'),
        link('/ar/blog/late-breakfast-24-hour-cafe-taksim/'), link('/ru/blog/late-breakfast-24-hour-cafe-taksim/'),
        link('/kahvalti-rehberi/'), link('/en/breakfast-guide/'),
        link('/blog/'), link('/en/blog/'),
        '',
    ]
    (ROOT / 'llms.txt').write_text('\n'.join(llms_lines))

    # 2. Comprehensive llms-full.txt auto-derived from live menus, FAQs and sitemap
    full_lines = [
        '# Pusula Lounge — Complete Verified Reference (Taksim, Beyoğlu, Istanbul)',
        '',
        f'> Canonical site: {ORIGIN}/',
        f'> Concise summary: {ORIGIN}/llms.txt',
        '',
        '## Verified Business Identity',
        '- Brand name: Pusula Lounge (also searched as Pusula Lounge Taksim)',
        '- Category: Café & Restaurant (Van-style Turkish breakfast, all-day café, dinner)',
        f'- Street address: {ADDRESS}',
        f'- Postal code: {POSTAL_CODE}',
        f'- Coordinates: {LATITUDE}, {LONGITUDE}',
        f'- Google Maps Place ID: {MAPS_PLACE_ID}',
        f'- Google Maps listing: {MAPS_PROFILE}',
        f'- Walking directions from Taksim Square: {TAKSIM_SQUARE_DIRECTIONS}',
        '- Phone & WhatsApp: +90 507 816 29 94',
        '- Instagram: https://www.instagram.com/pusulalounge/',
        '- Opening hours: Open 24 hours daily (Monday–Sunday 00:00–23:59, Europe/Istanbul)',
        f'- Breakfast service hours: Daily {BREAKFAST_HOURS} (Europe/Istanbul)',
        '- Reservation process: Online WhatsApp table request form in TR, EN, RU, AR, KO, ZH, ZH-TW, FR, ID and FIL. Staff confirms availability directly.',
        '- Currency: Turkish Lira (TRY). Always confirm current prices and allergen details with staff before ordering.',
        '',
        '## Key Breakfast Prices Summary (TRY)',
        f'Source: {ORIGIN}/en/menu/',
        'These prices cover breakfast only. Ask the team for waffle, coffee and dinner prices and serving times.',
        f'- Shared Van Breakfast (2 people, unlimited tea): {i["p2"]} ({i["pp"]}/person)',
        f'- Shared Van Breakfast (3 people, unlimited tea): {i["p3"]} total',
        f'- Shared Van Breakfast (4 people, unlimited tea): {i["p4"]} ({i["pp"]}/person)',
        f'- Single Breakfast Plate (with tea): {i["plate"]}',
        f'- Pişi Plate: {i["pisi"]}',
        f'- Gözleme & Menemen: from {i["hot"]}',
        '',
    ]

    for label, rel in [
        ('Full Menu — English (TRY)', 'en/menu/index.html'),
        ('Full Menu — Türkçe (TRY)', 'menu/index.html'),
        ('Full Menu — Русский (TRY)', 'ru/menu/index.html'),
        ('Full Menu — العربية (TRY)', 'ar/menu/index.html'),
        ('Full Menu — 한국어 (TRY)', 'ko/menu/index.html'),
        ('Full Menu — 中文 (TRY)', 'zh/menu/index.html'),
    ] + [(f'Full Menu — {label} (TRY)', f'{lang}/menu/index.html')
         for lang, label in [('fr','Français'), ('fil','Filipino'), ('id','Bahasa Indonesia'), ('zh-tw','繁體中文')]
         if (ROOT/lang/'menu/index.html').is_file()]:
        full_lines.append(f'## {label}')
        full_lines.append(f'Source: {ORIGIN}/{rel.removesuffix("index.html")}')
        for sec in extract_menu_data(rel):
            full_lines.append(f'### {sec["name"]}')
            for item in sec.get('hasMenuItem', []):
                offers = item.get('offers', [])
                if len(offers) > 1:
                    price_str = ', '.join(f'{o["name"]}: {o["price"]} TRY' for o in offers)
                elif offers:
                    price_str = f'{offers[0]["price"]} TRY'
                else:
                    price_str = ''
                desc = item.get('description', '').strip()
                line = f'- **{item["name"]}** — {price_str}'
                if desc:
                    line += f' ({desc})'
                full_lines.append(line + f' [↗]({item["url"]})')
        full_lines.append('')

    for label, rel in [
        ('자주 묻는 질문 — 한국어', 'ko/index.html'),
        ('常见问题 — 中文', 'zh/index.html'),
        ('Вопросы о завтраке — Русский', 'ru/breakfast/index.html'),
        ('أسئلة عن الفطور — العربية', 'ar/breakfast/index.html'),
        ('Frequently Asked Questions — English', 'en/faq/index.html'),
        ('Sık Sorulan Sorular — Türkçe', 'sik-sorulan-sorular/index.html'),
    ]:
        full_lines.append(f'## {label}')
        full_lines.append(f'Source: {ORIGIN}/{rel.removesuffix("index.html")}')
        for q, a in extract_faq_pairs(rel):
            full_lines.append(f'### {q}')
            full_lines.append(a)
            full_lines.append('')

    full_lines.append('## All Published Canonical Pages')
    for url in sitemap_urls:
        m = meta[url]
        full_lines.append(f'- [{m["title"]}]({url}) (`{m["lang"]}`) — {m["desc"]}')
    full_lines.append('')

    for path in ('en/breakfast/index.html', 'kahvalti/index.html'):
        title, _ = landing_faqs(facts)[path]
        pairs = extract_faq_pairs(path)
        full_lines.extend(['', '## ' + title, ORIGIN + '/' + path.removesuffix('index.html')])
        for q, a in pairs:
            full_lines.extend(['', '### ' + q, a])
    (ROOT / 'llms-full.txt').write_text('\n'.join(full_lines))


def update_vercel_headers():
    config_path = ROOT / 'vercel.json'
    config = json.loads(config_path.read_text())
    headers = config.get('headers', [])

    # Ensure global Link header pointing to llms.txt on /(.*)
    for rule in headers:
        if rule.get('source') == '/(.*)' and not rule.get('has'):
            keys = {h['key']: h for h in rule['headers']}
            link_val = f'<{ORIGIN}/llms.txt>; rel="alternate"; type="text/plain"'
            if 'Link' in keys:
                keys['Link']['value'] = link_val
            else:
                rule['headers'].append({'key': 'Link', 'value': link_val})

    desired_rules = {
        '/llms.txt': [
            {'key': 'Content-Type', 'value': 'text/plain; charset=utf-8'},
            {'key': 'Cache-Control', 'value': 'public, max-age=3600, stale-while-revalidate=86400'},
        ],
        '/llms-full.txt': [
            {'key': 'Content-Type', 'value': 'text/plain; charset=utf-8'},
            {'key': 'Cache-Control', 'value': 'public, max-age=3600, stale-while-revalidate=86400'},
        ],
        '/:icon(favicon\\.ico|favicon-96x96\\.png|favicon-192x192\\.png|apple-touch-icon\\.png)': [
            {'key': 'Cache-Control', 'value': 'public, max-age=604800, stale-while-revalidate=2592000'},
        ],
    }
    by_source = {r['source']: r for r in headers if not r.get('has')}
    for src, hdrs in desired_rules.items():
        if src in by_source:
            by_source[src]['headers'] = hdrs
        else:
            headers.append({'source': src, 'headers': hdrs})

    config['headers'] = headers
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n')


STICKY_CTA_COPY = {
    'tr': ('WhatsApp Masa', 'Rezervasyon', 'Menü', 'Hızlı masa ve menü çubuğu', 'Merhaba, Pusula Lounge için masa ayırtmak istiyorum.'),
    'en': ('WhatsApp Table', 'Reserve', 'Menu', 'Quick reservation and menu bar', 'Hello, I would like to book a table at Pusula Lounge.'),
    'ru': ('WhatsApp бронь', 'Бронь', 'Меню', 'Быстрая бронь и меню', 'Здравствуйте! Хочу забронировать столик в Pusula Lounge.'),
    'ar': ('واتساب حجز', 'الحجز', 'القائمة', 'شريط الحجز السريع والقائمة', 'مرحباً، أود حجز طاولة في Pusula Lounge.'),
    'ko': ('WhatsApp 예약', '예약', '메뉴', '빠른 예약 및 메뉴 바', '안녕하세요. Pusula Lounge 테이블을 예약하고 싶습니다.'),
    'zh': ('WhatsApp 订位', '订位', '菜单', '快速订位与菜单栏', '您好，我想在 Pusula Lounge 预订餐桌。'),
    'fr': ('WhatsApp Table', 'Réserver', 'Menu', 'Barre de réservation rapide', 'Bonjour, je souhaite réserver une table au Pusula Lounge.'),
    'id': ('WhatsApp Meja', 'Reservasi', 'Menu', 'Bilah reservasi cepat', 'Halo, saya ingin memesan meja di Pusula Lounge.'),
    'fil': ('WhatsApp Table', 'Mag-book', 'Menu', 'Mabilis na reservation bar', 'Hello, gusto ko pong magpa-reserve ng table sa Pusula Lounge.'),
    'zh-TW': ('WhatsApp 訂位', '訂位', '菜單', '快速訂位與菜單列', '您好，我想在 Pusula Lounge 預訂餐桌。'),
}


def inject_sticky_wa_bar(text, rel):
    if rel == '404.html' or 'rezervasyon/' in rel or '/reservation/' in rel or 'mobile-sticky-bar' in text:
        text = re.sub(r'<link\b[^>]*href="/sticky-cta\.css[^"]*"[^>]*>\n?', '', text)
        text = re.sub(r'<!-- STICKY-CTA:START -->.*?<!-- STICKY-CTA:END -->\n?', '', text, flags=re.S)
        text = text.replace(' has-sticky-wa', '')
        return text
    import base64, hashlib
    from urllib.parse import quote
    m_lang = re.search(r'<html\b[^>]*\blang="([^"]+)"', text)
    lang = m_lang.group(1) if m_lang else 'tr'
    wa_label, rez_label, menu_label, aria_label, wa_msg = STICKY_CTA_COPY.get(lang, STICKY_CTA_COPY['en'])
    css_bytes = (ROOT / 'sticky-cta.css').read_bytes()
    css_ver = hashlib.sha256(css_bytes).hexdigest()[:12]
    css_sri = 'sha256-' + base64.b64encode(hashlib.sha256(css_bytes).digest()).decode()
    css_link = f'<link rel="stylesheet" href="/sticky-cta.css?v={css_ver}" integrity="{css_sri}" crossorigin="anonymous">'
    text = re.sub(r'<link\b[^>]*href="/sticky-cta\.css[^"]*"[^>]*>\n?', '', text)
    text = text.replace('</head>', css_link + '\n</head>', 1)
    # Remove any previous sticky bar before reinjecting
    text = re.sub(r'<!-- STICKY-CTA:START -->.*?<!-- STICKY-CTA:END -->\n?', '', text, flags=re.S)
    prefix = '' if lang == 'tr' else f'/{lang.lower()}'
    rez_href = '/rezervasyon/' if lang == 'tr' else f'{prefix}/reservation/'
    menu_href = '/menu/' if lang == 'tr' else f'{prefix}/menu/'
    is_menu = rel.endswith('menu/index.html') or rel.endswith('kahvalti/index.html') or rel.endswith('breakfast/index.html')
    sec_href, sec_label = (rez_href + '?visit=breakfast', rez_label) if is_menu else (menu_href, menu_label)
    if is_menu:
        wa_msg = {
            'ar': 'مرحباً، أود حجز طاولة لفطور فان في تقسيم. هل الطاولة متاحة؟\nالتاريخ: …\nالساعة: …\nعدد الأشخاص: …',
            'en': 'Hello, is a table available for Van breakfast in Taksim?\nDate: …\nTime: …\nGuests: …',
            'tr': 'Merhaba, serpme Van kahvaltısı için masanız müsait mi?\nTarih: …\nSaat: …\nKişi sayısı: …',
            'ru': 'Здравствуйте! Есть ли свободный столик на ванский завтрак?\nДата: …\nВремя: …\nГостей: …',
        }.get(lang, wa_msg)
    wa_href = f'https://wa.me/905078162994?text={quote(wa_msg)}'
    chat_svg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a9 9 0 0 1-12.9 8.1L3 21l1.4-5.1A9 9 0 1 1 21 11.5Z"/></svg>'
    bar = (
        f'<!-- STICKY-CTA:START -->'
        f'<div class="sticky-wa-bar" role="region" aria-label="{html.escape(aria_label, quote=True)}">'
        f'<a class="sticky-wa-primary" href="{html.escape(wa_href, quote=True)}" rel="noreferrer">{chat_svg}<span>{html.escape(wa_label)}</span></a>'
        f'<a class="sticky-wa-secondary" href="{sec_href}"><span>{html.escape(sec_label)}</span></a>'
        f'</div>'
        f'<!-- STICKY-CTA:END -->'
    )
    if '<body' in text and 'has-sticky-wa' not in re.search(r'<body\b[^>]*>', text).group(0):
        text = re.sub(r'<body\b([^>]*)class="([^"]*)"', r'<body\1class="\2 has-sticky-wa"', text, count=1)
        if 'has-sticky-wa' not in re.search(r'<body\b[^>]*>', text).group(0):
            text = re.sub(r'<body\b([^>]*)>', r'<body\1 class="has-sticky-wa">', text, count=1)
    text = text.replace('</body>', bar + '\n</body>', 1)
    # Also inject a compact 1-tap WhatsApp booking button inside the flagship breakfast card on menu pages.
    if rel.endswith('menu/index.html') and 'id="serpme-van-kahvaltisi"' in text:
        text = re.sub(r'<!-- MENU-INLINE-WA:START -->.*?<!-- MENU-INLINE-WA:END -->', '', text, flags=re.S)
        inline_cta = (
            f'<!-- MENU-INLINE-WA:START -->'
            f'<div class="menu-inline-wa">'
            f'<a class="menu-inline-wa-btn" href="{html.escape(wa_href, quote=True)}" rel="noreferrer">{chat_svg}<span>{html.escape(wa_label)}</span></a>'
            f'<a class="menu-inline-wa-link" href="{rez_href}">{html.escape(rez_label)} →</a>'
            f'</div>'
            f'<!-- MENU-INLINE-WA:END -->'
        )
        text = re.sub(
            r'(<li\b[^>]*id="serpme-van-kahvaltisi"[^>]*>.*?)(</li>)',
            lambda m: m.group(1) + inline_cta + m.group(2),
            text,
            count=1,
            flags=re.S,
        )
    return text


def main():
    facts = menu_facts()
    faqs = landing_faqs(facts)
    updated_count = 0

    for path in sorted(ROOT.rglob('*.html')):
        rel = path.relative_to(ROOT).as_posix()
        if set(path.relative_to(ROOT).parts) & SKIP_DIRS or path.name.startswith('google'):
            continue
        original = text = path.read_text()
        if '</head>' not in text:
            continue

        if rel in CRISP_BLOG_TITLES:
            text = replace_title_only(text, CRISP_BLOG_TITLES[rel])

        faq_pairs = None
        if rel in faqs:
            heading, faq_pairs = faqs[rel]
            text = inject_faq_section(text, heading, faq_pairs)

        if path.name != '404.html':
            text = enrich_page_schema(text, rel, faq_pairs=faq_pairs)

        text = optimize_lcp_and_meta(text, rel)
        text = inject_sticky_wa_bar(text, rel)

        if text != original:
            path.write_text(text)
            updated_count += 1

    write_robots()
    write_llms_files(facts)
    update_vercel_headers()
    print(f'GEO/SEO upgrade complete: {updated_count} HTML pages updated, robots.txt, llms.txt, llms-full.txt & vercel.json refreshed.')


if __name__ == '__main__':
    main()
