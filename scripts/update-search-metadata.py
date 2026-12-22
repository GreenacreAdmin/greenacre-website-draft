#!/usr/bin/env python3
"""Regenerate search metadata. --launch prepares the custom-domain cutover; no network or git writes."""
from pathlib import Path
from urllib.parse import urlsplit
import argparse, html, json, re, sys

sys.path.insert(0,str(Path(__file__).resolve().parent/'translations'))
from languages import LANGUAGES, TRANSLATED, is_translated_page

ROOT=Path(__file__).resolve().parents[1]
DRAFT='https://greenacreadmin.github.io/greenacre-website-draft/'
LIVE='https://www.greenacre.ac.th/'

SHARE_IMAGE='assets/images/optimized/home-hero-seedlings-v3-colour-v1.jpg'

def sharing(source, base, canonical, home=False, locale='en_GB'):
    """Social preview tags from the page's own title and description; school details on the homepage only."""
    title=re.search(r'<title>(.*?)</title>',source,re.S)
    desc=re.search(r'<meta name="description" content="([^"]*)"',source)
    title=html.unescape(title.group(1).strip()) if title else 'Greenacre International School'
    desc=html.unescape(desc.group(1)) if desc else ''
    tags=[('property','og:type','website'),('property','og:site_name','Greenacre International School'),
          ('property','og:title',title),('property','og:description',desc),('property','og:url',canonical),
          ('property','og:image',base+SHARE_IMAGE),('property','og:locale',locale),('name','twitter:card','summary_large_image')]
    out=''.join(f'<meta {kind}="{key}" content="{html.escape(value)}">\n' for kind,key,value in tags if value)
    if home:
        school={'@context':'https://schema.org','@type':'School','name':'Greenacre International School','url':base,
                'logo':base+'assets/images/greenacre-logo.png','image':base+SHARE_IMAGE,'description':desc,
                'telephone':'+66 77 430 729','email':'contact@greenacre.ac.th',
                'address':{'@type':'PostalAddress','streetAddress':'108 Moo 2, Na Mueang','addressLocality':'Koh Samui',
                           'addressRegion':'Surat Thani','postalCode':'84140','addressCountry':'TH'},
                'sameAs':['https://www.facebook.com/samuigreenacreschool/']}
        out+='<script type="application/ld+json" id="school-data">'+json.dumps(school,ensure_ascii=False).replace('</','<\\/')+'</script>\n'
    return out

def outputs(base, launch=False):
    if not base.endswith('/'):
        raise ValueError('Base URL must end in /')
    aliases=json.loads((ROOT/'scripts/legacy-routes.json').read_text())
    urls=[]; result={}
    for page in sorted(ROOT.rglob('index.html')):
        if '.git' in page.parts: continue
        path=page.parent.relative_to(ROOT).as_posix()
        path='' if path=='.' else path
        source=page.read_text()
        hidden=path in {'parent-information/secondary-parent-information','academics/secondary-information','academics/secondary-start-of-year'}
        target=aliases.get(path,path+'/') if path else ''
        canonical=base+target.split('#')[0]
        source=re.sub(r'<link\b(?=[^>]*rel=[\"\']canonical[\"\'])[^>]*>\s*','',source,flags=re.I)
        source=re.sub(r'<meta (?:property="og:|name="twitter:)[^>]*>\s*','',source)
        source=re.sub(r'<script type="application/ld\+json" id="school-data">.*?</script>\s*','',source,flags=re.S)
        source=re.sub(r'<link rel="alternate" hreflang=[^>]*>\s*','',source)
        # Language versions (th/, ru/ ...): which English page they translate, and its other versions.
        code=path.split('/')[0] if path.split('/')[0] in TRANSLATED else 'en'
        english=path.split('/',1)[1] if code!='en' and '/' in path else ('' if code!='en' else path)
        if not hidden:
            source=source.replace('</head>',f'<link rel="canonical" href="{html.escape(canonical)}">\n</head>')
        if not hidden and path not in aliases and is_translated_page(english):
            versions=[('en',english)]+[(c,c+('/'+english if english else '')) for c in TRANSLATED]
            links=''.join(f'<link rel="alternate" hreflang="{c}" href="{html.escape(base+(p+"/" if p else ""))}">\n' for c,p in versions)
            links+=f'<link rel="alternate" hreflang="x-default" href="{html.escape(base+(english+"/" if english else ""))}">\n'
            source=source.replace('</head>',links+'</head>')
        if not hidden and path not in aliases:
            source=source.replace('</head>',sharing(source,base,canonical,home=not path,locale=LANGUAGES[code]['locale'])+'</head>')
        if not hidden and path not in aliases:
            urls.append(canonical)
        result[page]=source
    result[ROOT/'sitemap.xml']='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{html.escape(url)}</loc></url>\n' for url in sorted(set(urls)))+'</urlset>\n'
    # Do not disallow the URL-only page: crawlers must read its noindex directive.
    result[ROOT/'robots.txt']='User-agent: *\nAllow: /\n\nSitemap: '+base+'sitemap.xml\n'
    result[ROOT/'404.html']=(ROOT/'scripts/404-template.html').read_text().replace('@@BASE@@',base)
    if launch:result[ROOT/'CNAME']=urlsplit(base).hostname+'\n'
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launch',action='store_true',help='Use www.greenacre.ac.th and create CNAME only for the planned cutover')
    parser.add_argument('--check',action='store_true',help='Read-only comparison against generated files')
    args=parser.parse_args()
    launched=(ROOT/'CNAME').exists()
    expected=outputs(LIVE if args.launch or launched else DRAFT,args.launch or launched)
    changed=[]
    for p,text in expected.items():
        if not p.exists() or p.read_text()!=text:
            changed.append(str(p.relative_to(ROOT)))
            if not args.check:p.write_text(text)
    if args.check and changed:
        print('Metadata needs updating: '+', '.join(changed));raise SystemExit(1)
    print('Search metadata verified.' if args.check else 'Updated: '+', '.join(changed))
