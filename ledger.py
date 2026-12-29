"""Ledger of resolved items, kept inside this repository: ledger/<language>/<name>/ (R/r prefix on package names).
Each entry records the fixed version and the date; the git commit message carries both:
    <name> <version> (<YYYY-MM-DD>)
Nothing here pushes or deploys. Pushing is a separate, explicit step."""
import readme_i18n
import json,re,subprocess,sys,os
from pathlib import Path
from datetime import datetime,timezone,timedelta
JST=timezone(timedelta(hours=9))
OWNER_REPO='aon-co-jp/open-sec'
TEMPLATE=Path(__file__).with_name('guard_template.py')
VERSION=re.compile(r'[0-9]{1,5}(?:\.[0-9]{1,5}){2,3}')
_V=r'v?[0-9]{1,5}(?:\.[0-9]{1,5}){1,3}'
FLOORS=re.compile(r'('+_V+r')(?: \(<[0-9.]+\))?(?: / ≥?('+_V+r')(?: \(<[0-9.]+\))?)*')
def floors(text):
    """Fixed versions in a floor text: '1.2.3' or '0.11.6 (<0.12) / ≥0.12.1'. Empty list when there is none."""
    text=(text or '').strip()
    if not FLOORS.fullmatch(text): return []
    return list(dict.fromkeys(v.lstrip('v') for v in re.findall(_V,re.sub(r'\(<[0-9.]+\)','',text))))
MAX_COMMITS=50
def slug(text):
    """Directory name for a language or package: same spelling as upstream, no R/r prefix."""
    if not re.fullmatch(r'[A-Za-z.][A-Za-z0-9_.+#/-]{0,78}',text) or '..' in text: raise ValueError('name')
    return text.replace('/','-').replace('++','PlusPlus').replace('#','Sharp')
def pkg(text,kind=''):
    """Entry name: the package name with a leading R (capital) or r (lower case), e.g. lettre -> rlettre. Language runtimes keep their own name."""
    base=slug(text)
    return base if kind=='Language' else ('R' if base[0].isupper() else 'r')+base
def day(ts): return datetime.fromtimestamp(ts,JST).strftime('%Y-%m-%d')
def entries(rows,searched_at):
    """rows = render.data_rows(...). Keep resolved items: adapter tested, or a generated version check."""
    out={}
    for r in rows:
        fl=floors(r.get('floor'))
        if not fl: continue
        try: lang,name=slug(r['lang']),pkg(r['name'],r.get('kind',''))
        except ValueError: continue
        ts=r['fixed'] or searched_at
        out[(lang,name)]=dict(name=r['name'],lang=r['lang'],version=', '.join(fl),floors=fl,date=day(ts),time=int(ts),kind=r.get('kind',''),status='adapter-tested' if r['fixed'] else 'version-check',ids=sorted(r['refs']))
    return out
def url(lang,name):
    return 'https://github.com/'+OWNER_REPO+'/tree/main/ledger/'+lang+'/'+name
def raw(lang,name,file):
    """Direct download link for one file of an entry (check.py, rule.json)."""
    return 'https://raw.githubusercontent.com/'+OWNER_REPO+'/main/ledger/'+lang+'/'+name+'/'+file
ZIP='https://github.com/'+OWNER_REPO+'/archive/refs/heads/main.zip'
def write(base,found):
    """Write files; return the keys whose entry is new or changed."""
    changed=[]
    for (lang,name),e in sorted(found.items()):
        d=base/'ledger'/lang/name
        meta=json.dumps(e,ensure_ascii=False,indent=1,sort_keys=True)+'\n'
        old=(d/'entry.json').read_text(encoding='utf8') if (d/'entry.json').is_file() else None
        if old==meta: continue
        d.mkdir(parents=True,exist_ok=True)
        (d/'entry.json').write_text(meta,encoding='utf8')
        (d/'rule.json').write_text(json.dumps(dict(name=e['name'],lang=e['lang'],floors=e['floors'],ids=e['ids']),ensure_ascii=False)+'\n',encoding='utf8')
        (d/'check.py').write_bytes(TEMPLATE.read_bytes())
        if subprocess.run([sys.executable,'-I','-B','check.py','--test'],cwd=d,capture_output=True,timeout=15).returncode:
            for f in d.iterdir(): f.unlink()
            d.rmdir()
            continue
        for code in readme_i18n.T:
            (d/('README.md' if code=='en' else 'README.japan.md' if code=='ja' else 'README.'+code+'.md')).write_text(readme_i18n.readme(code,e),encoding='utf8')
        changed.append((lang,name))
    index=sorted(({k:v for k,v in e.items() if k!='ids'}|{'path':'ledger/'+l+'/'+n} for (l,n),e in found.items()),key=lambda x:(x['lang'].casefold(),x['name'].casefold()))
    (base/'ledger').mkdir(exist_ok=True)
    text=json.dumps(index,ensure_ascii=False,indent=1)+'\n'
    if not (base/'ledger/index.json').is_file() or (base/'ledger/index.json').read_text(encoding='utf8')!=text:
        (base/'ledger/index.json').write_text(text,encoding='utf8')
    return changed
def commit(base,found,changed):
    """One commit per changed entry; message = '<name> <version> (<date>)'. No push."""
    env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1')
    done=0
    # Ask git what is still uncommitted, so entries beyond MAX_COMMITS are picked up by the next run.
    dirty=subprocess.run(['git','-C',str(base),'status','--porcelain','-z','--untracked-files=all','--','ledger'],capture_output=True,env=env).stdout.decode('utf8','replace')
    paths={item[3:] for item in dirty.split('\0') if len(item)>3}
    pending=[k for k in sorted(found) if any(p.startswith('ledger/'+k[0]+'/'+k[1]+'/') for p in paths)]
    for lang,name in pending[:MAX_COMMITS]:
        e=found[(lang,name)]
        p='ledger/'+lang+'/'+name
        run=lambda *a: subprocess.run(['git','-C',str(base),*a],capture_output=True,env=env)
        if run('add','--',p,'ledger/index.json').returncode: continue
        if run('-c','user.name=Open Sec','-c','user.email=local@localhost','commit','-q','-m',f"{name} {e['version']} ({e['date']})",'--',p,'ledger/index.json').returncode==0: done+=1
    return done
if __name__=='__main__':
    import render
    import time
    args=[a for a in sys.argv[1:] if not a.startswith('--')]
    load=lambda p,d: json.loads(Path(p).read_bytes()) if p and Path(p).is_file() else d
    agg=load(args[0],dict(time=int(time.time()),expected=0,scanned=0,files=0,skipped=0,locks=0,packages={}))
    search=load(args[1] if len(args)>1 else None,dict(time=int(time.time()),rows=[]))
    verified=load(args[2] if len(args)>2 else None,{})
    base=Path(args[3] if len(args)>3 else '.')
    found=entries(render.data_rows(agg,search,verified),search.get('time') or int(time.time()))
    changed=write(base,found)
    n=commit(base,found,changed) if '--commit' in sys.argv else 0
    print('entries',len(found),'changed',len(changed),'committed',n)
