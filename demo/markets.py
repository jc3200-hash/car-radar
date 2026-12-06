"""Public marketplace readers. Accept only detail URLs on the selected source."""
import json
import re
from html import unescape
from html.parser import HTMLParser
from urllib.parse import quote, urlencode, urljoin, urlsplit, urlunsplit

class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.links, self.scripts, self.headings, self.words = [], [], [], []
        self.mode = ''
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        if tag in ('script','style','title','h1'):
            self.mode = 'json' if tag == 'script' and a.get('type') == 'application/ld+json' else tag

    def handle_endtag(self, tag):
        if tag in ('script','style','title','h1'):
            self.mode = ''

    def handle_data(self, value):
        text = ' '.join(value.split())
        if self.mode == 'json':
            try:
                self.scripts.append(json.loads(value))
            except ValueError:
                pass
        elif self.mode in ('title','h1'):
            self.headings.append(text)
        elif self.mode not in ('script','style') and text:
            self.words.append(text)

def identity_match(text, year, make, model):
    normalized = re.sub(r'[^a-z0-9]+',' ',text.lower()).strip()
    form = r'\s*'.join(re.findall(r'[a-z]+|[0-9]+',model.lower()))
    return all(re.search(r'\b'+term+r'\b',normalized) for term in
               (year,re.escape(make.lower()),form))

def objects(value):
    if isinstance(value,list):
        for item in value:
            yield from objects(item)
    elif isinstance(value,dict):
        yield value
        yield from objects(value.get('@graph',[]))

def read_detail(html,url,source,identity,stamp):
    page = Page(html)
    for car in objects(page.scripts):
        types=car.get('@type',[])
        if isinstance(types,str): types=[types]
        if not set(types).intersection(('Car','Vehicle','Product')):continue
        title=car.get('name','')
        if not isinstance(title,str) or not identity_match(title,*identity):continue
        miles=car.get('mileageFromOdometer') or {}
        if not isinstance(miles,dict): miles={}
        distance=miles.get('value') if str(miles.get('unitCode','')).upper() in ('SMI','SM') or 'mile' in str(miles.get('unitText','')).lower() else None
        trans=str(car.get('vehicleTransmission','')).lower()
        gearbox=next((label for word,label in [('cvt','CVT'),('manual','MT'),('automatic','AT')] if word in trans),'Not specified')
        offers=car.get('offers') or {}
        if not isinstance(offers,dict):offers={}
        price=None
        if source!='Cars & Bids' and offers.get('priceCurrency')=='USD':
            try:price=float(offers['price'])
            except (ValueError,TypeError,KeyError):pass
        return dict(url=url,source=source,miles=str(distance) if distance is not None else 'Not specified',
                    exterior_color=car.get('color') if isinstance(car.get('color'),str) else '',gearbox=gearbox,
                    price=price,status='Asking price' if price else 'Status unverified',date=stamp)
    if not identity_match(' '.join(page.headings),*identity):
        return None
    # Verified title only. Never use the price of a recommended car or an installment.
    return dict(url=url,source=source,miles='Not specified',gearbox='Not specified',exterior_color='',price=None,status='Status unverified',date=stamp)

def market_url(source, identity):
    year,make,model=identity
    if source=='Cars & Bids':
        return 'https://carsandbids.com/search?'+urlencode({'q':' '.join(identity)})
    if source=='Carvana':
        return 'https://www.carvana.com/cars/'+quote(year+'-'+make.lower(),safe='-')
    return 'https://www.cars.com/shopping/results/?'+urlencode({'makes[]':make.lower(),'year_min':year,'year_max':year,'keyword':model})

def collect(source,identity,fetch,stamp):
    index=market_url(source,identity)
    page=Page(fetch(index))
    pattern={'Cars & Bids':r'/auctions/[A-Za-z0-9]+/[^/?]+/?','Carvana':r'/vehicle/\d+/?',
             'Cars.com':r'/vehicledetail/[a-fA-F0-9-]+/?'}[source]
    links=[]
    for href in page.links:
        u=urlsplit(urljoin(index,unescape(href)))
        if u.scheme!='https' or u.netloc!=urlsplit(index).netloc or not re.fullmatch(pattern,u.path):continue
        url=urlunsplit((u.scheme,u.netloc,u.path,'',''))
        if url not in links:links.append(url)
    if not links:
        raise ValueError('No readable listing links on the public page.')
    rows=[];failed=0
    for link in links[:4]:
        try:
            row=read_detail(fetch(link),link,source,identity,stamp)
            if row:rows.append(row)
        except (ValueError,OSError):failed+=1
    return rows, f'Checked {min(4,len(links))} listings; {len(rows)} matched, {failed} unavailable.'

def indexed_candidates(source, identity, token):
    """Return discovery links only; snippets are never treated as vehicle facts."""
    import urllib.request
    host,route={
        'Cars & Bids':('carsandbids.com','auctions'),
        'Carvana':('www.carvana.com','vehicle'),
        'Cars.com':('www.cars.com','vehicledetail'),
        'Bring a Trailer':('bringatrailer.com','listing'),
    }[source]
    query='site:'+host+'/'+route+'/ '+' '.join(identity)
    url='https://api.search.brave.com/res/v1/web/search?'+urlencode({'q':query,'country':'US','count':5,'text_decorations':'false'})
    request=urllib.request.Request(url,headers={'X-Subscription-Token':token,'Accept':'application/json'})
    with urllib.request.urlopen(request,timeout=7) as stream:
        results=json.load(stream).get('web',{}).get('results',[])
    candidates={}
    for result in results:
        link=urlsplit(result.get('url',''))
        if link.scheme!='https' or link.netloc!=host or not link.path.startswith('/'+route+'/'):
            continue
        if not link.path[len(route)+2:].strip('/'):
            continue
        title=result.get('title','')
        if not identity_match(title+' '+result.get('description',''),*identity):
            continue
        canonical=urlunsplit(('https',host,link.path,'',''))
        candidates[canonical]=dict(title=title,url=canonical)
    return list(candidates.values())
