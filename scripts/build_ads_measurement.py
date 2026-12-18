"""Install the consent-controlled Ads tag across all HTML pages and seal CSP."""
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
from bs4 import BeautifulSoup

SKIP_DIRS = {'.git', 'scripts', 'seo', 'node_modules'}

root = Path(sys.argv[1]).resolve()
digest = hashlib.sha256((root / 'ads-measurement.js').read_bytes())
integrity = 'sha256-' + base64.b64encode(digest.digest()).decode()
script = (
    f'<script src="/ads-measurement.js?v={digest.hexdigest()[:12]}" '
    f'integrity="{integrity}" crossorigin="anonymous" defer></script>'
)

injected = 0
for page in sorted(root.rglob('*.html')):
    relative = page.relative_to(root)
    if set(relative.parts) & SKIP_DIRS:
        continue
    if page.name in {'404.html'} or page.name.startswith(('google', '__')):
        continue
    original = page.read_text()
    if '</head>' not in original:
        continue
    updated = re.sub(r'<script\b[^>]*\bsrc="/ads-measurement\.js(?:\?[^"]*)?"[^>]*></script>\n?', '', original)
    updated = updated.replace('</head>', script + '\n</head>', 1)
    if updated != original:
        page.write_text(updated)
    injected += 1

# Collect all active local script SRI hashes across the entire static release
# so vercel.json stays completely synchronized with zero stale hashes.
active_hashes = set()
for page in sorted(root.rglob('*.html')):
    relative = page.relative_to(root)
    if set(relative.parts) & SKIP_DIRS or page.name.startswith('__'):
        continue
    soup = BeautifulSoup(page.read_text(), 'html.parser')
    for tag in soup.select('script[src][integrity]'):
        active_hashes.update(tag['integrity'].split())
    for spec in soup.select('script[type="speculationrules"]'):
        spec_digest = hashlib.sha256((spec.string or '').encode('utf-8'))
        active_hashes.add('sha256-' + base64.b64encode(spec_digest.digest()).decode())
active_hashes.add(integrity)

config = root / 'vercel.json'
settings = json.loads(config.read_text())
google_tag = 'https://www.googletagmanager.com'
google_ads = 'https://www.googleadservices.com'
doubleclick_ads = 'https://googleads.g.doubleclick.net'
google = ('https://www.google.com', 'https://www.google.com.tr')
measurement = (
    google_tag, google_ads, doubleclick_ads,
    'https://pagead2.googlesyndication.com', *google,
)
for group in settings['headers']:
    for header in group['headers']:
        if header['key'] != 'Content-Security-Policy':
            continue
        directives = {}
        for directive in header['value'].split(';'):
            name, *sources = directive.strip().split()
            directives[name] = sources
        script_hosts = (google_tag, google_ads, doubleclick_ads, google[0])
        directives['script-src'] = [f"'{h}'" for h in sorted(active_hashes)] + list(script_hosts)
        for name, sources in {
            'img-src': measurement,
            'connect-src': (*measurement, 'https://ad.doubleclick.net'),
            'frame-src': (google_tag,),
        }.items():
            existing = [source for source in directives.get(name, []) if source != "'none'"]
            directives[name] = list(dict.fromkeys(existing + list(sources)))
        header['value'] = '; '.join(' '.join([name, *sources]) for name, sources in directives.items())
config.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + '\n')
print(f'Installed ads-measurement.js on {injected} HTML pages and sealed CSP ({len(active_hashes)} script hashes + Google Ads hosts).')
