"""Static home and menu layouts. Turkish HTML is the source for the home
structure, dish IDs, descriptions and prices. No runtime translation."""
from html import escape as e
from pathlib import Path
import json
import re
from bs4 import BeautifulSoup
from business_entity import ADDRESS, WALKING_DIRECTIONS

HERE = Path(__file__).parent
COPY = json.loads((HERE/'lounge_copy.json').read_text())
LOCALES = dict(tr='tr_TR', en='en_US', ru='ru_RU', ar='ar_AR', ko='ko_KR', zh='zh_CN')
LABELS = dict(tr='Türkçe', en='English', ru='Русский', ar='العربية', ko='한국어', zh='中文')
ORIGIN = 'https://www.pusulalounge.com'
HOME = {lang: '/' if lang == 'tr' else f'/{lang}/' for lang in COPY}
MENUS = {lang: path+'menu/' for lang, path in HOME.items()}
LOGO = '/assets/pusula-lounges-logo-screen-180.webp?v=897b30b6a45a'


def paths(lang):
    return (HOME[lang], MENUS[lang], '/rezervasyon/' if lang == 'tr' else f'/{lang}/reservation/',
            '/kahvalti/' if lang == 'tr' else MENUS[lang]+'#kahvalti' if lang in ('ko','zh') else f'/{lang}/breakfast/',
            '/konum/' if lang == 'tr' else WALKING_DIRECTIONS if lang in ('ko','zh') else f'/{lang}/location/')


def switcher(lang, group):
    links = ''.join(f'<a lang="{code}" dir="auto" href="{group[code]}">{name}</a>'
                    for code, name in LABELS.items() if code != lang)
    return (f'<details class="locale-picker"><summary aria-label="{COPY[lang]["languages"]}">'
            f'{lang.upper()}</summary><div>{links}</div></details>')


def localize_home(s, lang, price):
    c = COPY[lang]
    home, menu, book, breakfast, location = paths(lang)
    one = s.select_one
    # Keep decorative spans, stars, icons and keyboard labels intact.
    def label(node, value):
        node.find(string=lambda text: text.strip(), recursive=False).replace_with(value)
    def set_text(selector, key):
        for node in s.select(selector):
            label(node, c[key])
    def link(node, url, title):
        node['href'] = url
        label(node, title)

    for selector in ['.desktop-nav a[hreflang],.desktop-nav .locale-picker', '.menu-language,.menu-footer .locale-picker']:
        one(selector).replace_with(BeautifulSoup(switcher(lang, HOME),'html.parser'))
    if one('.footer-bottom a[hreflang]'):
        one('.footer-bottom a[hreflang]').decompose()
    one('.hero-title')['dir'] = one('.footer-brand h2')['dir'] = 'ltr'
    one('.footer-phone')['dir'] = 'ltr'
    one('.footer-contact address')['dir'] = 'ltr'
    one('.footer-contact address')['lang'] = 'tr'
    one('.hero')['class'] = ['hero','motion-paused']
    if lang == 'tr':
        one('.hero-local-summary').string = f'Taksim, Beyoğlu · Sınırsız çaylı serpme Van kahvaltısı (2 kişi {price}) · Akşam yemeği & kahve'
        return

    for node in s.select('[href],[src],[data-src],[data-display],[data-display-srcset],[srcset],[data-srcset]'):
        for key in ['href','src','data-src','data-display','data-display-srcset','srcset','data-srcset']:
            if node.has_attr(key):
                node[key] = re.sub(r'(^|, )assets/',r'\1/assets/',node[key])
    for node in s.select('a[href]'):
        href = node['href']
        if href.startswith(('rezervasyon/','/rezervasyon/')):
            node['href'] = book + href.split('rezervasyon/')[1]
        elif href in ['menu/', '/menu/']:
            node['href'] = menu
        elif href in ['kahvalti/','/kahvalti/']:
            node['href'] = breakfast
        elif href in ['konum/', '/konum/']:
            node['href'] = location
        elif href.startswith('blog/'):
            node['href'] = '/en/blog/dinner-waffle-coffee-taksim/'
            node['hreflang'] = 'en'
    for sel, key in [
        ('.home-skip','skip'), ('.desktop-nav a[href="#top"]','home'),
        ('.menu-toggle-label,.menu-featured,.hero-button--menu span,.desktop-nav > a:nth-child(2),.footer-button:first-child','menu'),
        ('.hero-button--reservation span,.mobile-nav a:nth-child(2),.desktop-nav > a:nth-child(6),.footer-button--outline','book'),
        ('.desktop-nav > a:nth-child(3),.mobile-nav a:last-child','breakfast'),
        ('.desktop-nav > a:nth-child(4),.menu-visit > span > span','location'),
        ('a[href="#hikayemiz"],#story-title','story'),('.menu-close','close'),
        ('.hero-rating-caption','reviews'),('.hero-rating .visually-hidden','newTab'),
        ('#services-title','services'),('#gallery-title','gallery'),('.wall-hint','hint'),
        ('.stream-open,.stream-fallback summary','browse'),('#faq-title','faqTitle'),
        ('.menu-intro','meet'),('.menu-visit strong','visit'),('.menu-directions','directions'),
        ('.footer-bottom a','back'),('.footer-hours > span:first-child','open'),
        ('.footer-hours > span:last-child','breakfast')
    ]:
        set_text(sel,key)
    for selector, name in [('.brand','Pusula Lounge · '+c['home']), ('.menu-toggle',c['openMenu']),
            ('.menu-backdrop,.menu-close',c['closeMenu']), ('nav[aria-label],.site-menu',c['menu']),
            ('.hero,.hero-title','Pusula Lounge · Taksim · '+c['breakfast']),
            ('.wall-matrix',c['gallery']), ('.stream-viewer-close',c['close']),
            ('.stream-viewer-prev',c['prev']), ('.stream-viewer-next',c['next']),
            ('.footer-phone','Pusula Lounge +90 507 816 29 94')]:
        for node in s.select(selector):
            node['aria-label'] = name
    one('.hero-local-summary').string = c['summary'].format(price=price)
    one('.hero-rating')['href'] = f'https://www.google.com/search?hl={lang}&q=Pusula+Lounge+reviews'
    one('.footer-phone').find(string=re.compile('0507')).replace_with('+90 507 816 29 94')
    one('.footer-hours span span').string = ' '+c['daily']+' 08:00–17:00'
    one('.hero-slide--venue')['alt'] = c['captions'][0]
    one('.story-media img')['alt'] = c['tram']
    for card, labels, alt in zip(s.select('.sofra-card'), c['cards'], [c['photo'], *[c['captions'][i] for i in [0,2,10]]]):
        card.img['alt'] = alt
        card.h3.string, card.p.string, card.a.span.string = labels[:3]
        if len(labels)>3:
            card.select_one('.sofra-secondary-link').string = labels[3]
    for p, value in zip(s.select('.story-content p'), c['paragraphs']):
        p.string = value
    one('.stream-footer p').string = c['galleryText']
    for group in ['.stream-sources', '.stream-fallback']:
        nodes = s.select(group+' a')
        assert len(nodes) == len(c['captions'])
        for node, caption in zip(nodes,c['captions']):
            node.string = node['data-alt'] = node['data-caption'] = caption
    assert len(s.select('.faq-item')) == len(c['faq'])
    for item, (q,a), target in zip(s.select('.faq-item'), c['faq'], [
            (breakfast,c['breakfast']),None,None,None,(menu,c['menu']),(book,c['book']),None,(location,c['location'])]):
        label(item.summary,q)
        item.p.string = a
        if target:
            item.p.append(' ')
            anchor = s.new_tag('a', href=target[0])
            anchor.string = target[1]
            item.p.append(anchor)
    journal = one('.site-footer .business-source a')
    if lang == 'en':
        link(journal,'/en/blog/',c['guide'])
    else:
        link(journal,breakfast,c['guide'] if lang in ('ru','ar') else c['menu'])
    if lang == 'ar':
        for t in s.body.find_all(string=re.compile('08:00–17:00|[0-9,]+ TL')):
            t.replace_with(BeautifulSoup(re.sub(r'08:00–17:00|[0-9,]+ TL',r'<bdi dir="ltr">\g<0></bdi>',t),'html.parser'))


def menu_body(source, lang, items, asset_url):
    c = COPY[lang]
    home, menu, book, breakfast, location = paths(lang)
    groups = source.select('.menu-section')
    assert len(groups) == len(c['categories']) == 4
    if items:
        assert set(items) == {row['id'] for row in source.select('.menu-item')}
    links = ''.join(f'<a href="#{section["id"]}">{e(title)}</a>' for section,title in zip(groups,c['categories']))
    markup = f'''<body id="top">
<a class="skip-link" href="#kahvalti">{c["skip"]}</a>
<header class="menu-header"><div class="header-wrap">
<a class="brand" href="{home}" aria-label="Pusula Lounge · {c["home"]}"><img src="{LOGO}" width="62" height="58" alt="Pusula Lounge"></a>
<div><h1>{c["menuTitle"]}</h1><p>{c["daily"]} <bdi dir="ltr">08:00–17:00</bdi></p></div>
{switcher(lang, MENUS)}
</div></header>
<main id="content">
<nav class="category-nav" aria-label="{c["menu"]}"><div class="category-inner">{links}</div></nav>
<div class="menu-search" id="menu-search">
<form class="search-form" role="search"><label class="sr-only" for="menu-query">{c["search"]}</label>
<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="10" cy="10" r="7.5"/><path d="m16 16 6 6"/></svg>
<input type="search" id="menu-query" placeholder="{c["search"]}" autocomplete="off" enterkeyhint="search">
<button class="clear-search" aria-label="{c["clear"]}" type="reset" hidden>×</button></form>
<button class="view-toggle" type="button" aria-pressed="false"><span aria-hidden="true"></span>{c["prices"]}</button>
<p class="search-status" role="status" data-label="{c["results"]}"></p></div>
<div class="menu-book">
<div class="search-empty" data-nosnippet hidden><h2>{c["empty"]}</h2><button type="button">{c["reset"]}</button></div>'''
    gallery = '/assets/gallery/kahvalti-sofrasi'
    srcset = ', '.join(asset_url(gallery+suffix+'.webp')+f' {width}w' for suffix,width in
                        [('-screen-400',400),('-screen-600',600),('-1200',1200)])
    avif = ', '.join(asset_url('/assets/hero-sofra-'+suffix+'.avif')+f' {width}w'
                     for suffix,width in [('480',480),('800',800),('fast',1600)])
    sizes = '(max-width: 940px) 96vw, 900px'
    for section,title in zip(groups,c['categories']):
        key = section['id']
        markup += f'\n<section class="menu-section" id="{key}" aria-labelledby="{key}-title">'
        if key == 'kahvalti':
            markup += f'<picture><source type="image/avif" srcset="{avif}" sizes="{sizes}"><img class="spread" src="{asset_url(gallery+"-1200.webp")}" srcset="{srcset}" sizes="{sizes}" width="1200" height="800" fetchpriority="high" alt="{c["photo"]}"></picture>'
        markup += f'<h2 id="{key}-title">{e(title)}</h2>'
        if key in c['dishNotes']:
            dish = 'gozleme' if key == 'gozlemeler' else 'menemen'
            src = asset_url(f'/assets/menu/{dish}-crop-160.webp')
            markup += (f'<p class="dish-intro"><img src="{src}" width="72" height="72" alt="" loading="lazy" decoding="async">'
                       f'{e(c["dishNotes"][key])}</p>')
        markup += '<ul class="items">\n'
        for row in section.select('.menu-item'):
            slug = row['id']
            name,desc = items[slug] if items else (row.h3.text,row.select_one('.item-detail p').text)
            price = row.select_one('.price')
            portion = row.select_one('.portion-prices')
            if portion:
                for small,people in zip(portion.select('span > small'),c['people']):
                    small.string = people
                if lang != 'tr':
                    for b in portion.select('b'):
                        b.contents[0].replace_with(b.contents[0].replace('.',','))
            markup += (f'<li class="menu-item" id="{slug}"><div class="item-heading"><h3>{e(name)}</h3>{price or ""}</div>'
                       f'{portion or ""}<div class="item-detail"><p>{e(desc)}</p></div></li>\n')
        markup += '</ul></section>'
    guide = '/blog/taksimde-menemen-gozleme/' if lang == 'tr' else '/en/blog/menemen-and-gozleme-taksim/' if lang == 'en' else breakfast
    markup += f'''</div>
<!-- RESERVATION-DISCOVERY:START --><section class="menu-end">
<p>{c["allergy"]}</p><a class="visit-button" href="{book}?visit=breakfast">{c["book"]} ↗</a>
<a href="{e(location)}">{c["directions"]}</a>
<a href="{guide}">{c["guide"] if lang not in ("ko","zh") else c["breakfast"]}</a>
</section><!-- RESERVATION-DISCOVERY:END -->
</main>
<footer class="menu-footer"><a href="{home}">Pusula Lounge</a> · {c["open"]}
<address lang="tr" dir="ltr">{ADDRESS}</address>
<a dir="ltr" href="tel:+905078162994">+90 507 816 29 94</a> · <a href="#top">{c["back"]} ↑</a></footer>
<script defer src="/menu/menu.js"></script></body>'''
    return BeautifulSoup(markup, 'html.parser').body


def metadata(s, lang, is_menu, price):
    c = COPY[lang]
    home, menu, book, _, _ = paths(lang)
    url = ORIGIN+(menu if is_menu else home)
    s.html['lang'] = lang
    if lang == 'ar':
        s.html['dir'] = 'rtl'
    s.select_one('link[rel=canonical]')['href'] = url
    s.select_one('meta[property="og:url"]')['content'] = url
    s.select_one('meta[property="og:locale"]')['content'] = LOCALES[lang]
    for tag in s.select('meta[property="og:locale:alternate"]'):
        tag.decompose()
    for code, locale in LOCALES.items():
        if code != lang:
            s.head.append(s.new_tag('meta',property='og:locale:alternate',content=locale))
    if lang != 'tr':
        # Search appearance further tailors the existing TR/EN/RU/AR snippets.
        title = f'Pusula Lounge · Taksim · {c["menuTitle" if is_menu else "breakfast"]}'
        desc = (f'{c["menuTitle"]} · {c["daily"]} 08:00–17:00 · {c["breakfast"]} '
                f'({c["people"][0]} {price}) · '+ ' · '.join(c['categories'][1:]) if is_menu
                else c['summary'].format(price=price) + f' · {c["open"]} · {c["daily"]} 08:00–17:00')
        s.title.string = title
        for key, value in [('title',title),('description',desc),('image:alt',c['photo'])]:
            for tag in s.select(f'meta[name="{key}"],meta[property="og:{key}"],meta[name="twitter:{key}"]'):
                tag['content'] = value
    ld = s.select_one('script[type="application/ld+json"]')
    data = json.loads(ld.string)
    graph = data['@graph']
    graph[:] = [node for node in graph if node['@type'] != 'FAQPage']
    nodes = {n['@type']:n for n in graph}
    restaurant = nodes['Restaurant']
    restaurant['acceptsReservations'] = restaurant['contactPoint']['url'] = ORIGIN+book
    restaurant['menu'] = ORIGIN+menu
    web = nodes['WebPage']
    web.update({'@id':url+'#webpage','url':url,'inLanguage':lang,'name':s.title.text,
                'description':s.select_one('meta[name=description]')['content']})
    if lang != 'tr':
        web['translationOfWork'] = {'@id':ORIGIN+('/menu/' if is_menu else '/')+'#webpage'}
    if is_menu:
        web['breadcrumb'] = {'@id':url+'#breadcrumb'}
        nodes['BreadcrumbList'].update({'@id':url+'#breadcrumb','itemListElement':[
            {'@type':'ListItem','position':1,'name':c['home'],'item':ORIGIN+home},
            {'@type':'ListItem','position':2,'name':c['menuTitle'],'item':url}]})
        sections = []
        for group in s.select('.menu-section'):
            dishes = []
            for row in group.select('.menu-item'):
                target = url+'#'+row['id']
                dishes.append({'@type':'MenuItem','@id':target,'url':target,
                               'name':row.h3.text,'description':row.p.text})
            sections.append({'@type':'MenuSection','@id':url+'#'+group['id'],
                             'name':group.h2.text,'hasMenuItem':dishes})
        nodes['Menu'].update({'@id':url+'#menu','url':url,'inLanguage':lang,'name':c['menuTitle'],
                             'hasMenuSection':sections})
    ld.string = json.dumps(data,ensure_ascii=False).replace('<','\\u003c')


def build_pages(root, international, asset_url):
    source = BeautifulSoup((root/'menu/index.html').read_text(),'html.parser')
    total = int(re.sub(r'\D','',source.select_one('.portion-prices b').text))
    templates = [(root/p/'index.html').read_text() for p in ('','menu')]
    for lang in COPY:
        items = None
        if lang in international:
            items = international[lang]['items']
        elif lang != 'tr':
            items = json.loads((HERE/f'menu_{lang}.json').read_text())
        price = (f'{total:,}'.replace(',','.') if lang=='tr' else f'{total:,}')+' TL'
        for is_menu, group in enumerate([HOME,MENUS]):
            s = BeautifulSoup(templates[is_menu],'html.parser')
            for tag in s.select('link[hreflang],script[type=speculationrules],script[src^="/ads-measurement"],nav.site-languages'):
                tag.decompose()
            if is_menu:
                s.body.replace_with(menu_body(source, lang, items, asset_url))
                for tag in s.select('link[href^="/seo-common"],link[href^="/menu-budget"],link[href^="/search-decisions"]'):
                    tag.decompose()
            else:
                localize_home(s, lang, price)
            metadata(s, lang, is_menu, price)
            path = root/group[lang].lstrip('/')/'index.html'
            path.parent.mkdir(exist_ok=True,parents=True)
            # Keep critical CSS near the start, before the structured data.
            anchor = s.select_one('meta[name=viewport]')
            critical = s.select('link[rel=preload],link[rel=stylesheet]')
            critical.sort(key=lambda tag: 'aycicegi' in tag['href'])
            for tag in critical:
                anchor.insert_after(tag.extract())
                anchor = tag
            text = re.sub(r'\n[ \t]*\n+', '\n', str(s))
            text = text.replace('<!-- LANGUAGES:START --><!-- LANGUAGES:END -->','')
            path.write_text(text.replace('viewbox=', 'viewBox=').rstrip()+'\n')
