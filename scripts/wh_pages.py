#!/usr/bin/env python3
"""Wallpaper House collection pages for search and Google Images.

python3 scripts/wh_pages.py [--catalog URL|FILE] [--texts DIR] [--cache DIR]

Reads the live catalog and one text file per page, writes:
  wallpaper-house/index.html                 product page with every chapter and collection
  wallpapers/<slug>/index.html               one page per text file (collection pages)
  wallpapers/<slug>/img/<name>.webp          600 px previews
  wallpapers/<slug>/full/<name>.jpg          native iPhone size for the two images marked free
  wallpapers/<slug>/og.jpg                   1200 x 630 share image
  wallpapers/index.html                      redirect to the product page
  wallpaper-house/img/<collection>.webp      thumbnails for sibling collections without a page
  sitemap.xml (with image entries), robots.txt (created if absent, Sitemap line ensured)

Texts: scripts/wh_seo_texts/<slug>.json. h1, title and description are Fable's words verbatim;
the description is shown one sentence per line without the final period (studio text rules).

macOS only for images: HEIC is decoded with sips. Needs Pillow.
"""
import argparse
import hashlib
import html
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://zhorzhua.studio'
R2 = 'https://wallpapers.zhorzhua.studio/'
APP_ID = '6812766610'
CATALOG = R2 + 'catalog-v3.json'
PREVIEW_W = 600
STATIC_PAGES = ['/', '/quiet/', '/oriel/', '/until/', '/finance-three/', '/wallpaper-house/press/', '/support/', '/privacy/']
STUDIO = {'@type': 'Organization', '@id': SITE + '/#studio', 'name': 'Zhorzhua Studio', 'url': SITE + '/'}

XMP = '''<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/"
 xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/" xmlns:xmpRights="http://ns.adobe.com/xap/1.0/rights/">
<dc:creator><rdf:Seq><rdf:li>Zhorzhua Studio</rdf:li></rdf:Seq></dc:creator>
<dc:rights><rdf:Alt><rdf:li xml:lang="x-default">(c) Zhorzhua Studio, Wallpaper House</rdf:li></rdf:Alt></dc:rights>
<dc:description><rdf:Alt><rdf:li xml:lang="x-default">{alt}</rdf:li></rdf:Alt></dc:description>
<photoshop:Credit>Zhorzhua Studio</photoshop:Credit>
<xmpRights:WebStatement>{page}</xmpRights:WebStatement>
<Iptc4xmpExt:DigitalSourceType>http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia</Iptc4xmpExt:DigitalSourceType>
</rdf:Description></rdf:RDF></x:xmpmeta>
<?xpacket end="w"?>'''


def esc(s):
    return html.escape(s, quote=True)


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'zhorzhua-site-builder/1', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def store_url(ct):
    return f'https://apps.apple.com/app/apple-store/id{APP_ID}?pt=129263206&ct={ct}&mt=8'


# ---------------------------------------------------------------- images

class Images:
    def __init__(self, catalog, cache):
        self.media = catalog['media']
        self.cache = cache
        cache.mkdir(parents=True, exist_ok=True)

    def decoded(self, wid, kind):
        """HEIC from R2, decoded once to PNG in the cache (keyed by the asset hash)."""
        asset = self.media[wid]['remote'][kind]
        png = self.cache / (asset['sha256'] + '.png')
        if not png.exists():
            heic = self.cache / (asset['sha256'] + '.heic')
            if not heic.exists():
                data = fetch(R2 + asset['path'])
                if hashlib.sha256(data).hexdigest() != asset['sha256']:
                    raise SystemExit('hash mismatch for ' + wid)
                heic.write_bytes(data)
            subprocess.run(['sips', '-s', 'format', 'png', str(heic), '--out', str(png)], check=True, capture_output=True)
        return png

    @staticmethod
    def _xmp(alt, page):
        return XMP.format(alt=esc(alt), page=esc(page)).encode()

    def preview(self, wid, out, alt, page):
        if out.exists():
            return Image.open(out).size
        im = Image.open(self.decoded(wid, 'thumbnail'))
        icc = im.info.get('icc_profile')
        im = im.convert('RGB')
        h = round(im.height * PREVIEW_W / im.width)
        im = im.resize((PREVIEW_W, h), Image.LANCZOS)
        out.parent.mkdir(parents=True, exist_ok=True)
        im.save(out, 'WEBP', quality=74, method=6, icc_profile=icc, xmp=self._xmp(alt, page))
        return im.size

    def full(self, wid, out, alt, page):
        if out.exists():
            return Image.open(out).size
        im = Image.open(self.decoded(wid, 'full'))
        icc = im.info.get('icc_profile')
        im = im.convert('RGB')
        out.parent.mkdir(parents=True, exist_ok=True)
        im.save(out, 'JPEG', quality=90, optimize=True, progressive=True, icc_profile=icc, xmp=self._xmp(alt, page))
        return im.size


def og_image(tiles, out):
    """1200 x 630: up to four portrait previews on black."""
    W, H, th, gap = 1200, 630, 560, 24
    tw = round(th * 600 / 1304)
    tiles = tiles[:4]
    canvas = Image.new('RGB', (W, H), 'black')
    x = (W - (len(tiles) * tw + (len(tiles) - 1) * gap)) // 2
    for t in tiles:
        im = Image.open(t).convert('RGB').resize((tw, th), Image.LANCZOS)
        canvas.paste(im, (x, (H - th) // 2))
        x += tw + gap
    canvas.save(out, 'JPEG', quality=84, optimize=True, progressive=True)


# ---------------------------------------------------------------- texts

def lines(text):
    """Fable writes sentences with periods; on the site each sentence is its own line, no period."""
    return [x.strip().rstrip('.') for x in re.split(r'(?<=[.!?])\s+', text.strip()) if x.strip()]


def load_specs(texts_dir):
    specs = []
    for f in sorted(texts_dir.glob('*.json')):
        if f.name.startswith('_'):
            continue
        spec = json.loads(f.read_text())
        spec['_lines'] = lines(spec['description'])
        specs.append(spec)
    specs.sort(key=lambda s: (s.get('order', 999), s['slug']))
    return specs


def collections(catalog):
    """collection id -> (chapter, collection)"""
    return {c['id']: (ch, c) for ch in catalog['chapters'] for c in ch['collections']}


# ---------------------------------------------------------------- html

CSS = '''
:root{--bg:#000;--ink:#ece5d8;--dim:#a49a89;--line:rgba(236,229,216,.14);--lamp:255,176,99}
*{margin:0;padding:0;box-sizing:border-box}
html{-webkit-text-size-adjust:100%;background:var(--bg)}
body{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg);min-height:100vh;line-height:1.5;overflow-x:clip}
.page{max-width:980px;margin:0 auto;padding:0 22px}
.narrow{max-width:640px}
header{padding:clamp(48px,10vh,96px) 0 clamp(28px,5vh,44px)}
.crumbs{display:flex;align-items:center;gap:10px;font-size:.9rem;color:var(--dim)}
.crumbs a{color:var(--dim);text-decoration:none}
.crumbs a:hover{color:var(--ink)}
.crumbs img{width:28px;height:28px;border-radius:24%;display:block}
h1{margin-top:20px;font-size:clamp(2rem,6.4vw,3.1rem);font-weight:250;letter-spacing:-.02em;line-height:1.12;text-shadow:0 -1px 0 rgba(0,0,0,.6),0 1px 0 rgba(255,255,255,.06)}
.sub{margin-top:8px;color:var(--dim);font-size:1rem}
.intro{margin-top:20px;color:var(--dim);font-size:1.02rem;max-width:56ch}
.intro p + p{margin-top:.5em}
.store{display:inline-block;margin-top:26px;padding:12px 20px;border-radius:14px;background:var(--ink);color:#000;font-weight:600;font-size:1rem;text-decoration:none}
.store:focus-visible,a:focus-visible{outline:2px solid var(--ink);outline-offset:3px}
.note{margin-top:10px;color:var(--dim);font-size:.85rem}
.label{font-variant-caps:all-small-caps;letter-spacing:.22em;font-size:.85rem;font-weight:400;color:var(--dim);display:flex;align-items:center;gap:14px;margin:44px 0 22px}
.label::after{content:"";flex:1;height:1px;background:var(--line)}
.glass{position:relative;border-radius:22px;overflow:hidden;isolation:isolate;
  background:radial-gradient(ellipse 80% 70% at 50% 45%,rgba(var(--lamp),.07),transparent 75%),linear-gradient(115deg,rgba(255,255,255,.055),transparent 38%),linear-gradient(rgba(255,255,255,.065),rgba(255,255,255,.028));
  border:1px solid rgba(255,255,255,.12);border-top-color:rgba(255,255,255,.30);
  box-shadow:0 2px 2px rgba(0,0,0,.34),0 22px 34px -14px rgba(0,0,0,.45),inset 0 1px 0 rgba(255,255,255,.14),inset 0 -1px 0 rgba(0,0,0,.30)}
.grid{list-style:none;display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
@media (max-width:860px){.grid{grid-template-columns:repeat(3,1fr)}}
@media (max-width:560px){.grid{grid-template-columns:repeat(2,1fr);gap:12px}}
.grid li{padding:7px;display:flex;flex-direction:column}
.grid a.shot{display:block;border-radius:16px;overflow:hidden}
.grid img{display:block;width:100%;height:auto;aspect-ratio:600/1304;background:#111;border-radius:16px}
.grid .free{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:10px 6px 4px;font-size:.85rem}
.chip{font-size:.7rem;font-weight:600;letter-spacing:.1em;text-transform:uppercase;padding:3px 8px;border-radius:999px;border:1px solid rgba(var(--lamp),.55);color:rgb(var(--lamp))}
.grid .free a.dl{color:#000;background:var(--ink);font-weight:600;text-decoration:none;padding:5px 12px;border-radius:999px}
.grid a.shot{position:relative}
.lock{position:absolute;right:10px;bottom:10px;width:28px;height:28px;padding:6px;border-radius:50%;fill:var(--ink);background:rgba(0,0,0,.55);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px)}
.locked img{filter:saturate(.85) brightness(.82)}
.cta{margin-top:30px}
.more{list-style:none;display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
@media (max-width:560px){.more{grid-template-columns:1fr}}
.more a{display:grid;grid-template-columns:64px 1fr;gap:16px;align-items:center;padding:12px;color:var(--ink);text-decoration:none}
.more img{width:64px;height:auto;aspect-ratio:600/1304;border-radius:10px;display:block}
.more b{display:block;font-weight:600;font-size:1.02rem}
.more span{display:block;color:var(--dim);font-size:.9rem;margin-top:2px}
.chapters{columns:2 260px;column-gap:40px}
.chapter{break-inside:avoid;margin-bottom:22px}
.chapter h3{font-size:1rem;font-weight:600}
.chapter p{color:var(--dim);font-size:.92rem}
.chapter a{color:var(--ink);text-underline-offset:.22em}
.lines p + p{margin-top:.4em}
footer{margin:64px 0 64px;padding-top:22px;border-top:1px solid var(--line);color:var(--dim);font-size:.85rem}
footer a{color:var(--dim)}
footer a:hover{color:var(--ink)}
footer p + p{margin-top:.4em}
'''


def head(title, desc, url, og, ld):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="icon" type="image/svg+xml" href="/site-icon.svg?v=4">
<link rel="icon" type="image/png" sizes="64x64" href="/favicon.png?v=4">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon-180-v5.png">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#000000">
<meta name="apple-itunes-app" content="app-id={APP_ID}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Zhorzhua Studio">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
</script>
<style>{CSS}</style>
</head>
<body>
<div class="page">
'''


def footer(ai_note):
    return f'''<footer>
  <p><a href="/wallpaper-house/">Wallpaper House</a> · <a href="/wallpaper-house/press/">Press</a> · <a href="/wallpaper-house/privacy.html">Privacy</a> · <a href="/">Zhorzhua Studio</a></p>
  <p>{esc(ai_note)}</p>
</footer>
</div>
</body>
</html>
'''


def software_app():
    return {'@type': 'SoftwareApplication', '@id': SITE + '/wallpaper-house/#app', 'name': 'Wallpaper House',
            'operatingSystem': 'iOS 18.0 or later', 'applicationCategory': 'LifestyleApplication',
            'url': f'https://apps.apple.com/app/id{APP_ID}', 'image': SITE + '/icons/wallpaperhouse.png',
            'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'}, 'publisher': {'@id': STUDIO['@id']}}


def sibling_cards(spec, catalog, imgs, specs):
    """Up to three collections from the same chapter; ones without a page link to the product page."""
    cols = collections(catalog)
    by_coll = {s['collection']: s for s in specs}
    chapter, _ = cols[spec['collection']]
    cards = []
    for cid in spec.get('siblings', []):
        ch, c = cols[cid]
        if ch['id'] != chapter['id']:
            raise SystemExit(f'{spec["slug"]}: sibling {cid} is not in chapter {chapter["id"]}')
        if cid in by_coll:
            s = by_coll[cid]
            href, sub = f'/wallpapers/{s["slug"]}/', s['h1']
            thumb = f'/wallpapers/{s["slug"]}/img/{s["images"][0]["name"]}.webp'
            alt = s['images'][0]['alt']
        else:
            href, sub = f'/wallpaper-house/#{cid}', f'{len(c["wallpapers"])} wallpapers in Wallpaper House'
            out = ROOT / 'wallpaper-house' / 'img' / (cid + '.webp')
            imgs.preview(c['wallpapers'][0], out, c['title']['en'], SITE + '/wallpaper-house/')
            thumb = f'/wallpaper-house/img/{cid}.webp'
            alt = f'A wallpaper from the {c["title"]["en"]} collection'
        cards.append(f'  <li class="glass"><a href="{href}"><img src="{thumb}" alt="{esc(alt)}" width="600" height="1304" loading="lazy" decoding="async"><div><b>{esc(c["title"]["en"])}</b><span>{esc(sub)}</span></div></a></li>')
    return chapter, cards


LOCK = '<svg class="lock" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 10V7a5 5 0 0 1 10 0v3h1a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1zm2 0h6V7a3 3 0 0 0-6 0z"/></svg>'


def build_page(spec, catalog, imgs, specs, product):
    slug = spec['slug']
    base = ROOT / 'wallpapers' / slug
    url = f'{SITE}/wallpapers/{slug}/'
    chapter, coll = collections(catalog)[spec['collection']]
    ids = coll['wallpapers']
    name = coll['title']['en']
    for i in spec['images']:
        if i['id'] not in ids:
            raise SystemExit(f'{slug}: {i["id"]} is not in {spec["collection"]}')
    free = [i for i in spec['images'] if i.get('free')]
    if len(free) != 2:
        raise SystemExit(f'{slug}: {len(free)} free images, expected 2')
    if len('seo_wh_' + spec['ct']) >= 40:
        raise SystemExit(f'{slug}: ct too long')
    store = store_url('seo_wh_' + spec['ct'])
    total = len(ids)
    objects, cells = [], []
    for n, i in enumerate(spec['images']):
        pw, ph = imgs.preview(i['id'], base / 'img' / (i['name'] + '.webp'), i['alt'], url)
        purl = f'{url}img/{i["name"]}.webp'
        obj = {'@type': 'ImageObject', 'contentUrl': purl, 'thumbnailUrl': purl, 'width': pw, 'height': ph,
               'encodingFormat': 'image/webp', 'caption': i['alt'], 'name': i['alt'],
               'creator': {'@id': STUDIO['@id']}, 'creditText': 'Zhorzhua Studio',
               'copyrightNotice': 'Zhorzhua Studio, Wallpaper House'}
        load = 'eager' if n < 2 else 'lazy'
        img = f'<img src="img/{esc(i["name"])}.webp" alt="{esc(i["alt"])}" width="{pw}" height="{ph}" loading="{load}" decoding="async">'
        if i.get('free'):
            fw, fh = imgs.full(i['id'], base / 'full' / (i['name'] + '.jpg'), i['alt'], url)
            furl = f'{url}full/{i["name"]}.jpg'
            obj.update(contentUrl=furl, width=fw, height=fh, encodingFormat='image/jpeg')
            href = f'full/{esc(i["name"])}.jpg'
            cells.append(f'''  <li class="glass"><a class="shot" href="{href}">{img}</a>
    <div class="free"><span class="chip">Free</span><a class="dl" href="{href}" download title="{fw} x {fh} JPEG for iPhone">Download</a></div></li>''')
        else:
            cells.append(f'  <li class="glass locked"><a class="shot" href="{esc(store)}" target="_blank" rel="noopener" title="In the app">{img}{LOCK}</a></li>')
        objects.append(obj)
    og_image([base / 'img' / (i['name'] + '.webp') for i in (free + [i for i in spec['images'] if not i.get('free')])], base / 'og.jpg')

    meta = ' · '.join(spec['_lines'])
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', '@id': url, 'url': url, 'name': spec['h1'], 'description': meta,
         'inLanguage': 'en', 'isPartOf': {'@type': 'WebSite', 'name': 'Zhorzhua Studio', 'url': SITE + '/'},
         'about': {'@id': SITE + '/wallpaper-house/#app'}, 'image': objects},
        software_app(), STUDIO,
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Zhorzhua Studio', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Wallpaper House', 'item': SITE + '/wallpaper-house/'},
            {'@type': 'ListItem', 'position': 3, 'name': spec['h1'], 'item': url}]}]}

    _, cards = sibling_cards(spec, catalog, imgs, specs)
    chapter_name = chapter['title']['en'].rstrip('.…').rstrip()
    intro = '\n'.join(f'    <p>{esc(p)}</p>' for p in spec['_lines'])
    notes = '\n'.join(f'  <p class="note">{esc(x)}</p>' for x in product['storeNote'])
    page = head(spec['title'], meta, url, url + 'og.jpg', ld) + f'''<header class="narrow">
  <nav class="crumbs" aria-label="Breadcrumb"><img src="/icons/wallpaperhouse.png" alt="" width="28" height="28"><a href="/">Zhorzhua Studio</a><span>/</span><a href="/wallpaper-house/">Wallpaper House</a></nav>
  <h1>{esc(spec["h1"])}</h1>
  <div class="intro">
{intro}
  </div>
</header>

<main>
  <h2 class="label">{esc(name)}</h2>
  <ul class="grid">
{chr(10).join(cells)}
  </ul>
  <div class="narrow cta">
  <a class="store" href="{esc(store)}" target="_blank" rel="noopener">Get all {total} in Wallpaper House</a>
{notes}
  </div>
''' + (f'''
  <h2 class="label">More from {esc(chapter_name)}</h2>
  <ul class="more">
{chr(10).join(cards)}
  </ul>
''' if cards else '') + '''  <p class="note"><a href="/wallpaper-house/" style="color:inherit">Every collection in Wallpaper House</a></p>
</main>

''' + footer(product['aiNote'])
    (base / 'index.html').write_text(page)
    return {'url': url, 'images': [(o['contentUrl'], o['caption']) for o in objects] +
            [(f'{url}img/{i["name"]}.webp', i['alt']) for i in free]}


def build_product(catalog, specs, product):
    url = SITE + '/wallpaper-house/'
    by_collection = {s['collection']: s for s in specs}
    all_ids = {w for ch in catalog['chapters'] for c in ch['collections'] for w in c['wallpapers']}
    n_coll = sum(len(ch['collections']) for ch in catalog['chapters'])
    chapters = []
    for ch in catalog['chapters']:
        title = esc(ch['title']['en'].rstrip('.…').rstrip())
        items = []
        for c in ch['collections']:
            t = esc(c['title']['en'])
            if c['id'] in by_collection:
                t = f'<a href="/wallpapers/{by_collection[c["id"]]["slug"]}/">{t}</a>'
            items.append(f'<span id="{c["id"]}">{t}</span>')
        chapters.append(f'    <div class="chapter" id="chapter-{ch["id"]}"><h3>{title}</h3><p>{", ".join(items)}</p></div>')
    store = store_url('seo_wh_product')
    more = '\n'.join(
        f'  <li class="glass"><a href="/wallpapers/{s["slug"]}/"><img src="/wallpapers/{s["slug"]}/img/{esc(s["images"][0]["name"])}.webp" alt="{esc(s["images"][0]["alt"])}" width="600" height="1304" loading="lazy" decoding="async"><div><b>{esc(s["h1"])}</b><span>{esc(s["_lines"][0])}</span></div></a></li>'
        for s in specs)
    og_image([ROOT / 'wallpapers' / s['slug'] / 'img' / (s['images'][0]['name'] + '.webp') for s in specs], ROOT / 'wallpaper-house' / 'og.jpg')
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', '@id': url, 'url': url, 'name': product['h1'], 'description': product['description'],
         'inLanguage': 'en', 'about': {'@id': SITE + '/wallpaper-house/#app'},
         'hasPart': [{'@type': 'CollectionPage', 'url': f'{SITE}/wallpapers/{s["slug"]}/', 'name': s['h1']} for s in specs]},
        software_app(), STUDIO]}
    intro = '\n'.join(f'    <p>{esc(p)}</p>' for p in product['intro'])
    notes = '\n'.join(f'  <p class="note">{esc(p)}</p>' for p in product['storeNote'])
    page = head(product['title'], product['description'], url, url + 'og.jpg', ld) + f'''<header class="narrow">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Zhorzhua Studio</a></nav>
  <div style="display:flex;gap:18px;align-items:center;margin-top:20px">
    <img src="/icons/wallpaperhouse.png" alt="Wallpaper House app icon" width="76" height="76" style="border-radius:24%;display:block">
    <div><h1 style="margin-top:0">{esc(product["h1"])}</h1><p class="sub">{esc(product["subtitle"])}</p></div>
  </div>
  <div class="intro">
{intro}
  </div>
  <a class="store" href="{esc(store)}" target="_blank" rel="noopener">Get it on the App Store</a>
{notes}
</header>

<main>
  <h2 class="label">Collections to look at first</h2>
  <ul class="more">
{more}
  </ul>

  <h2 class="label">{len(all_ids)} wallpapers in {n_coll} collections</h2>
  <div class="chapters">
{chr(10).join(chapters)}
  </div>
</main>

''' + footer(product['aiNote'])
    (ROOT / 'wallpaper-house' / 'index.html').write_text(page)
    hub = ROOT / 'wallpapers' / 'index.html'
    hub.write_text(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Wallpaper House</title>
<link rel="canonical" href="{url}"><meta http-equiv="refresh" content="0; url=/wallpaper-house/"><meta name="robots" content="noindex">
</head><body><p><a href="/wallpaper-house/">Wallpaper House</a></p></body></html>
''')
    return {'url': url, 'images': [(SITE + '/wallpaper-house/og.jpg', product['h1'])]}


def write_sitemap(entries):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for path in STATIC_PAGES:
        if (ROOT / path.strip('/') / 'index.html').exists() or path == '/':
            lines.append(f'  <url><loc>{SITE}{path}</loc></url>')
    for e in entries:
        lines.append(f'  <url><loc>{esc(e["url"])}</loc>')
        seen = set()
        for loc, _ in e['images']:
            if loc not in seen:
                seen.add(loc)
                lines.append(f'    <image:image><image:loc>{esc(loc)}</image:loc></image:image>')
        lines.append('  </url>')
    lines.append('</urlset>')
    (ROOT / 'sitemap.xml').write_text('\n'.join(lines) + '\n')
    robots = ROOT / 'robots.txt'
    line = f'Sitemap: {SITE}/sitemap.xml'
    if not robots.exists():
        robots.write_text(f'User-agent: *\nAllow: /\n\n{line}\n')
    elif line not in robots.read_text():
        robots.write_text(robots.read_text().rstrip('\n') + f'\n\n{line}\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--catalog', default=CATALOG)
    ap.add_argument('--texts', type=Path, default=ROOT / 'scripts' / 'wh_seo_texts')
    ap.add_argument('--cache', type=Path, default=Path.home() / '.cache' / 'wh_pages')
    args = ap.parse_args()
    raw = fetch(args.catalog) if args.catalog.startswith('http') else Path(args.catalog).read_bytes()
    catalog = json.loads(raw)
    product = json.loads((args.texts / '_product.json').read_text())
    specs = load_specs(args.texts)
    imgs = Images(catalog, args.cache)
    entries = [build_page(s, catalog, imgs, specs, product) for s in specs]
    entries.insert(0, build_product(catalog, specs, product))
    write_sitemap(entries)
    for s in specs:
        print(f'/wallpapers/{s["slug"]}/  ct=seo_wh_{s["ct"]}')
    print('catalog revision', catalog['revision'])

if __name__ == '__main__':
    main()
