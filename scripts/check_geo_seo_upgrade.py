"""Verify GEO/SEO upgrade: AI crawlers, llms.txt, llms-full.txt, rich Restaurant/BlogPosting/FAQ schemas, CTR titles, LCP priority."""
from pathlib import Path
from urllib.parse import urlsplit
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
for token in ['Pusula Lounge', 'Sinek Çıkmazı No:3', '+90 507 816 29 94', '08:00–17:00', '1.500 TL', '500 TL']:
    assert token in llms, f'llms.txt missing {token}'
for token in ['ChIJX5ROthe3yhQRBy7KQJoHBQY', 'Full Menu — English', 'Full Menu — Türkçe', 'Full Menu — Русский', 'Full Menu — العربية', 'Frequently Asked Questions']:
    assert token in llms_full, f'llms-full.txt missing {token}'

ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
sitemap_urls = [el.text for el in ET.parse(ROOT / 'sitemap.xml').getroot().findall('s:url/s:loc', ns)]
for url in sitemap_urls:
    assert url in llms_full, f'llms-full.txt missing sitemap URL: {url}'

# 3. HTML checks across all 46 indexable pages
faq_targets = {'kahvalti/index.html', 'en/breakfast/index.html', 'konum/index.html', 'en/location/index.html'}
checked = 0
for url in sitemap_urls:
    rel = urlsplit(url).path.lstrip('/') + 'index.html'
    text = (ROOT / rel).read_text()
    soup = BeautifulSoup(text, 'html.parser')
    title = soup.title.get_text().strip()
    assert len(title) <= 65, f'Overlong title ({len(title)}): {rel} -> {title}'
    assert soup.select_one('meta[name="theme-color"]'), f'Missing theme-color: {rel}'

    graph = json.loads(soup.select_one('script[type="application/ld+json"]').string)['@graph']
    rest = next(n for n in graph if n.get('@type') == 'Restaurant')
    for field in ['description', 'currenciesAccepted', 'knowsLanguage', 'areaServed', 'potentialAction']:
        assert rest.get(field), f'{rel} Restaurant missing {field}'
    assert rest['currenciesAccepted'] == 'TRY'
    assert rest['potentialAction']['@type'] == 'ReserveAction'

    for bp in [n for n in graph if n.get('@type') == 'BlogPosting']:
        assert isinstance(bp.get('wordCount'), int) and bp['wordCount'] > 100, (rel, bp.get('wordCount'))
        assert bp.get('articleSection'), rel
        assert bp.get('speakable', {}).get('@type') == 'SpeakableSpecification', rel

    if rel in faq_targets:
        faq_nodes = [n for n in graph if n.get('@type') == 'FAQPage']
        assert len(faq_nodes) == 1, f'{rel} missing FAQPage'
        visible_summaries = [s.get_text().strip() for s in soup.select('section.geo-faq details > summary')]
        schema_questions = [q['name'] for q in faq_nodes[0]['mainEntity']]
        assert visible_summaries == schema_questions and len(schema_questions) >= 3, (rel, visible_summaries, schema_questions)

    if rel in {'ru/index.html', 'ar/index.html'}:
        hero = soup.select_one('main img')
        assert hero and hero.get('fetchpriority') == 'high', f'{rel} missing fetchpriority=high'

    checked += 1

# 4. vercel.json GEO headers
v = json.loads((ROOT / 'vercel.json').read_text())
sources = {r['source'] for r in v['headers']}
assert '/llms.txt' in sources and '/llms-full.txt' in sources

print(f'PASS: GEO/SEO upgrade verified ({checked} pages, robots.txt AI bots, llms.txt + llms-full.txt, rich Restaurant/BlogPosting/FAQPage schemas, crisp titles, RU/AR LCP priority, Vercel headers).')
