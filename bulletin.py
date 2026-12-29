"""Split a vendor bulletin that lists one fixed version per product into one row per product (automatic).
File format: bulletins/<id>.txt = header lines (url:, vendor:, issue:) and, after 'Patched Versions', lines '- <product>: <version>'.
Each row has the platforms.txt shape, so the page, the version check and the ledger treat it like any other row."""
import re
from pathlib import Path
LANG=[('python','Python'),('go ','Go'),('jdbc','Java'),('node','JavaScript'),('.net','C# · F#'),('odbc','C'),('php','PHP'),('libsnowflakeclient','C')]
VERSION=re.compile(r'[0-9]{1,5}(?:\.[0-9]{1,5}){1,3}')
def lang(product):
    low=product.lower()+' '
    return next((l for k,l in LANG if k in low),'Other')
def name(product):
    text=re.sub(r'[^A-Za-z0-9.]+','-',product.strip()).strip('-')
    return text if re.fullmatch('[A-Za-z][A-Za-z0-9.-]{0,78}',text) else ''
def parse(text,ident):
    head,_,body=text.partition('Patched Versions')
    meta=dict(l.split(': ',1) for l in head.splitlines() if re.match(r'(url|vendor|issue): ',l))
    rows=[]
    for m in re.finditer(r'^- (.+?): ([0-9][0-9.]*)\s*$',body,re.M):
        product,version=m[1],m[2]
        n=name(product)
        if not n or not VERSION.fullmatch(version) or not re.fullmatch(r'https://[A-Za-z0-9./_-]+',meta.get('url','')): continue
        rows.append('|'.join([n,lang(product),'Library',version,ident,meta['url'],meta.get('issue','')+' ('+product+')',product+'/'+product,'公式の通知で確認済み/Verified against the vendor bulletin','版の確認で判定可能/Version check available']))
    return rows
def rows(root):
    out=[]
    for p in sorted((Path(root)/'bulletins').glob('*.txt')):
        if re.fullmatch(r'[A-Za-z0-9-]{3,40}',p.stem): out+=parse(p.read_text(encoding='utf-8'),p.stem)
    return out
