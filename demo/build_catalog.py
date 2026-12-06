"""Rebuild catalog.js: python3 build_catalog.py /path/to/vehicles.csv.zip"""
import csv,io,re,zipfile,json
from collections import defaultdict
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
catalog=defaultdict(lambda:defaultdict(set))
def classify(make,name):
    if make=='BMW':
        m=re.fullmatch(r'(\d{3})([a-zA-Z]+)(.*)',name)
        if m:
            suffix={'ci':'Ci','li':'Li','xi':'xi'}.get(m[2].lower(),m[2])
            return m[1],(suffix+m[3]).strip()
    if make=='Lexus':
        m=re.fullmatch(r'([A-Z]{2,3})\s*(\d{3}.*)',name)
        if m:return m[1],m[2]
    return name,''
with zipfile.ZipFile(sys.argv[1]) as z:
 for r in csv.DictReader(io.TextIOWrapper(z.open('vehicles.csv'),encoding='utf-8-sig')):
    make=r['make'].strip();fam,var=classify(make,r['model'].strip())
    catalog[make][(fam,var)].add(int(r['year']))
data={k:[[f,v,sorted(ys)] for (f,v),ys in sorted(g.items())] for k,g in sorted(catalog.items())}
raw=json.dumps(data,ensure_ascii=False,separators=(',',':'))
(root/'catalog.js').write_text('window.CAR_DIRECTORY='+raw+';\n')
print('years, brand/year/model choices',min(y for g in catalog.values() for s in g.values() for y in s),max(y for g in catalog.values() for s in g.values() for y in s),sum(len(ys) for g in catalog.values() for ys in g.values()))
