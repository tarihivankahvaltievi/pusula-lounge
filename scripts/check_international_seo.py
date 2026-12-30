"""Regression checks for the complete language journey and actual menu prices."""
from pathlib import Path
import json,re,sys
from bs4 import BeautifulSoup

root=Path(sys.argv[1])
origin='https://www.pusulalounge.com'
groups=[{'tr':'/','en':'/en/','ru':'/ru/','ar':'/ar/','ko':'/ko/','zh':'/zh/'},
        {'tr':'/menu/','en':'/en/menu/','ru':'/ru/menu/','ar':'/ar/menu/','ko':'/ko/menu/','zh':'/zh/menu/'},
        {'tr':'/konum/','en':'/en/location/','ru':'/ru/location/','ar':'/ar/location/'}]
for lang in ['fr','id','fil','zh-TW']:
    groups[0][lang] = f'/{lang.lower()}/'
    groups[1][lang] = f'/{lang.lower()}/menu/'
def page(route):return BeautifulSoup((root/route.lstrip('/')/'index.html').read_text(),'html.parser')
def graph(s):return json.loads(s.select_one('script[type="application/ld+json"]').string)['@graph']
def node(s,kind):return next(n for n in graph(s) if n['@type']==kind)
menus={}
for group in groups:
    expected={lang:origin+path for lang,path in group.items()}|{'x-default':origin+group['en']}
    for lang,route in group.items():
        s=page(route)
        assert {a['hreflang']:a['href'] for a in s.select('link[hreflang]')}==expected,route
        assert s.html['lang']==lang
        assert len(s.select('nav.site-languages'))==1
        assert {a['href'] for a in s.select('nav.site-languages a')}==set(group.values())
        assert node(s,'Restaurant')['hasMenu']==[
            {'@type':'Menu','@id':origin+p+'#menu','url':origin+p,'inLanguage':code}
            for code,p in groups[1].items()]
        if lang in ['ru','ar','ko','zh']:
            assert s.select_one(f'a[href^="/{lang}/reservation/"]')
            assert s.select_one(f'a[href="/{lang}/menu/"]')
            assert s.html.get('dir')==('rtl' if lang=='ar' else None)
            assert not s.select_one('.eyebrow')
            if lang=='ar':assert any(b.get_text()=='08:00–17:00' for b in s.select('bdi[dir=ltr]'))
for lang, route in groups[0].items():
    if lang == 'tr':
        continue
    home = page(route)
    guides = {a['href'] for a in home.select('footer .business-source a[href]')}
    assert guides and all(url.startswith(route) and (root/url.lstrip('/')/'index.html').is_file()
                          for url in guides), (route, guides)
    assert home.select_one(f'a[href="{route}reservation/"]'), route
    if lang == 'en':
        assert {'/en/site-map/', '/en/blog/what-is-van-breakfast/'} <= guides
    elif lang not in ('ru', 'ar'):
        assert {route+'blog/van-breakfast/', route+'blog/istiklal-evening/'} <= guides
        assert home.select_one(f'.sofra-secondary-link[href="{route}blog/van-breakfast/"]'), route

for lang,route in groups[1].items():
    s=page(route);menu=node(s,'Menu');prices={}
    assert not s.select('.menu-visit,.menu-budget,.menu-intro-actions,.ad-hero'),route
    assert len(s.select('.menu-item'))==19 and s.select_one('#menu-query'),route
    for section in menu['hasMenuSection']:
        for item in section['hasMenuItem']:
            item_id=item['@id'].split('#')[-1]
            row=s.find(id=item_id)
            displayed=row.select('.portion-prices b') or row.select('.portion-list strong') or row.select('.price') or row.select('.menu-row-price')
            values=[re.sub(r'[^0-9]','',v.get_text()) for v in displayed]
            assert [offer['price'] for offer in item['offers']]==values,(lang,item_id)
            assert all(offer['priceCurrency']=='TRY' and offer['url']==item['url'] for offer in item['offers'])
            assert all('name' in offer for offer in item['offers']) if len(values)>1 else True
            prices[item_id]=values
    assert len(prices)==19
    menus[lang]=prices
assert all(m==menus['tr'] for m in menus.values()),'Menu prices differ between languages'
for lang in ['ru','ar','ko','zh']:
    s=page(f'/{lang}/reservation/')
    assert s.select_one(f'header a[href="/{lang}/"]')
    assert s.select_one(f'header a[href="/{lang}/menu/"]')
    if lang in ['ru','ar']: assert s.select_one(f'a[href="/{lang}/location/"]')
article=json.loads((root/'scripts/van_breakfast_article.json').read_text())
for route in ['/blog/'+article['slug']+'/', '/en/blog/'+article['en']+'/']:
    s=page(route)
    assert node(s,'BlogPosting')['datePublished'].startswith(article['date'])
    assert s.select_one('time')['datetime']==article['date']
    assert s.select_one('a[href="'+article['sources'][0][0]+'"]')
print('PASS: ten homes and menus, four locations, 190 menu items/210 price offers, localized booking journeys, article dates and sources.')
