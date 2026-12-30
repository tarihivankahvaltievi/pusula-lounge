"""Synchronize all locale references after the secondary visitor pages exist."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from build_geo_seo_upgrade import ORIGIN, SPECULATION_RULES, menu_facts
from build_search_appearance import normalize_icons

ROOT = Path(sys.argv[1]).resolve()
LANGS = ['tr','en','ru','ar','ko','zh','fr','id','fil','zh-TW']
PRICES = menu_facts()
LABELS = {
    'ar': ('فطور فان', 'شخصان', '٣ أشخاص', '٤ أشخاص'),
    'tr': ('Serpme Van kahvaltısı', '2 kişi', '3 kişi', '4 kişi'),
    'en': ('Van breakfast', '2 guests', '3 guests', '4 guests'),
    'ru': ('Ванский завтрак', '2 гостя', '3 гостя', '4 гостя'),
    'fr': ('Petit-déjeuner de Van', '2 pers.', '3 pers.', '4 pers.'),
    'id': ('Sarapan Van', '2 orang', '3 orang', '4 orang'),
    'fil': ('Almusal ng Van', '2 tao', '3 tao', '4 na tao'),
    'zh': ('凡城早餐','2人','3人','4人'), 'zh-TW': ('凡城早餐','2人','3人','4人'),
    'ko': ('반 지역식 아침 식사','2인','3인','4인')
}


def base(lang):
    return '/' if lang == 'tr' else '/' + lang.lower() + '/'


def price_note(lang):
    label, *groups = LABELS[lang]
    totals = []
    for size, group in enumerate(groups, 2):
        total = format(PRICES['p'+str(size)], ',')
        if lang in ('tr', 'id'):
            total = total.replace(',', '.')
        totals.append(f'<span>{group} <bdi dir="ltr">{total} TL</bdi></span>')
    return ('<div class="breakfast-cost"><strong>' + label +
            ' · <bdi dir="ltr">08:00–17:00</bdi></strong><div>' +
            ''.join(totals) + '</div></div>')


def shared_hours():
    home = BeautifulSoup((ROOT/'index.html').read_text(), 'html.parser')
    graph = json.loads(home.select_one('script[type="application/ld+json"]').string)['@graph']
    return next(n for n in graph if n['@type']=='Restaurant')['openingHoursSpecification']


HOURS = shared_hours()
menus = [{'@type':'Menu','@id':ORIGIN+base(l)+'menu/#menu',
          'url':ORIGIN+base(l)+'menu/','inLanguage':l} for l in LANGS]
for path in sorted(ROOT.rglob('index.html')):
    text = path.read_text()
    soup = BeautifulSoup(text, 'html.parser')
    lang = soup.html['lang']
    url = soup.select_one('link[rel=canonical]')['href']
    script = soup.select_one('script[type="application/ld+json"]')
    data = json.loads(script.string)
    if '@graph' not in data:
        # Short local guides use the same identity, map, menu and reservation as their home.
        home = BeautifulSoup((ROOT/base(lang).strip('/')/'index.html').read_text(), 'html.parser')
        shared = json.loads(home.select_one('script[type="application/ld+json"]').string)['@graph']
        restaurant = next(n for n in shared if n['@type']=='Restaurant')
        website = next(n for n in shared if n['@type']=='WebSite')
        page = {'@type':'WebPage','@id':url+'#webpage','url':url,'inLanguage':lang,
                'name':soup.title.get_text(),'description':data['description'],
                'isPartOf':{'@id':ORIGIN+'/#website'},'about':{'@id':ORIGIN+'/#restaurant'}}
        data.pop('@context')
        data['about'] = {'@id':ORIGIN+'/#restaurant'}
        data['@id'] = url + ('#article' if data['@type']=='BlogPosting' else '#collection')
        data['mainEntityOfPage'] = {'@id':page['@id']}
        page['mainEntity'] = {'@id':data['@id']}
        data = {'@context':'https://schema.org','@graph':[restaurant,website,page,data]}
        text = normalize_icons(text).replace('</head>', '<meta name="theme-color" content="#f4efc8">'
                '<meta name="robots" content="index,follow,max-image-preview:large">' + SPECULATION_RULES + '</head>')
    nodes = {n['@type']: n for n in data['@graph']}
    page = nodes['WebPage']
    if url == ORIGIN+'/en/faq/':
        answers = {section.h2.get_text(strip=True): section.p.get_text(strip=False).strip()
                   for section in soup.select('main section[id]') if section.h2 and section.p}
        for question in nodes['FAQPage']['mainEntity']:
            question['acceptedAnswer']['text'] = answers[question['name']]
    if soup.select_one('body.guide'):
        # Mirror the rendered trail and link each collection to its published stories.
        elements = []
        for pos, element in enumerate(soup.select('.seo-breadcrumb a,.seo-breadcrumb [aria-current]'), 1):
            elements.append({'@type':'ListItem','position':pos, 'name':element.get_text(strip=True),
                             'item':urljoin(url, element.get('href',url))})
        page['breadcrumb'] = {'@id':url+'#breadcrumb'}
        data['@graph'] = [n for n in data['@graph'] if n['@type']!='BreadcrumbList']
        data['@graph'].append({'@type':'BreadcrumbList', **page['breadcrumb'], 'itemListElement':elements})
        if 'BlogPosting' in nodes:
            nodes['BlogPosting']['isPartOf'] = {'@id':ORIGIN+base(lang)+'blog/#collection'}
            nodes['BlogPosting']['publisher'] = {'@id':ORIGIN+'/#restaurant'}
        else:
            nodes['CollectionPage']['hasPart'] = [
                {'@id':urljoin(url,a['href'])+'#article'} for a in soup.select('main section a[href]')]
    if 'makesOffer' in nodes['Restaurant']:
        page['mainEntity'] = {'@id':nodes['Restaurant']['makesOffer']['itemOffered']['@id']}
    for key in ('Blog', 'DefinedTermSet'):
        if key in nodes:
            page['mainEntity'] = {'@id':nodes[key]['@id']}
    for node in data['@graph']:
        if node['@type']=='WebSite':
            node['inLanguage'] = LANGS
        if node['@type']=='Restaurant':
            node['hasMenu'] = menus
            node['openingHoursSpecification'] = HOURS
        if node['@type']=='WebPage':
            node['name'] = soup.title.get_text()
            node['description'] = soup.select_one('meta[name=description]')['content']
    encoded = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    text = text.replace(script.string, encoded, 1)
    if soup.select_one('#reservation-form'):
        text = re.sub(r'<!-- portions -->.*?<!-- /portions -->', '', text, flags=re.S)
        text = text.replace('<div class="quick-wa-pills">', '<!-- portions -->'+price_note(lang)+'<!-- /portions --><div class="quick-wa-pills">')
    if text != path.read_text():
        path.write_text(text)
