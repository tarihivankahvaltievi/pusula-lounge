"""Run after the classic layouts, metadata and measurement scripts."""

import hashlib, json, re, sys
from pathlib import Path
from urllib.parse import quote
from html import escape
from datetime import date
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup, Comment
from opencc import OpenCC
from business_entity import WALKING_DIRECTIONS
from build_geo_seo_upgrade import KNOWS_LANGUAGE

root = Path(sys.argv[1]).resolve()
here = Path(__file__).parent
origin = "https://www.pusulalounge.com"
new = {
    "fr": ("Français", "fr_FR"),
    "id": ("Bahasa Indonesia", "id_ID"),
    "fil": ("Filipino", "fil_PH"),
    "zh-TW": ("繁體中文", "zh_TW"),
}
labels = {"ko": "한국어", "zh": "简体中文", **{k: v[0] for k, v in new.items()}}
translations = json.loads((here / "visitor_languages.json").read_text())
translations["Choose from ten language options on the menu page."] = translations[
    "Choose Turkish, English, Russian, Arabic, Korean or Chinese from the menu’s language selector."
]
cc = OpenCC("s2twp")


def taiwan(t):
    return (
        cc.convert(t)
        .replace("華夫餅", "鬆餅")
        .replace("奶酪", "起司")
        .replace("黃油", "奶油")
        .replace("視頻", "影片")
        .replace("消息", "訊息")
        .replace("選單", "菜單")
        .replace("土豆", "馬鈴薯")
        .replace("國家程式碼", "國際電話區碼")
        .replace("菜品", "餐點")
        .replace("土耳其奶油", "土耳其凝脂奶油")
        .replace("黃瓜", "小黃瓜")
        .replace("檢視", "查看")
        .replace("匹配的", "符合的")
        .replace("烙制", "烙製")
        .replace("歐芹", "巴西里")
    )


def path(l, p):
    return ("/" + l.lower() + "/" if l != "tr" else "/") + (
        "rezervasyon/" if l == "tr" and p == "reservation/" else p
    )


def file(url):
    return root / url.strip("/") / "index.html"


def save(url, html):
    f = file(url)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(html)


def js(x):
    return json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")


def walk(x, fn):
    if isinstance(x, dict):
        return {k: walk(v, fn) for k, v in x.items()}
    if isinstance(x, list):
        return [walk(v, fn) for v in x]
    return fn(x) if isinstance(x, str) else x


guides = {}
lines = (here / "visitor_guides.txt").read_text().splitlines()
for i in range(0, len(lines), 13):
    l, *nav = lines[i].split("|")
    guides[l] = [nav, lines[i + 1 : i + 7], lines[i + 7 : i + 13]]
guides["zh-TW"] = walk(guides["zh"], taiwan)
guides["zh-TW"][0][-1] = "塔克西姆餐飲指南"
slugs = ["blog/", "blog/van-breakfast/", "blog/istiklal-evening/"]
groups = {}


def alternates(group):
    return "".join(
        f'<link rel="alternate" hreflang="{k}" href="{origin}{v}">'
        for k, v in group.items()
    )


def translate_page(l, p):
    base = "zh" if l == "zh-TW" else "en"
    s = BeautifulSoup(file(path(base, p)).read_text(), "html.parser")

    def tr(t):
        if base == "zh":
            return taiwan(t)
        return translations[t][l] if t in translations else t

    def route(url):
        if url == origin + "/en/location/":
            return WALKING_DIRECTIONS
        if url.startswith(origin):
            return (
                origin + route(url[len(origin) :])
                if url[len(origin) :].startswith(("/en/", "/zh/"))
                else url
            )
        if url == "/en/location/":
            return WALKING_DIRECTIONS
        if url in [
            "/en/breakfast/",
            "/en/breakfast-guide/",
            "/en/blog/menemen-and-gozleme-taksim/",
        ]:
            return path(l, slugs[1])
        if "dinner-waffle-coffee-taksim" in url:
            return path(l, slugs[2])
        return url.replace("/" + base + "/", path(l, ""))

    s.html["lang"] = l
    for n in s.find_all(string=True):
        if (
            n.parent.name == "[document]"
            or n.parent.name in ["script", "style"]
            or isinstance(n, Comment)
            or n.find_parent("a", lang=True)
        ):
            continue
        if n.strip():
            n.replace_with(str(n).replace(n.strip(), tr(n.strip())))
    for tag in s.find_all():
        for key in [
            "aria-label",
            "alt",
            "title",
            "placeholder",
            "data-label",
            "data-alt",
            "data-caption",
            "content",
        ]:
            if tag.has_attr(key):
                tag[key] = tr(tag[key])
    for tag in s.select("a[href]:not([lang]),link[rel=canonical]"):
        tag["href"] = route(tag["href"])
    for tag in s.select('meta[property="og:url"],meta[name="twitter:url"]'):
        tag["content"] = origin + path(l, p)
    s.select_one('meta[property="og:locale"]')["content"] = new[l][1]
    for tag in s.select('meta[property="og:locale:alternate"]'):
        tag.decompose()
    for locale in [
        "tr_TR",
        "en_GB" if p == "reservation/" else "en_US",
        "ru_RU",
        "ar_AR",
        "ko_KR",
        "zh_CN",
        *[value[1] for value in new.values()],
    ]:
        if locale != new[l][1]:
            s.head.append(
                s.new_tag("meta", property="og:locale:alternate", content=locale)
            )
    if s.select_one('h1.hero-title[aria-label] .visually-hidden'):
        s.select_one('h1.hero-title .visually-hidden').string = s.h1['aria-label']
    for tag in s.select("a[hreflang]:not([lang])"):
        tag["hreflang"] = l
    for tag in s.select(".locale-picker summary"):
        tag.string = "繁中" if base == "zh" else l.upper()
    for tag in s.select(".locale-picker > div"):
        tag.append(s.new_tag("a", href=path(base, p), lang=base, dir="auto"))
        tag.contents[-1].string = "English" if base == "en" else "简体中文"
    for tag in s.select("a[lang][aria-current]"):
        del tag["aria-current"]
    for tag in s.select(f'.locale-picker a[lang="{l}"]'):
        tag.decompose()
    for tag in s.select(f'.site-languages a[lang="{l}"]'):
        tag["aria-current"] = "page"
    if l == "zh-TW" and not p:
        s.title.string = "Pusula Lounge 塔克西姆｜土耳其早餐與訂位"
        for t in s.select('meta[property="og:title"],meta[name="twitter:title"]'):
            t["content"] = s.title.string
    for tag in s.select("#reservation-copy"):
        copy = walk(json.loads(tag.string), tr)
        tag.string = js(copy)
        for a in s.select('a[href^="https://wa.me/"][href*="?text="]'):
            message = copy["intro"]
            if 'quick-wa-pill' in a.get('class', []):
                message += '\n' + a.get_text(strip=True)
                message += ''.join('\n' + copy[k] + ': …' for k in ('date','time','guests'))
            a["href"] = a["href"].split("?")[0] + "?text=" + quote(message)
    for tag in s.select('script[type="application/ld+json"]'):
        graph = json.loads(tag.string)
        for item in graph["@graph"]:
            if item["@type"] == "WebSite":
                item["inLanguage"] = list(group)[:-1]
                continue
            item.update(
                walk(
                    item,
                    lambda v: (
                        l if v == base else route(v) if v.startswith(origin) else tr(v)
                    ),
                )
            )
            if item["@type"] == "Restaurant":
                item["description"] = s.select_one("meta[name=description]")["content"]
                item["url"] = origin + "/"
                item["hasMenu"] = [
                    {
                        "@type": "Menu",
                        "@id": origin + path(k, "menu/") + "#menu",
                        "url": origin + path(k, "menu/"),
                        "inLanguage": k,
                    }
                    for k in list(group)[:-1]
                ]
                # Keep the restaurant identity consistent regardless of page language.
                item["knowsLanguage"] = KNOWS_LANGUAGE
            if item["@type"] == "FAQPage":
                questions = s.select(".faq-item, .reservation-faq details")
                assert len(questions) == len(item["mainEntity"])
                for question, node in zip(item["mainEntity"], questions):
                    question["name"] = node.summary.get_text(" ", strip=True)
                    question["acceptedAnswer"]["text"] = node.p.get_text(
                        " ", strip=True
                    )
            if item["@type"] == "WebPage":
                item["workTranslation"] = [
                    {"@id": origin + v + "#webpage"}
                    for k, v in group.items()
                    if k not in [l, "x-default"]
                ]
        tag.string = js(graph)
    return str(s).replace("viewbox=", "viewBox=")


# The home template inherits the Turkish journal. Build each footer from
# published routes in its language, including when rebuilding a translation.
home_guides = {
    "en": [("blog/", "Food & visit journal"), ("blog/what-is-van-breakfast/", "What is Van breakfast?"),
           ("blog/pusula-lounge-reviews-taksim/", "Guest reviews"), ("site-map/", "Site map")],
    "ru": [("breakfast/", "Ванский завтрак"), ("blog/turkish-breakfast-prices-taksim/", "Цены на завтраки"),
           ("blog/ordering-turkish-breakfast-phrases/", "Как заказать по-турецки"), ("location/", "Как добраться")],
    "ar": [("breakfast/", "فطور فان"), ("blog/turkish-breakfast-prices-taksim/", "أسعار الفطور"),
           ("blog/ordering-turkish-breakfast-phrases/", "كيف تطلب بالتركية"), ("location/", "طريقة الوصول")],
}
for locale, breakfast, evening in [
    ("ko", "반 지역식 아침 한상과 1인 접시 비교", "이스티클랄 거리의 저녁과 와플"),
    ("zh", "凡城双人早餐与单人餐盘对比", "独立大街附近的晚餐和华夫饼"),
    ("zh-TW", "凡城雙人早餐與單人餐盤比較", "獨立大街附近的晚餐和鬆餅"),
    ("fr", "Petit-déjeuner de Van", "Dîner et gaufre près d’İstiklal"),
    ("id", "Sarapan khas Van", "Makan malam dan wafel di dekat İstiklal"),
    ("fil", "Almusal ng Van", "Hapunan at waffle malapit sa İstiklal"),
]:
    home_guides[locale] = list(zip(slugs, [guides[locale][0][-1], breakfast, evening]))


def local_home_guides(html, locale):
    entries = home_guides[locale]
    if locale in ("ko", "zh", "zh-TW"):
        # These homes already have a separate guide index link.
        if 'class="visitor-guide"' in html:
            entries = entries[1:]
        html = re.sub(
            r'(<a class="sofra-secondary-link" href=")[^"]+(">)',
            lambda m: m[1] + path(locale, slugs[1]) + m[2], html, count=1,
        )
    links = ' · '.join(f'<a href="{path(locale, slug)}">{escape(label)}</a>'
                       for slug, label in entries)
    html, count = re.subn(r'<p class="business-source">.*?</p>',
                          lambda _: f'<p class="business-source">{links}</p>', html, flags=re.S)
    assert count == 1, (locale, count)
    return html


def add_links(html, l, p):
    # Preserve existing HTML formatting and tracking code.
    if 'hreflang="zh-TW"' not in html:
        html = html.replace(
            "</head>", alternates({k: group[k] for k in new}) + "</head>"
        )

        def links(m):
            text = m[0].replace(">中文<", ">简体中文<")
            picker = "hreflang=" not in text
            for k, (name, locale) in new.items():
                if picker and k == l:
                    continue
                active = ' aria-current="page"' if k == l else ""
                text += f'<a href="{group[k]}" lang="{k}" hreflang="{k}" dir="auto"{active}>{name}</a>'
            return text

        html = re.sub(r'<a [^>]*lang="zh"[^>]*>中文</a>', links, html)
        # Chinese pages omit their own language in the compact picker.
        if l == "zh":
            html = re.sub(
                r'<a [^>]*lang="ko"[^>]*>한국어</a>(?=</div></details>)', links, html
            )
    updates = {
        "en": (
            "Choose Turkish, English, Russian, Arabic, Korean or Chinese from the menu’s language selector.",
            "Choose from ten language options on the menu page.",
        ),
        "ko": (
            "터키어, 영어, 러시아어, 아랍어, 한국어, 중국어로 메뉴를 볼 수 있습니다.",
            "메뉴에서 한국어를 포함한 10가지 언어 옵션 중 하나를 선택하세요.",
        ),
        "zh": (
            "可选择土耳其语、英语、俄语、阿拉伯语、韩语或中文。",
            "菜单提供十种语言选项，包括简体中文和繁体中文。",
        ),
        "ru": (
            "На турецком, английском, русском, арабском, корейском и китайском.",
            "В меню можно выбрать один из десяти языковых вариантов, включая русский.",
        ),
        "ar": (
            "بالتركية والإنجليزية والروسية والعربية والكورية والصينية.",
            "يمكنك الاختيار من بين عشرة خيارات للغة، منها العربية.",
        ),
    }
    if l in updates:
        html = html.replace(*updates[l])
    if l in labels:
        nav, morning, night = guides[l]
        html = re.sub(
            r'<a [^>]*class="sofra-secondary-link"[^>]*href="[^"]*dinner-waffle-coffee-taksim/".*?</a>',
            lambda m: f'<a class="sofra-secondary-link" href="{path(l,slugs[2])}">{nav[-1]}</a>',
            html,
        )
        if (
            'class="visitor-guide"' not in html
            and "blog/van-breakfast/" not in html
            and p != "reservation/"
        ):

            html = re.sub(
                r'<nav [^>]*class="site-languages"[^>]*>',
                lambda m: f'<a class="visitor-guide" href="{path(l,slugs[1])}">{nav[-1]}</a>'
                + m[0],
                html,
            )
        if l in ["zh", "ko", "zh-TW"] and not p:
            html = re.sub(
                r'(<a class="visitor-guide" href=")[^"]+(">)',
                lambda m: m[1] + path(l, slugs[0]) + m[2],
                html,
            )
        html = html.replace(
            'href="/en/location/"', f'href="{escape(WALKING_DIRECTIONS)}"'
        )
    return html


for p in ("", "menu/", "reservation/"):
    group = {l: path(l, p) for l in ["tr", "en", "ru", "ar", *labels]}
    group["x-default"] = group["en"]
    for l, url in list(group.items())[:-1]:
        html = translate_page(l, p) if l in new else file(url).read_text()
        html = add_links(html, l, p)
        save(url, local_home_guides(html, l) if not p and l in home_guides else html)
        groups[url] = group

vg_version = hashlib.sha256((root / "visitor-guides.css").read_bytes()).hexdigest()[:12]
vg_href = f"/visitor-guides.css?v={vg_version}"

for url in groups:
    html = file(url).read_text()
    if "/visitor-guides.css" not in html:
        save(
            url,
            html.replace(
                "</head>", f'<link rel="stylesheet" href="{vg_href}"></head>'
            ),
        )
    else:
        updated = re.sub(
            r'href="/visitor-guides\.css(?:\?v=[0-9a-f]+)?"',
            f'href="{vg_href}"',
            html,
        )
        if updated != html:
            save(url, updated)

home_document = BeautifulSoup(file("/").read_text(), "html.parser")
tracking = "".join(
    str(t)
    for t in home_document.select(
        'script[src^="/seo-events.js"],script[src^="/ads-measurement.js"]'
    )
)
for i, slug in enumerate(slugs):
    group = {l: path(l, slug) for l in labels}
    for l, url in group.items():
        nav, a, b = guides[l]
        home, menu, book, directions, index = nav

        def link(p, text):
            return f'<a href="{path(l,p)}">{text}</a>'

        title, desc = (index, a[0] + " · " + b[0]) if not i else guides[l][i][:2]
        locale, morning_alt, evening_alt = {
            "ko": ("ko_KR", "푸술라 라운지의 체크무늬 식탁보 위에 차린 터키식 아침 식사", "꽃으로 장식된 푸술라 라운지 테라스"),
            "fr": ("fr_FR", "Petit-déjeuner de Van sur une nappe à carreaux chez Pusula Lounge", "La terrasse fleurie du Pusula Lounge à Taksim"),
            "id": ("id_ID", "Sarapan Van di atas taplak kotak-kotak di Pusula Lounge", "Teras Pusula Lounge yang dihiasi bunga di Taksim"),
            "fil": ("fil_PH", "Almusal ng Van sa mesang may mantel na kuwadrado sa Pusula Lounge", "Terasang puno ng bulaklak sa Pusula Lounge sa Taksim"),
            "zh": ("zh_CN", "Pusula Lounge 格子桌布上的凡城早餐", "塔克西姆 Pusula Lounge 鲜花环绕的露台"),
            "zh-TW": ("zh_TW", "Pusula Lounge 格子桌布上的凡城早餐", "塔克西姆 Pusula Lounge 鮮花環繞的露臺"),
        }[l]
        alt = evening_alt if i == 2 else morning_alt
        photo = (
            "/assets/gallery/"
            + ("renkli-kose" if i == 2 else "kahvalti-sofrasi")
            + "-1200.webp"
        )
        schema = {
            "@context": "https://schema.org",
            "@type": "BlogPosting" if i else "CollectionPage",
            "inLanguage": l,
            "url": origin + url,
            "name": title,
            "description": desc,
            "image": origin + photo,
            "about": {
                "@id": origin + "/#restaurant",
                "@type": "Restaurant",
                "name": "Pusula Lounge",
                "url": origin + "/",
                "telephone": "+905078162994",
                "address": "Sinek Çıkmazı No:3, Beyoğlu, İstanbul, TR",
            },
        }
        if i:
            _, _, h, p, j, q = guides[l][i]
            schema.update(
                headline=title,
                abstract=desc,
                articleBody="\n".join(guides[l][i][1:]),
                author={
                    "@type": "Organization",
                    "name": "Pusula Lounge",
                    "url": origin + "/",
                },
                mainEntityOfPage=origin + url,
                datePublished="2026-12-20",
                articleSection=index,
                speakable={"@type":"SpeakableSpecification","cssSelector":["h1","article .lead"]},
            )
            body = f'<article><p class="lead">{escape(desc)}</p><img src="{photo}" alt="{escape(alt)}" width="1200" height="800" fetchpriority="high" decoding="async"><h2>{h}</h2><p>{p}</p><h2>{j}</h2><p>{q}</p><time datetime="2026-12-20">20.12.2026</time></article>'
            related = link(slugs[3 - i], guides[l][3 - i][0])
        else:
            body = "".join(
                f'<section><a href="{path(l,slugs[n])}"><img src="/assets/gallery/{pic}-1200.webp" alt="{escape(morning_alt if n==1 else evening_alt)}" width="1200" height="800" {hint}decoding="async"><h2>{article[0]}</h2></a><p>{article[1]}</p></section>'
                for n, article, pic, hint in [
                    (1, a, "kahvalti-sofrasi", 'fetchpriority="high" '),
                    (2, b, "renkli-kose", 'loading="lazy" '),
                ]
            )
            related = ""
        wa_msg = quote("Hello Pusula Lounge, I would like to reserve a table in Taksim.")
        wa_link = f'<a class="guide-wa" href="https://wa.me/905078162994?text={wa_msg}" target="_blank" rel="noopener">WhatsApp</a>'
        switch = "".join(
            f'<a href="{u}" lang="{k}" hreflang="{k}"' + (' aria-current="page"' if k==l else '') + f'>{labels[k]}</a>'
            for k, u in group.items()
        )
        save(
            url,
            f"""<!doctype html>
<html lang="{l}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Pusula Lounge</title><meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{origin}{url}">{alternates(group)}
<meta property="og:type" content="{'article' if i else 'website'}"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta property="og:url" content="{origin}{url}"><meta property="og:image" content="{origin}{photo}">
<meta property="og:site_name" content="Pusula Lounge"><meta property="og:locale" content="{locale}">
<meta property="og:image:type" content="image/webp"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="800"><meta property="og:image:alt" content="{escape(alt)}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{escape(title)}"><meta name="twitter:description" content="{escape(desc)}"><meta name="twitter:image" content="{origin}{photo}"><meta name="twitter:image:alt" content="{escape(alt)}">
<link rel="stylesheet" href="{vg_href}"><script type="application/ld+json">{js(schema)}</script>
{tracking}</head>
<body class="guide"><header><nav><strong>{link('','Pusula Lounge')}</strong>{link('',home)}{link('menu/',menu)}{link('reservation/',book)}</nav></header>
<main><nav class="seo-breadcrumb">{link('',home)} / {link(slugs[0],index)+' / ' if i else ''}<span aria-current="page">{escape(title)}</span></nav><h1>{escape(title)}</h1>{body}
<nav>{link('reservation/'+('?visit=breakfast' if i==1 else '?visit=dinner' if i==2 else ''),book)}{wa_link}{link('menu/',menu)}<a href="{escape(WALKING_DIRECTIONS)}">{directions}</a></nav>{related}</main>
<footer>Pusula Lounge · Sinek Çıkmazı No:3, Beyoğlu, İstanbul · <a href="tel:+905078162994">+90 507 816 29 94</a><nav class="site-languages">{switch}</nav></footer></body></html>
""",
        )
        groups[url] = group

ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
xhtml = "{http://www.w3.org/1999/xhtml}"
for prefix, uri in [
    ("", ns[1:-1]),
    ("xhtml", xhtml[1:-1]),
    ("image", "http://www.google.com/schemas/sitemap-image/1.1"),
]:
    ET.register_namespace(prefix, uri)
tree = ET.parse(root / "sitemap.xml")
urls = {u.findtext(ns + "loc"): u for u in tree.getroot()}
for url, group in groups.items():
    u = urls.get(origin + url)
    if u is None:
        u = ET.SubElement(tree.getroot(), ns + "url")
        ET.SubElement(u, ns + "loc").text = origin + url
        ET.SubElement(u, ns + "lastmod").text = date.today().isoformat()
    existing = {a.get("hreflang") for a in u.findall(xhtml + "link")}
    for k, v in group.items():
        if k not in existing:
            ET.SubElement(
                u, xhtml + "link", rel="alternate", hreflang=k, href=origin + v
            )
ET.indent(tree, space="  ")
tree.write(root / "sitemap.xml", encoding="unicode", xml_declaration=True)
for name in ("llms.txt", "llms-full.txt"):
    f = root / name
    marker = "## Localized visitor guides"
    content = f.read_text().split(marker)[0].rstrip() + "\n\n" + marker + "\n"
    for l in labels:
        nav, a, b = guides[l]
        content += "\n### " + labels[l] + "\n"
        for p, title in [
            ("", "Pusula Lounge"),
            ("menu/", nav[1]),
            ("reservation/", nav[2]),
            (slugs[0], nav[-1]),
            (slugs[1], a[0]),
            (slugs[2], b[0]),
        ]:
            content += f"- [{title}]({origin}{path(l,p)})\n"
    f.write_text(content)
