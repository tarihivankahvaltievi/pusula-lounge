"""Turkish breakfast, journal and visit pages. Run before the release's CSP seal."""
import base64
import hashlib
import json
import sys
from html import escape
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from PIL import Image

from build_geo_seo_upgrade import ORIGIN, menu_facts, tl
from business_entity import WALKING_DIRECTIONS

ROOT = Path(sys.argv[1]).resolve()
STORY = '/blog/van-kahvaltisi-nedir-pusula-sofrasi/'
BOOK = '/rezervasyon/?visit=breakfast'
FACTS = menu_facts()
PRICES = {k: tl(v) for k, v in FACTS.items()}
PHOTOS = {
    'van-sofrasi': ([600, 960, 1600], 'Kareli örtüde çay, peynir, domates ve kahvaltı tabakları'),
    'sofra-penceresi': ([480, 900], 'Pusula’nın çiçekli masasında çay, domates ve kahvaltılıklar'),
    'cay-saatinde': ([600, 960, 1440], 'Menemen ve peynir tabaklarının üzerinde çay bardakları'),
    'cicekli-sokak': ([600, 1200], 'Sinek Çıkmazı’nda çiçeklerle çevrili sarı sandalyeli Pusula masaları'),
    'sahanda': ([600, 1200], 'Bakır sahanlarda menemen ve yumurta, ortada peynir tabağı'),
    'kahvalti-detay': (['screen-400', 'screen-600', 1200], 'Kırmızı kareli örtüde Pusula’nın peynir tabağı'),
}


def photo(key, sizes, hero=False):
    widths, alt = PHOTOS[key]
    prefix = '/assets/gallery/' + key + '-'
    src = prefix + str(widths[-1]) + '.webp'
    with Image.open(ROOT/src[1:]) as im:
        w, h = im.size
    candidates = ', '.join(f'{prefix}{n}.webp {str(n).split("-")[-1]}w' for n in widths)
    hint = 'fetchpriority="high"' if hero else 'loading="lazy"'
    return (f'<img src="{src}" srcset="{candidates}" sizes="{sizes}" alt="{alt}" '
            f'width="{w}" height="{h}" {hint} decoding="async">')


def asset(name):
    digest = hashlib.sha256((ROOT/name).read_bytes()).digest()
    attrs = f'integrity="sha256-{base64.b64encode(digest).decode()}" crossorigin="anonymous"'
    path = f'/{name}?v={digest.hex()[:12]}'
    if name.endswith('.css'):
        return f'<link rel="stylesheet" href="{path}" {attrs}>'
    return f'<script defer src="{path}" {attrs}></script>'


def header(route, en):
    links = [('/', 'Ana sayfa'), ('/kahvalti/', 'Kahvaltı'), ('/menu/', 'Menü'),
             ('/konum/', 'Konum'), ('/blog/', 'Günlük'), ('/sik-sorulan-sorular/', 'Sorular')]
    items = ''
    for url, label in links:
        mark = ' aria-current="page"' if route == url else ''
        items += f'<a href="{url}"{mark}>{label}</a>'
    items += f'<a href="{en}" hreflang="en" lang="en">English</a>'
    return f'''<header class="mast">
    <a class="brand" href="/"><img src="/assets/pusula-lounges-logo-screen-180.webp" width="60" height="60" alt="">Pusula Lounge</a>
    <nav aria-label="Ana menü">{items}</nav>
    <a class="book" href="{BOOK if route != '/sik-sorulan-sorular/' else '/rezervasyon/'}">Rezervasyon</a>
    <details class="drawer"><summary aria-label="Site menüsü"><span></span></summary>
    <nav aria-label="Mobil menü">{items}</nav></details></header>'''


def breakfast(s):
    picker = s.select_one('.portion-picker')
    options = ''.join(f'<li><a href="{escape(a["href"])}"><strong>{a.span.text}</strong>'
                      f'<bdi>{a.bdi.text}</bdi></a></li>' for a in picker.select(':scope > div > a'))
    table = s.select_one('.breakfast-options')
    table.caption.string = 'Tek kişilik tabaklar ve sıcaklar'
    table.select('thead th')[2].string = 'Çay'
    for row in table.select('tbody tr'):
        cell = row.select('td')[1]
        cell.string = 'Dahil' if cell.text == 'Çay listeleniyor' else 'Belirtilmemiş'
    party = picker.select_one('.party-question')
    party.string = '5 kişi ve üzeri için WhatsApp’tan sorun ↗'
    wa = escape(s.select_one('.mobile-sticky-bar .sticky-wa')['href'])
    return f'''<div class="visit-intro">
    {photo('van-sofrasi','100vw',True)}
    <div class="hero-copy"><p class="eyebrow">İstiklal Caddesi yakınında</p>
    <h1>Taksim’de serpme Van kahvaltısı</h1>
    <p>Her gün 08:00–17:00 · Sınırsız çay dahil</p>
    <div class="actions"><a class="button" href="{BOOK}">Masa isteyin →</a>
    <a href="/menu/#kahvalti">Kahvaltı menüsü</a></div></div>
    <p class="lead">İki kişilik sofra {PRICES["p2"]} · Tek kişilik tabak {PRICES["plate"]}</p></div>
    <!-- SEARCH-DECISION:START --><section class="visit-section portions" id="choose-table">
    <h2 id="breakfast-prices">Kaç kişisiniz?</h2>
    <p>Geliş saatinizi seçmek için kişi sayısına dokunun.</p>
    <div><ul>{options}</ul></div>
    <p class="small">Fiyatlar porsiyon toplamıdır. İki kişilik serpmede kişi başı {PRICES["pp"]}. Servis 08:00–17:00.</p>
    <nav class="group-links" aria-label="Masa talepleri">{party}<a href="{BOOK}">Farklı bir masa talebi →</a></nav>
    </section><!-- SEARCH-DECISION:END -->
    <section class="visit-spread">
    <figure>{photo('sofra-penceresi','(max-width: 740px) 100vw, 440px')}</figure>
    <div><h2>Sofrada neler var?</h2>
    <p>Otlu Van peyniri, beyaz peynir, örgü peyniri, köy peyniri ve taze kaşarın yanına zeytin salatası, siyah ve yeşil zeytin, domates ve salatalık geliyor.</p>
    <p>Menemen ve sahanda yumurta sofranın sıcakları. Tatlı bir lokma için bal, kaymak, tahin pekmez ve reçel var.</p>
    <a data-menu-choice href="/menu/#serpme-van-kahvaltisi">Menüde inceleyin →</a>
    <a href="{STORY}">Van kahvaltısının hikâyesi →</a></div></section>
    <!-- VISIT-ANSWERS:START --><section class="visit-section solo">
    <h2 id="late-breakfast">Tek kişilik kahvaltı</h2>
    <p>Her gün 08:00–17:00 arasında tek tabak kahvaltı ya da sıcak bir yemek seçebilirsiniz. İçindekileri görmek için ürün adına dokunun.</p>
    {table}<p class="small">Fiyatları ve ürünlerin bulunup bulunmadığını sipariş öncesi teyit edin. Alerjiniz varsa hazırlama koşullarını ekibimize sorun.</p>
    <h3>İki tabak mı, bir serpme mi?</h3>
    <p>İki kahvaltı tabağı toplam {tl(2 * FACTS["plate"])}. Her tabakta haşlanmış yumurta ve çay var. İki kişilik serpme {PRICES["p2"]}. Bu sofraya menemen, sahanda yumurta ve sınırsız çay dahil.</p>
    <a href="/blog/taksimde-kahvalti-plani/">Taksim’de kahvaltı mekânı seçimi →</a>
    <a href="/menu/">Tüm menü →</a></section><!-- VISIT-ANSWERS:END -->
    <!-- GEO-FAQ:START -->{s.select_one('.geo-faq')}<!-- GEO-FAQ:END -->
    <section class="visit-section arrival"><h2>Taksim Meydanı’ndan sofraya</h2>
    <p>M2 metrosu veya F1 fünikülerinden Taksim’de inin. Meydandan İstiklal Caddesi’ne girip Küçük Parmak Kapı Sokak’a dönün. Sinek Çıkmazı’nda 3 numaradaki sarı sandalyeleri arayın.</p>
    <p><a href="/konum/">Ayrıntılı ulaşım rehberi</a> · <a href="https://www.google.com/search?hl=tr-TR&amp;q=Pusula+Lounge+Yorumlar">Google’da misafir yorumları ↗</a></p>
    <p>Rezervasyonunuz ekibimizin WhatsApp onayıyla kesinleşir.</p>
    <div class="actions"><a class="button" href="{wa}">WhatsApp’tan yazın ↗</a>
    <a href="{escape(WALKING_DIRECTIONS)}">Yol tarifi alın ↗</a></div></section>
    <details id="traveller-guides" class="guides"><summary>Kahvaltı rehberleri</summary>
    {s.select_one('#traveller-guides ul')}<a href="/kahvalti-rehberi/">Kahvaltı rehberi</a></details>'''


def faq(s, graph):
    # Stable question fragments are used by old links and browser history.
    groups = [
        ('ziyaret', 'Saatler ve konum', ['hours','location']),
        ('sofra', 'Kahvaltı ve fiyatlar', ['prices','portions','contents','tea','individual','dietary']),
        ('masa', 'Rezervasyon', ['reservation','contact'])]
    answers = {
        'hours': 'Kahvaltı her gün 08:00–17:00 arasında. Kafe 24 saat açık. Özel günlerde servis saatlerini telefonla teyit edebilirsiniz.',
        'location': 'İstanbul Beyoğlu’nda, İstiklal Caddesi yakınındayız. Adresimiz Katip Mustafa Çelebi Mahallesi, Küçük Parmak Kapı Sokak, Sinek Çıkmazı No:3.',
        'prices': f'Serpme Van kahvaltısı iki kişi için {PRICES["p2"]}, üç kişi için {PRICES["p3"]}, dört kişi için {PRICES["p4"]}. Bunlar masanın toplam fiyatları. Güncel fiyatları <a href="/menu/#kahvalti">menüden</a> kontrol edebilirsiniz.',
        'portions': 'Serpme kahvaltıyı iki, üç veya dört kişilik hazırlıyoruz. Daha kalabalık bir grup için kişi sayısını ekibimizle paylaşın.',
        'individual': f'Çay dahil kahvaltı tabağı {PRICES["plate"]}, pişi tabağı {PRICES["pisi"]}. Menemen, gözleme ve omlet de tek başına sipariş edilebilir.',
        'tea': 'Serpme kahvaltıya sınırsız çay dahil. Kahvaltı tabağında da çay var. Pişi tabağının içeriğinde çay belirtilmiyor.',
        'reservation': '<a href="/rezervasyon/">Form</a> tarih, saat ve kişi sayısıyla bir WhatsApp mesajı hazırlar. Mesajı gönderin. Ekibimiz müsaitliği onayladığında rezervasyonunuz kesinleşir.',
    }
    more = {'hours':('/kahvalti/','Kahvaltıyı inceleyin'), 'location':(WALKING_DIRECTIONS,'Yürüyüş rotası'),
            'individual':('/kahvalti/#late-breakfast','Tek kişilik seçenekler'), 'contents':(STORY,'Van kahvaltısı nedir?'),
            'portions':('/kahvalti/#breakfast-prices','Porsiyon seçin'), 'dietary':('tel:+905078162994','Ekibi arayın')}
    schema = next(n for n in graph if n['@type']=='FAQPage')
    schema['mainEntity'] = []
    out = f'''<div class="faq-cover">{photo('cicekli-sokak','(max-width: 800px) 100vw, 45vw',True)}
    <div><h1>Sık sorulan sorular</h1><p>Pusula Lounge · Taksim</p></div></div>
    <div class="answers"><div class="lookup" hidden><label for="query">Sorularda ara</label>
    <input type="search" id="query" placeholder="Saat, fiyat, çay…" autocomplete="off">
    <p role="status"></p></div>'''
    for code, label, ids in groups:
        out += f'<section id="{code}"><h2>{label}</h2>'
        for key in ids:
            source = s.find(id=key)
            q = source.select_one('h2,summary').get_text(strip=True)
            a = answers.get(key, source.p.decode_contents())
            if key=='prices':
                q = 'Serpme Van kahvaltısı ne kadar?'
            extra = f'<a href="{escape(more[key][0])}">{more[key][1]} →</a>' if key in more else ''
            opened = ' open' if key=='hours' else ''
            out += f'<details id="{key}"{opened}><summary>{q}</summary><p>{a}</p>{extra}</details>'
            answer = BeautifulSoup(a,'html.parser').get_text()
            schema['mainEntity'].append({'@type':'Question','name':q,'url':schema['url']+'#'+key,
                                         'acceptedAnswer':{'@type':'Answer','text':answer}})
        out += '</section>'
    return out + '''<div class="help"><h2>Bir sorunuz daha mı var?</h2>
    <a href="tel:+905078162994">0507 816 29 94</a> · <a href="https://wa.me/905078162994">WhatsApp’tan yazın ↗</a></div></div>'''


def article(s, graph):
    post = next(n for n in graph if n['@type']=='BlogPosting')
    post['dateModified'] = '2026-12-30'
    post['citation'] = [urljoin(ORIGIN,a['href']) for a in s.select('.sources li a')]
    post['wordCount'] = len(' '.join(n.get_text(' ',strip=True) for n in s.select('article .lead, .article-body section[id] p')).split())
    s.select_one('.article-meta').decompose()
    s.select_one('meta[property="article:modified_time"]')['content'] = post['dateModified']
    s.select_one('.article-heading .article-actions').decompose()
    s.select_one('.article-heading').append(BeautifulSoup(
        '<p class="byline">Pusula Lounge · <time datetime="2026-10-28">28 Ekim 2026</time><br>'
        'Güncelleme <time datetime="2026-12-30">30 Aralık 2026</time></p>', 'html.parser'))
    s.select_one('.article-cover').replace_with(BeautifulSoup(
        '<figure class="story-photo">'+photo('cay-saatinde','(max-width: 740px) 100vw, 58vw',True)+'</figure>','html.parser'))
    for i,key in [(2,'kahvalti-detay'), (4,'sahanda')]:
        s.find(id='section-'+str(i)).h2.insert_after(BeautifulSoup(
            '<figure>'+photo(key,'(max-width: 740px) 95vw, 680px')+'</figure>', 'html.parser'))
    s.select_one('.sidebar-visit').clear()
    s.select_one('.sidebar-visit').append(BeautifulSoup(
        '<a href="/kahvalti/#breakfast-prices">Porsiyonlar ve fiyatlar →</a>', 'html.parser'))
    s.select_one('#section-5').append(BeautifulSoup(
        '<a href="/kahvalti/#breakfast-prices">Porsiyonları karşılaştırın →</a>', 'html.parser'))
    s.select_one('.journal-booking .visit-button').string = 'WhatsApp’tan masa isteyin ↗'
    return str(s.article) + str(s.select_one('.journal-related'))


for route, kind in [('/kahvalti/', 'breakfast'), (STORY,'story'), ('/sik-sorulan-sorular/', 'faq')]:
    file = ROOT/route.strip('/')/'index.html'
    s = BeautifulSoup(file.read_text(),'html.parser')
    script = s.select_one('script[type="application/ld+json"]')
    data = json.loads(script.string)
    graph = data['@graph']
    en = s.select_one('link[hreflang=en]')['href'].removeprefix(ORIGIN)
    crumb = s.select_one('.seo-breadcrumb')
    crumb.select('li')[-1].string = {'story':'Van kahvaltısı', 'breakfast':'Kahvaltı', 'faq':'Sorular'}[kind]
    crumb.select('li')[-1]['aria-current'] = 'page'
    if kind == 'story':
        crumb.select('li')[1].a.string = 'Günlük'
    for item, li in zip(next(n for n in graph if n['@type']=='BreadcrumbList')['itemListElement'],crumb.select('li')):
        item['name'] = li.get_text(strip=True)
    if kind == 'breakfast':
        body = breakfast(s)
        rest = next(n for n in graph if n['@type']=='Restaurant')
        rest['makesOffer']['itemOffered']['name'] = 'Serpme Van kahvaltısı'
    elif kind == 'faq':
        body = faq(s,graph)
    else:
        body = article(s,graph)
    script.string = json.dumps(data,ensure_ascii=False).replace('<','\\u003c')
    s.body['class'] = ['sofra', kind]
    s.header.replace_with(BeautifulSoup(header(route,en),'html.parser'))
    s.main.clear()
    s.main.append(crumb)
    s.main.append(BeautifulSoup(body, 'html.parser'))
    if not s.footer.select_one('a[href="/site-haritasi/"]'):
        s.footer.select_one('nav').append(BeautifulSoup(
            '<a href="/site-haritasi/">Site haritası</a><a href="/kahvalti-rehberi/">Kahvaltı rehberi</a>', 'html.parser'))
    for node in s.select('link[rel=stylesheet],script[src^="/sofra.js"]'):
        if not node.get('href','').startswith('/assets/menu/fonts.css'):
            node.decompose()
    s.head.append(BeautifulSoup(asset('sofra.css')+asset('sofra.js'),'html.parser'))
    s.select_one('meta[name=theme-color]')['content'] = '#f2e7d0'
    img = s.select_one('main img')
    for key,value in [('og:image',ORIGIN+img['src']),('og:image:type','image/webp'),
                      ('og:image:width',img['width']),('og:image:height',img['height']),('og:image:alt',img['alt']),
                      ('twitter:image',ORIGIN+img['src']),('twitter:image:alt',img['alt'])]:
        for tag in s.select(f'meta[property="{key}"],meta[name="{key}"]'):
            tag['content'] = value
    file.write_text(str(s).strip()+'\n')
