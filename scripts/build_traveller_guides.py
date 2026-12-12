"""Run from the production checkout after refreshing the breakfast templates."""
from pathlib import Path
from bs4 import BeautifulSoup as B
from html import escape
import re,json,copy
base='https://www.pusulalounge.com'
date='2026-12-12'
data={}
for block in Path('scripts/traveller_guides.txt').read_text().split('@')[1:]:
    key,*lines=block.strip().splitlines()
    lang,slug=key.split()
    # Four headings with one or two paragraphs each.
    for pos in ([9] if slug.startswith('sultanahmet') else [8,5]):
        lines[pos-1]+='</p><p>'+lines.pop(pos)
    assert len(lines)==11
    data.setdefault(lang,{})[slug]=lines
def route(l,k):return f'/{l}/blog/{k}/'
def save(p,s):
    f=Path(p.strip('/'))/'index.html'
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_text(str(s))
def load(p):return B((Path(p.strip('/'))/'index.html').read_text(),'html.parser')
def fragment(html):return B(html,'html.parser')
def dump(graph):return json.dumps(graph,ensure_ascii=False).replace('</','<\\/')
def links(l,skip=None):
    return '<section class="visit-section" id="traveller-guides"><h2>'+labels[l][0]+'</h2><ul>'+''.join(f'<li><a href="{route(l,k)}">{v[0]}</a></li>' for k,v in data[l].items() if k!=skip)+'</ul></section>'
labels={
'en':['Breakfast guides for visitors','Breakfast menu and prices','Breakfast daily from 08:00 to 17:00, Istanbul time. Check current prices and extras before ordering. Send your request in WhatsApp and wait for confirmation.','Official line maps','Breakfast in Taksim'],
'ar':['أدلة الفطور لزوّار إسطنبول','قائمة الفطور والأسعار','يُقدّم الفطور يومياً من 08:00 إلى 17:00 بتوقيت إسطنبول. تأكد من الأسعار والإضافات قبل الطلب. أرسل طلبك عبر واتساب وانتظر التأكيد.','خرائط الخطوط الرسمية','الفطور في تقسيم'],
'ru':['Путеводители по завтракам в Стамбуле','Меню завтраков и цены','Завтраки ежедневно с 08:00 до 17:00 по стамбульскому времени. Уточните цены и доплаты перед заказом. Отправьте запрос в WhatsApp и дождитесь подтверждения.','Официальные схемы линий','Завтрак в Таксиме']}
photos=['kahvalti-detay','cicekli-mekan','paylasilan-kahvalti']
address='Katip Mustafa Çelebi Mahallesi, Küçük Parmak Kapı Sokak, Sinek Çıkmazı No:3, Beyoğlu, İstanbul'
xml=Path('sitemap.xml').read_text()
newxml=''
for l,articles in data.items():
    hub=f'/{l}/breakfast/'
    template=load(hub)
    for i,(key,(title,desc,intro,*body)) in enumerate(articles.items()):
        path=route(l,key)
        url=base+path
        s=copy.deepcopy(template)
        s.title.string=title+' | Pusula Lounge'
        s.select_one('link[rel=canonical]')['href']=url
        for tag in s.select('link[hreflang],meta[property="og:locale:alternate"]'):tag.decompose()
        alts={lang:base+route(lang,key) for lang in data}
        alts['x-default']=alts['en']
        newxml+=f'  <url>\n    <loc>{url}</loc>\n    <lastmod>{date}</lastmod>\n'
        for lang,href in alts.items():
            s.head.append(s.new_tag('link',rel='alternate',hreflang=lang,href=href))
            newxml+=f'    <xhtml:link rel="alternate" hreflang="{lang}" href="{href}" />\n'
        newxml+='  </url>\n'
        for m in s.select('meta'):
            name=m.get('property',m.get('name',''))
            if name in ['twitter:title','og:title']:m['content']=s.title.string
            if name in ['twitter:description','og:description','description']:m['content']=desc
            if name=='og:type':m['content']='article'
            if name=='og:url':m['content']=url
        for a in s.select('footer a'):
            for lang in data:
                if a.get('href')==f'/{lang}/breakfast/':a['href']=route(lang,key)
        nav=s.select_one('.seo-breadcrumb')
        nav.find_all('li')[-1].replace_with(fragment(f'<li><a href="{hub}">{labels[l][4]}</a></li><li aria-current="page">{title}</li>'))
        actions=s.select_one('.visit-actions')
        actions.select('a')[1]['href']=f'/{l}/menu/'
        actions.select('a')[1].string=labels[l][1]
        img=f'/assets/gallery/{photos[i]}'
        hero=f'<figure class="ad-hero-media"><img src="{img}-1200.webp" srcset="{img}-600.webp 600w, {img}-1200.webp 1200w" sizes="(max-width:768px) 95vw,460px" width="1200" height="800" alt="Pusula Lounge · Beyoğlu" fetchpriority="high"></figure>'
        html=f'<article><div class="visit-intro"><h1>{title}</h1>{hero}<small>Pusula Lounge · <time datetime="{date}">12.12.2026</time></small><p>{intro}</p>{actions}</div>'
        for j in range(0,len(body),2):
            html+=f'<section class="visit-section"><h2>{body[j]}</h2><p>{body[j+1]}</p></section>'
        if i==1:
            html+=f'<p>{labels[l][3]} · '+ ' · '.join(f'<a href="https://www.metro.istanbul/en/Hatlarimiz/HatDetay?hat={line}">Metro İstanbul {line}</a>' for line in ['T1','F1'])+'</p>'
        html+=f'<section class="visit-section"><h2>Pusula Lounge · Beyoğlu</h2><p dir="ltr">{address}</p><p>{labels[l][2]}</p>{actions}</section></article>'+links(l,key)
        s.main.clear()
        s.main.append(nav)
        s.main.append(fragment(html))
        ld=s.select_one('script[type="application/ld+json"]')
        graph=json.loads(ld.string)['@graph'][:2]
        graph.extend([{'@type':'BlogPosting','@id':url+'#article','url':url,'headline':title,'description':desc,'datePublished':date,'dateModified':date,'inLanguage':l,'image':base+img+'-1200.webp','author':{'@id':base+'/#restaurant'},'publisher':{'@id':base+'/#restaurant'},'about':{'@id':base+'/#restaurant'},'mainEntityOfPage':url},
                      {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':j+1,'name':n,'item':base+u} for j,(n,u) in enumerate([('Pusula Lounge',f'/{l}/'),(labels[l][4],hub),(title,path)])]}])
        ld.string=dump({'@context':'https://schema.org','@graph':graph})
        save(path,s)
        xml=re.sub(r'  <url>\s*<loc>'+re.escape(url)+r'</loc>.*?</url>\n','',xml,flags=re.S)
    for target in [hub]+(['/en/site-map/'] if l=='en' else []):
        f=Path(target.strip('/'))/'index.html'
        raw=re.sub(r'<section class="visit-section" id="traveller-guides">.*?</section>','',f.read_text())
        f.write_text(raw.replace('</main>',links(l)+'</main>',1))
        xml=re.sub('(<loc>'+re.escape(base+target)+r'</loc>\s*<lastmod>)[^<]+',r'\g<1>'+date,xml)
idx=load('/en/blog/')
ld=idx.select_one('script[type="application/ld+json"]')
g=json.loads(ld.string)
posts=next(x for x in g['@graph'] if x['@type']=='Blog')['blogPost']
for i,(k,v) in enumerate(data['en'].items()):
    u=route('en',k)
    if idx.select_one(f'.journal-entry a[href="{u}"]'):continue
    card=copy.deepcopy(idx.select('.journal-entry')[1])
    card['class']=['journal-entry']
    card['data-category']='city' if i==1 else 'breakfast'
    card.select_one('.entry-category').string='Beyoğlu & the city' if i==1 else 'Breakfast & the table'
    for a in card.select('a'):a['href']=u
    card.h2.a.string=v[0]
    card.select_one('.entry-description').string=v[1]
    card.select_one('.entry-image').clear()
    card.select_one('.entry-image').append(fragment(f'<img loading="lazy" src="/assets/gallery/{photos[i]}-600.webp" width="600" height="400" alt="">'))
    idx.select_one('.blog-entries').append(card)
    posts.append({'@id':base+u+'#article'})
idx.select_one('[data-filter-count]').string=f"{len(idx.select('.journal-entry'))} stories"
ld.string=dump(g)
save('/en/blog/',idx)
xml=re.sub('(<loc>'+re.escape(base+'/en/blog/')+r'</loc>\s*<lastmod>)[^<]+',r'\g<1>'+date,xml)
Path('sitemap.xml').write_text(xml.replace('</urlset>',newxml+'</urlset>'))
for name in ['llms.txt','llms-full.txt']:
    f=Path(name)
    marker='\n## Traveller guides · December 2026\n'
    f.write_text(f.read_text().split(marker)[0].rstrip()+'\n'+marker+'\n'+''.join(f'- [{v[0]}]({base}{route(l,k)})\n' for l,d in data.items() for k,v in d.items()))
config=Path('vercel.json')
settings=json.loads(config.read_text())
for lang,items in data.items():
    for k in items:
        dst=route(lang,k)
        rule={'source':dst+'index.html','destination':dst,'permanent':True}
        if rule not in settings['redirects']:settings['redirects'].insert(0,rule)
config.write_text(json.dumps(settings,ensure_ascii=False,indent=2)+'\n')
