"""Query public HTML and RSS. Never import, build or follow links from search results."""
from pathlib import Path
import html,json,re,subprocess as sp,time,urllib.parse,concurrent.futures
from datetime import datetime,timezone
from guards import open_sec_generate
GROUPS={"PHP":"PHP OR Laravel","Python":"Python OR Django","Rust":"Rust OR Axum","Ruby":"Ruby OR \"Ruby on Rails\"","Perl":"Perl OR Mojolicious","COBOL":"COBOL OR GnuCOBOL","Fortran":"Fortran OR gfortran","C":"glibc OR GCC","C++":"C++ OR LLVM","VC++":"MSVC OR \"Visual C++\"","C#":"C# OR ASP.NET","F#":"FSharp OR FSharp.Core"}
ECOS={"pip":"Python","composer":"PHP","rust":"Rust","rubygems":"Ruby","nuget":".NET"}
GH=r'GHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}'
def fetch(url):
    assert urllib.parse.urlsplit(url).hostname in ('news.google.com','www.google.com','github.com')
    return sp.check_output(['curl','-fsSL','--max-redirs','2','--proto-redir','=https','--max-filesize','2500000','--max-time','12','--proto','=https','--',url],stderr=sp.DEVNULL).decode(errors='replace')
def query(item):
    key,url=item
    try:
        page=fetch(url)
        if 'news.google' in url:
            if '<rss' not in page: return key,None
            rows=re.findall(r'<item>(.*?)</item>',page,re.S)[:30]
            return key,sorted(set(re.findall(r'CVE-\d{4}-\d{4,8}|'+GH,' '.join(rows))))[:40]
        if 'www.google' in url:
            if '<h3' not in page: return key,None
            return key,sorted(set(re.findall(r'CVE-\d{4}-\d{4,8}|'+GH,page)))[:40]
        return key,list(dict.fromkeys(re.findall('href="/advisories/('+GH+')"',page)))[:25]
    except Exception: return key,None
def jobs():
    for lang,phrase in GROUPS.items():
        for code,region,suffix in [('ja','JP','脆弱性 修正'),('en','US','security vulnerability fix')]:
            term=urllib.parse.quote_plus('('+phrase+') '+suffix+' CVE')
            locale='ja' if code=='ja' else 'en-US'
            yield 'news '+lang+' '+code,f'https://news.google.com/rss/search?q={term}&hl={locale}&gl={region}&ceid={region}:{code}'
    for code,word in [('ja','脆弱性 修正'),('en','security advisory')]:
        term=urllib.parse.quote_plus('PHP Python Rust Ruby Perl COBOL Fortran C++ MSVC FSharp '+word)
        yield 'google '+code,'https://www.google.com/search?q='+term+'&hl='+code
        yield 'github '+code,'https://github.com/advisories?query='+urllib.parse.quote_plus(word)
    for eco in ECOS:
        yield eco,'https://github.com/advisories?query=ecosystem%3A'+eco+'+type%3Areviewed'
def parse(text,eco,ident):
    if not re.fullmatch(GH,ident) or 'GitHub Reviewed' not in text or 'Withdrawn' in text or text.count('Patched versions</h2>')!=1: return
    match=re.search(r'Package</h2>.{0,9000}?<span class="f4 color-fg-default text-bold">([A-Za-z][A-Za-z0-9._/-]{0,78})</span>(.{0,750}?)Affected versions</h2>\s*<div[^>]*>([^<]{1,80})</div>.*?Patched versions</h2>\s*<div[^>]*>([^<]{1,40})</div>',text,re.S)
    if not match: return
    pkg,scope,affected,version=match.groups()
    if ('ecosystem%3A'+eco).lower() not in scope.lower() or '..' in pkg: return
    version=version.strip()
    affected=html.unescape(affected).strip()
    if not re.fullmatch(r'\d{1,5}\.\d{1,5}\.\d{1,5}',version) or not re.fullmatch(r'[0-9., <>==]+',affected): return
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]*(/[A-Za-z0-9_.-]+)?',pkg): return
    return dict(name=pkg,lang=ECOS[eco],id=ident,floor=version,affected=affected)
def open_sec_research(state):
    state.mkdir(exist_ok=True,parents=True)
    with concurrent.futures.ThreadPoolExecutor(3) as pool: results=dict(pool.map(query,jobs()))
    # Every source failed (network down or pages changed): keep the last good file. / 全滅なら前回の結果を残す。
    if not any(v is not None for v in results.values()):
        print('sources 0: kept the previous research.json')
        return False
    rows=[]
    for line in Path(__file__).with_name('platforms.txt').read_text(encoding='utf-8-sig').splitlines():
        fields=line.split('|')
        if line.startswith('#') or len(fields)<5: continue
        name,lang,kind,floor,ident,*_=fields
        if floor=='—': continue
        row=dict(name=name,lang=lang,id=ident,floor=floor,affected='branch')
        row['guard']=open_sec_generate(state/'repos',row)
        rows.append(row)
    seen={(r['name'],r['id']) for r in rows}
    for eco in ECOS:
        for ident in (results.get(eco) or [])[:4]:
            try:
                row=parse(fetch('https://github.com/advisories/'+ident),eco,ident)
                if row:
                    row['guard']=open_sec_generate(state/'repos',row)
                    rows.append(row)
                    seen.add((row['name'],row['id']))
            except Exception: continue
            time.sleep(.4)
    # Keep what was found before, so one failed fetch does not drop it. / 以前見つけた分は消さない。
    try:
        for row in json.loads((state/'research.json').read_text())['rows']:
            if row.get('affected')!='branch' and (row['name'],row['id']) not in seen and len(rows)<2000:
                rows.append(row)
                seen.add((row['name'],row['id']))
    except (OSError,ValueError,KeyError,TypeError): pass
    data=dict(time=int(time.time()),sources=results,rows=rows)
    tmp=state/'research.tmp'
    tmp.write_text(json.dumps(data))
    tmp.replace(state/'research.json')
    print('sources',sum(v is not None for v in results.values()),'rows',len(rows))
    return True
if __name__=='__main__':
    import sys
    sys.exit(0 if open_sec_research(Path(sys.argv[1])) else 2)
