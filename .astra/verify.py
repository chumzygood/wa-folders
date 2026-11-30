"""Verify this static checkout against its redesign baseline. No network access."""
from pathlib import Path
from collections import Counter,deque
from urllib.parse import unquote,urljoin,urlsplit
from http.server import SimpleHTTPRequestHandler
from io import BytesIO
from html import unescape
import argparse,json,subprocess,sys,re
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup as B

ROOT=Path(__file__).resolve().parents[1]
BASE="b64bc5bfdb4823132338fb3e6bdc92679b4e7ea8"
SITE="https://wafolders.com"
STORE={"chromewebstore.google.com","chrome.google.com","addons.mozilla.org","microsoftedge.microsoft.com","polar.sh","buy.polar.sh","checkout.polar.sh"}
def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args],text=True)
def initial(path):return git("show",BASE+":"+path)
def url(path):return "/"+path.removesuffix("index.html")
def files():return sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.html") if not any(x.startswith(".") for x in p.relative_to(ROOT).parts))
def sitemap(raw):return {t.text for t in ET.fromstring(raw).findall("{*}url/{*}loc")}
def anchors(s):return {a.get("id") for a in s.select("[id]")}|{a["name"] for a in s.select("a[name]")}
def store(s):return {a["href"] for a in s.select("a[href]") if urlsplit(a["href"]).hostname in STORE}
def events(s):return {(a.get("href"),a["data-goatcounter-click"]) for a in s.select("[data-goatcounter-click]")}
def lang(s):return {l["hreflang"].lower():l["href"] for l in s.select('head link[rel~=alternate][hreflang]')}
def article_body(s):
    region=s.h1.parent
    for tag in list(region.select('.crumbs,.byline,.meta,.toc,aside.related,aside.endbox')):tag.decompose()
    return re.sub(r'\s+',' ',region.get_text(" ",strip=True))
def raw_store_hrefs(raw):
    values={v for _,v in re.findall(r'\bhref=(["\'])(.*?)\1',raw,re.S|re.I)}
    return {v for v in values if urlsplit(unescape(v)).hostname in STORE}


def local_status(path):
    """Exercise the standard HTTP directory-index handler without a network socket."""
    class Request:
        def __init__(self):self.response=BytesIO()
        def makefile(self,*args):return BytesIO(f"HEAD {path} HTTP/1.0\r\n\r\n".encode())
        def sendall(self,data):self.response.write(data)
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    request=Request()
    Handler(request,("127.0.0.1",0),None,directory=str(ROOT))
    return int(request.response.getvalue().split(b" ",2)[1])


def check(write=False):
    before=set(git("ls-tree","-r","--name-only",BASE).splitlines())
    before={p for p in before if p.endswith(".html")}
    after=set(files())
    oldmap=sitemap(initial("sitemap.xml")); newsm=(ROOT/"sitemap.xml").read_text(); newmap=sitemap(newsm)
    if write:
        rows=["kind\tpath_or_url\tbaseline\tworking_tree"]
        for name,old,new in [("HTML",before,after),("sitemap",oldmap,newmap)]:
            rows.extend(f"{name}\t{p}\t{int(p in old)}\t{int(p in new)}" for p in sorted(old|new))
        (ROOT/".astra/URL-INVENTORY.tsv").write_text("\n".join(rows)+"\n")
    oldraw=set();newraw=set();errors=[];counts=Counter(); graph={};docs={};ids={};oldstores=set();newstores=set()
    for path in {url(p) for p in after}|{urlsplit(u).path for u in newmap}:
        if local_status(path)!=200:errors.append(("static HTTP status",path))
        counts["local HTTP routes checked"]+=1
    for p in sorted(after):
        raw=(ROOT/p).read_text();s=B(raw,"html.parser");docs[url(p)]=s;ids[url(p)]=anchors(s)
        orig=initial(p) if p in before else "";old=B(orig,"html.parser")
        oldstores|=store(old);newstores|=store(s)
        oldraw.update(raw_store_hrefs(orig));newraw.update(raw_store_hrefs(raw))
        if lost:=anchors(old)-anchors(s):errors.append(("lost IDs",p,sorted(lost)))
        if p in ("why-wa-folders/index.html","why-wa-folders/small-business/index.html"):
            reviews=[t.get_text(" ",strip=True) for t in old.select('main p') if ("Elvis Consult LLC" in t.text or "Rauvel Tricia" in t.text) and '"' in t.text]
            counts["verbatim review appearances"]+=len(reviews)
            for review in reviews:
                if review not in s.main.get_text(" ",strip=True):errors.append(("review changed",p))
        seen_ids=Counter(t["id"] for t in s.select("[id]"))
        if any(n>1 for n in seen_ids.values()):errors.append(("duplicate IDs",p))
        if goat_raw:=re.search(r'<script\b(?=[^>]*data-goatcounter=)[^>]*>\s*</script>',orig):
            if goat_raw[0] not in raw:errors.append(("analytics snippet bytes",p))
        if p not in ("agent.html",) and not p.startswith("google"):
            before_types=Counter(json.loads(t.string).get("@type") for t in old.select('script[type="application/ld+json"]') if isinstance(json.loads(t.string),dict))
            after_types=Counter(json.loads(t.string).get("@type") for t in s.select('script[type="application/ld+json"]') if isinstance(json.loads(t.string),dict))
            if before_types-after_types:errors.append(("schema type removed",p))
        for v in store(old)-store(s):errors.append(("removed-store",p,v))
        for v in events(old)-events(s):errors.append(("removed-event",p,str(v)))
        for script in s.select('script[type="application/ld+json"]'):
            json.loads(script.string);counts['JSON-LD blocks']+=1
        goat=old.select_one("script[data-goatcounter]")
        if goat:
            counts['analytics pages']+=1
            scripts=s.select("script[data-goatcounter]")
            if len(scripts)!=1 or scripts[0].attrs!=goat.attrs:errors.append(("analytics",p))
        if p.startswith("google"):
            if orig!=raw:errors.append(("verification file",p))
            continue
        oldrobots=old.select_one('meta[name="robots"]')
        newrobots=s.select_one('meta[name="robots"]')
        if (oldrobots.get("content") if oldrobots else None)!=(newrobots.get("content") if newrobots else None):
            errors.append(("robots policy",p))
        if p=="agent.html":
            if not s.h1 or not s.main or not s.select_one('meta[http-equiv="refresh"]'):errors.append(("agent redirect",p))
            continue
        if s.select_one('link[rel=canonical]') and old.select_one('link[rel=canonical]') and s.select_one('link[rel=canonical]')['href']!=old.select_one('link[rel=canonical]')['href']:errors.append(("canonical",p))
        if len(s.select('h1'))!=1 or len(s.select('main'))!=1:errors.append(("landmarks",p))
        for img in s.find_all("img"):
            if not img.has_attr("alt") or not img.get("width") or not img.get("height"):errors.append(("image-dimensions",p,img.get("src")))
        for name in ['title','description']:
            def met(doc):
                tag=doc.find('title') if name=='title' else doc.find('meta',attrs={'name':'description'})
                return (tag.get_text() if name=='title' else tag.get('content')) if tag else ''
            value=met(s)
            if met(old)!=value and not (0<len(value)<=60 if name=='title' else 120<=len(value)<=158):errors.append(('meta-length',p,name,len(value)))
        if re.fullmatch(r'(?:pt-br/blog|blog|guides)/[^/]+/index.html',p):
            ld=[json.loads(t.string) for t in s.select('script[type="application/ld+json"]')]
            if not any(x.get('@type')=='Article' and x.get('author')=={'@type':'Person','name':'Howard'} and x.get('dateModified') for x in ld if isinstance(x,dict)):errors.append(('article-schema',p))
            counts['articles']+=1
        if p in ('pro/index.html','pt-br/pro/index.html'):
            if [x.string for x in s.select('script:not([src]):not([type])')]!=[x.string for x in old.select('script:not([src]):not([type])')]:errors.append(('checkout script changed',p))
            for pattern in [r'<button\b[^>]*id="go"[^>]*>.*?</button>',r'<div class="box buy">.*?\n</div>']:
                if re.findall(pattern,raw,re.S)!=re.findall(pattern,orig,re.S):errors.append(('checkout markup changed',p))
        if p.split('/')[-2:-1] in [[v] for v in ('whatsapp-archived-chats-find-unarchive','whatsapp-archived-chats-keep-coming-back','como-desarquivar-conversa-whatsapp-web','send-message-history-whatsapp-group')]:
            if article_body(B(raw,'html.parser'))!=article_body(old):errors.append(('coordinated article body changed',p))
    for p,s in docs.items():
        graph[p]=set()
        for el in s.select('[href],[src],[poster],[srcset],[data-poster-m]'):
            for attr in ('href','src','poster','data-poster-m','srcset'):
                for ref in ([v.strip().split()[0] for v in el.get(attr,'').split(',') if v.strip()] if attr=='srcset' else [el.get(attr)]):
                    if ref is None:continue
                    dest=urlsplit(urljoin(SITE+p,ref)); path=unquote(dest.path)
                    if dest.hostname!='wafolders.com' or dest.scheme not in ('https','http'):continue
                    path=path.removesuffix("index.html")
                    if (ROOT/path.lstrip('/')).is_dir() and not path.endswith('/'):path+='/'
                    if path.endswith('/') and path not in docs or not path.endswith('/') and not (ROOT/path.lstrip('/')).is_file():
                        errors.append(('missing',p,ref));continue
                    if dest.fragment and path in docs and unquote(dest.fragment) not in ids[path]:errors.append(('fragment',p,ref))
                    if el.name=="a" and path in docs:graph[p].add(path)
                    counts['internal references']+=1
        for language,ref in lang(s).items():
            if language=='x-default':continue
            target=urlsplit(ref).path
            if target==p:continue
            mylang=s.html.get('lang','en').lower()
            if target in docs and lang(docs[target]).get(mylang)!=SITE+p:errors.append(('hreflang',p,language,target))
    reached={'/':0};queue=deque(['/'])
    while queue:
        here=queue.popleft()
        for there in graph[here]:
            if there not in reached:reached[there]=reached[here]+1;queue.append(there)
    for p in after:
        if not p.startswith('google') and reached.get(url(p),99)>3:errors.append(('click-depth',p,reached.get(url(p))))
    for u in newmap:
        if urlsplit(u).path not in docs and not (ROOT/urlsplit(u).path.lstrip('/')).is_file():errors.append(('sitemap target',u))
    if before-after or oldmap-newmap:errors.append(('inventory lost',sorted(before-after),sorted(oldmap-newmap)))
    if oldraw!=newraw:errors.append(("raw checkout/store attribute values",sorted(oldraw-newraw),sorted(newraw-oldraw)))
    for block in ET.fromstring(newsm).findall("{*}url"):
        u=urlsplit(block.find("{*}loc").text).path
        if u in docs and block.findtext("{*}lastmod")!="2026-11-30":errors.append(("lastmod",u))
    counts["maximum content click depth"]=max(reached.values())
    counts["raw store href spellings"]=len(newraw)
    if oldstores!=newstores:errors.append(('store URL set',sorted(oldstores-newstores),sorted(newstores-oldstores)))
    for path in ('/','/pt-br/'):
        s=docs[path]
        visible=[(i.summary.get_text(' ',strip=True),i.p.get_text(' ',strip=True)) for i in s.select('#faq details')]
        faq=next(json.loads(t.string) for t in s.select('script[type="application/ld+json"]') if json.loads(t.string).get('@type')=='FAQPage')
        if visible!=[(q['name'],q['acceptedAnswer']['text']) for q in faq['mainEntity']]:errors.append(('FAQ mismatch',path))
    counts.update({'HTML before':len(before),'HTML after':len(after),'sitemap before':len(oldmap),'sitemap after':len(newmap),'distinct store / checkout URLs':len(newstores)})
    print(json.dumps(dict(counts),indent=2))
    for issue in errors: print(*issue,sep=' | ')
    print(f'{len(errors)} errors')
    return len(errors)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-inventory',action='store_true')
    sys.exit(bool(check(parser.parse_args().write_inventory)))
