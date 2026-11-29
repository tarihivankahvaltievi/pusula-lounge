"""Verify search-result appearance assets, site name, priceRange and llms.txt."""
from pathlib import Path
from urllib.parse import urlsplit
import json, re, sys
from bs4 import BeautifulSoup
from PIL import Image

ROOT = Path(sys.argv[1]).resolve()
ORIGIN = 'https://www.pusulalounge.com'
SKIP_DIRS = {'.git', 'scripts', 'seo', 'node_modules'}

expected_images = {
    'favicon-96x96.png': (96, 96),
    'favicon-192x192.png': (192, 192),
    'apple-touch-icon.png': (180, 180),
    'assets/pusula-lounge-logo-512.png': (512, 512),
}
for rel, size in expected_images.items():
    path = ROOT / rel
    assert path.exists(), f'missing {rel}'
    with Image.open(path) as img:
        assert img.size == size, (rel, img.size, size)

ico = ROOT / 'favicon.ico'
assert ico.exists() and ico.stat().st_size > 1000, 'invalid favicon.ico'

pages = [
    p for p in sorted(ROOT.rglob('*.html'))
    if not (set(p.relative_to(ROOT).parts) & SKIP_DIRS) and not p.name.startswith('google')
]
checked = 0
for page in pages:
    text = page.read_text()
    if '</head>' not in text:
        continue
    soup = BeautifulSoup(text, 'html.parser')
    icons = [tag.get('href') for tag in soup.select('head link[rel~="icon"], head link[rel="apple-touch-icon"]')]
    assert icons == ['/favicon.ico', '/favicon-96x96.png', '/favicon-192x192.png', '/apple-touch-icon.png'], (page, icons)
    assert all('?v=' not in href for href in icons), (page, icons)
    if page.name == '404.html':
        continue
    checked += 1
    title = soup.title.get_text().strip()
    desc = soup.select_one('meta[name="description"]')['content'].strip()
    assert len(desc) <= 165, (page, len(desc))
    og_title = soup.select_one('meta[property="og:title"]')['content'].strip()
    assert og_title, page
    if page.relative_to(ROOT).as_posix() in {'kahvalti/index.html', 'en/breakfast/index.html'}:
        assert og_title == title, (page, og_title, title)
    assert soup.select_one('meta[property="og:description"]')['content'].strip() == desc, page
    for block in soup.select('script[type="application/ld+json"]'):
        data = json.loads(block.string)
        for node in data.get('@graph', [data]):
            if node.get('@type') == 'Restaurant' and node.get('@id') == ORIGIN + '/#restaurant':
                assert node.get('priceRange') == '₺250–₺3000', (page, node.get('priceRange'))
                logo = node.get('logo')
                logo_url = logo['url'] if isinstance(logo, dict) else logo
                assert logo_url == ORIGIN + '/assets/pusula-lounge-logo-512.png', (page, logo_url)
            if node.get('@type') == 'WebSite' and node.get('@id') == ORIGIN + '/#website':
                assert node.get('alternateName') == ['Pusula Lounge Taksim', 'pusulalounge.com'], (page, node.get('alternateName'))
            if node.get('@type') == 'WebPage':
                assert node.get('name') in {title, og_title}, (page, node.get('name'), title)
                assert node.get('description') == desc, (page, node.get('description'), desc)

home_h1 = BeautifulSoup((ROOT / 'index.html').read_text(), 'html.parser').find('h1').get_text()
assert 'PUSULA LOUNGE' in home_h1, repr(home_h1)

llms = (ROOT / 'llms.txt').read_text()
for required in ['Pusula Lounge', 'Sinek Çıkmazı No:3', '+90 507 816 29 94', '08:00–17:00', '1.500 TL', '500 TL']:
    assert required in llms, f'llms.txt missing {required}'
llms_urls = re.findall(r'\((https://www\.pusulalounge\.com/[^)]*)\)', llms)
assert len(llms_urls) >= 15, len(llms_urls)
for url in llms_urls:
    target = ROOT / urlsplit(url).path.lstrip('/') / 'index.html'
    assert target.exists(), f'broken llms.txt link: {url}'

print(f'PASS: favicons, 512px logo, site name, priceRange, H1 spacing, {checked} pages and {len(llms_urls)} llms.txt links.')
