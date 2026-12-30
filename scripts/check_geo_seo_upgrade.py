"""Verify GEO/SEO upgrade: AI crawlers, llms.txt, llms-full.txt, rich Restaurant/BlogPosting/FAQ schemas, CTR titles, LCP priority."""
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
import json
import re
import sys
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

ROOT = Path(sys.argv[1]).resolve()
ORIGIN = 'https://www.pusulalounge.com'
SKIP_DIRS = {'.git', 'scripts', 'seo', 'node_modules'}

# 1. robots.txt permits all major search & AI crawlers
rp = RobotFileParser()
rp.parse((ROOT / 'robots.txt').read_text().splitlines())
for bot in ['Googlebot', 'Bingbot', 'OAI-SearchBot', 'ChatGPT-User', 'PerplexityBot', 'Claude-SearchBot', 'ClaudeBot', 'Applebot']:
    assert rp.can_fetch(bot, ORIGIN + '/'), f'robots.txt blocks {bot}'

# 2. llms.txt and llms-full.txt exist, have live verified facts and zero broken URLs
llms = (ROOT / 'llms.txt').read_text()
llms_full = (ROOT / 'llms-full.txt').read_text()
assert ORIGIN + '/llms-full.txt' in llms
for token in ['Pusula Lounge', 'Sinek Çıkmazı No:3', '+90 507 816 29 94', '08:00–17:00', '1.700 TL', '500 TL']:
    assert token in llms, f'llms.txt missing {token}'
for token in ['ChIJX5ROthe3yhQRBy7KQJoHBQY', 'Full Menu — English', 'Full Menu — Türkçe', 'Full Menu — Русский', 'Full Menu — العربية', 'Frequently Asked Questions']:
    assert token in llms_full, f'llms-full.txt missing {token}'

ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
sitemap_urls = [el.text for el in ET.parse(ROOT / 'sitemap.xml').getroot().findall('s:url/s:loc', ns)]
for url in sitemap_urls:
    assert url in llms_full, f'llms-full.txt missing sitemap URL: {url}'

# Dish citations should point to the matching rendered menu item and price.
for prefix in ('', 'en/', 'ru/', 'ar/', 'ko/', 'zh/', 'fr/', 'id/', 'fil/', 'zh-tw/'):
    route = prefix + 'menu/'
    menu = BeautifulSoup((ROOT / route / 'index.html').read_text(), 'html.parser')
    graph = json.loads(menu.select_one('script[type="application/ld+json"]').string)['@graph']
    menu_node = next(n for n in graph if n['@type'] == 'Menu')
    service = menu_node['about']
    assert service['provider']['@id'] == ORIGIN + '/#restaurant'
    hours = service['hoursAvailable']
    assert len(set(hours['dayOfWeek'])) == 7
    assert hours['opens'] + '–' + hours['closes'] == '08:00–17:00'
    assert '08:00' in menu.body.get_text() and '17:00' in menu.body.get_text()
    for section in menu_node['hasMenuSection']:
        for item in section['hasMenuItem']:
            assert all(o['seller'] == service['provider'] for o in item['offers'])
            assert item['url'].startswith(ORIGIN + '/' + route + '#')
            assert menu.find(id=urlsplit(item['url']).fragment)
            lines = [line for line in llms_full.splitlines() if '(' + item['url'] + ')' in line]
            assert len(lines) == 1 and item['name'] in lines[0], item['url']
            assert all(o['price'] + ' TRY' in lines[0] for o in item['offers']), item['url']

# 3. HTML checks across all indexable pages
breakfast = {'tr': '/kahvalti/', 'en': '/en/breakfast/', 'ru': '/ru/breakfast/', 'ar': '/ar/breakfast/'}
faq_targets = {route.lstrip('/') + 'index.html' for route in breakfast.values()}
faq_targets.update({'konum/index.html', 'en/location/index.html', 'ru/location/index.html', 'ar/location/index.html'})
for route in breakfast.values():
    assert ORIGIN + route in sitemap_urls and ORIGIN + route in llms
checked = 0
for url in sitemap_urls:
    rel = urlsplit(url).path.lstrip('/') + 'index.html'
    text = (ROOT / rel).read_text()
    soup = BeautifulSoup(text, 'html.parser')
    title = soup.title.get_text().strip()
    assert len(title) <= 65, f'Overlong title ({len(title)}): {rel} -> {title}'
    assert soup.select_one('meta[name="theme-color"]'), f'Missing theme-color: {rel}'
    assert soup.select_one('script[type="speculationrules"]'), f'Missing speculationrules: {rel}'

    graph = json.loads(soup.select_one('script[type="application/ld+json"]').string)['@graph']
    rest = next(n for n in graph if n.get('@type') == 'Restaurant')
    for field in ['description', 'currenciesAccepted', 'knowsLanguage', 'areaServed', 'potentialAction', 'amenityFeature']:
        assert rest.get(field), f'{rel} Restaurant missing {field}'
    # Keep each language selector on the same topic as the canonical alternatives.
    language_routes = {a['hreflang']:a['href'] for a in soup.select('link[hreflang]') if a['hreflang']!='x-default'}
    assert language_routes == {a['hreflang']:urljoin(url,a['href']) for a in soup.select('nav.site-languages a')}, rel
    assert soup.select_one('meta[property="og:image:alt"]')['content'].strip(), rel
    assert soup.select_one('meta[name="twitter:card"]'), rel
    opening = rest['openingHoursSpecification'][0]
    assert (opening['opens'], opening['closes'], len(opening['dayOfWeek'])) == ('00:00','23:59',7), rel
    if soup.select_one('body.guide'):
        crumb = next(n for n in graph if n.get('@type')=='BreadcrumbList')
        assert [n['name'] for n in crumb['itemListElement']] == [n.get_text(strip=True) for n in soup.select('.seo-breadcrumb a, .seo-breadcrumb [aria-current]')], rel
    if rel in ('sik-sorulan-sorular/index.html','en/faq/index.html'):
        faq = next(n for n in graph if n['@type']=='FAQPage')
        answers = [(n['name'],n['acceptedAnswer']['text']) for n in faq['mainEntity']]
        visible = [(el.select_one('summary,h2').get_text(strip=True),el.p.get_text().strip())
                   for el in soup.select('.answers details,main section.visit-section[id]') if el.p]
        assert answers == visible and len(answers)==10, rel
    assert rest['currenciesAccepted'] == 'TRY'
    assert rest['potentialAction']['@type'] == 'ReserveAction'

    for bp in [n for n in graph if n.get('@type') == 'BlogPosting']:
        if soup.select_one('body.guide'):
            assert bp['articleBody'] and len(soup.select('article h2')) == 2, rel
            assert all(n.get_text(strip=True) in bp['articleBody'] for n in soup.select('article p, article h2')), rel
        else:
            assert isinstance(bp.get('wordCount'), int) and bp['wordCount'] > 100, (rel, bp.get('wordCount'))
        assert bp['abstract'] == ' '.join(soup.select_one('article .lead').stripped_strings), rel
        assert bp.get('articleSection'), rel
        assert bp.get('speakable', {}).get('@type') == 'SpeakableSpecification', rel

    if rel in {'index.html','en/index.html','ru/index.html','ar/index.html','zh/index.html','ko/index.html'}:
        faq_nodes = [n for n in graph if n.get('@type') == 'FAQPage']
        assert len(faq_nodes) == 1 and len(faq_nodes[0]['mainEntity']) >= 8, 'Homepage FAQPage missing'

        if rel in {'ko/index.html', 'zh/index.html'}:
            for question in faq_nodes[0]['mainEntity']:
                assert question['name'] in llms_full and question['acceptedAnswer']['text'] in llms_full

    if rel in {'kahvalti-rehberi/index.html', 'en/breakfast-guide/index.html'}:
        termsets = [n for n in graph if n.get('@type') == 'DefinedTermSet']
        assert len(termsets) == 1 and len(termsets[0]['hasDefinedTerm']) == 6, f'{rel} DefinedTermSet missing'

    if urlsplit(url).path in breakfast.values():
        assert {a['hreflang']: a['href'] for a in soup.select('.site-languages a')} == breakfast, rel
        service = rest['makesOffer']['itemOffered']
        assert rest['makesOffer']['url'] == url
        assert service['provider']['@id'] == rest['@id']
        hours = service['hoursAvailable']
        assert (hours['opens'], hours['closes']) == ('08:00', '17:00')
        assert len(set(hours['dayOfWeek'])) == 7
        assert not soup.select('.ad-pill-rating')
        assert len(soup.select('table.breakfast-options tbody tr')) == 5
    else:
        assert 'makesOffer' not in rest, f'{rel} leaked Restaurant.makesOffer'

    if rel in faq_targets:
        faq_nodes = [n for n in graph if n.get('@type') == 'FAQPage']
        assert len(faq_nodes) == 1, f'{rel} missing FAQPage'
        visible_summaries = [s.get_text().strip() for s in soup.select('section.geo-faq details > summary')]
        schema_questions = [q['name'] for q in faq_nodes[0]['mainEntity']]
        answers = [p.get_text(strip=True) for p in soup.select('section.geo-faq details > p')]
        assert answers == [q['acceptedAnswer']['text'] for q in faq_nodes[0]['mainEntity']], rel
        assert visible_summaries == schema_questions and len(schema_questions) >= 3, (rel, visible_summaries, schema_questions)

    if soup.select_one('.hero-title') or rel in {'kahvalti-rehberi/index.html', 'en/breakfast-guide/index.html'}:
        hero = soup.select_one('main img')
        assert hero and hero.get('fetchpriority') == 'high', f'{rel} missing fetchpriority=high'

    ads_scripts = [sc for sc in soup.select('script[src]') if 'ads-measurement' in sc['src']]
    assert len(ads_scripts) == 1, f'{rel} expected 1 ads-measurement.js, got {len(ads_scripts)}'

    checked += 1

# 4. vercel.json GEO headers
v = json.loads((ROOT / 'vercel.json').read_text())
sources = {r['source'] for r in v['headers']}
assert '/llms.txt' in sources and '/llms-full.txt' in sources

print(f'PASS: GEO/SEO upgrade verified ({checked} pages, robots.txt AI bots, llms.txt + llms-full.txt, rich Restaurant/BlogPosting/FAQPage schemas, crisp titles, RU/AR LCP priority, Vercel headers).')
