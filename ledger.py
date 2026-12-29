"""Ledger of resolved items, kept inside this repository: ledger/<language>/<name>/ (no R/r prefix).
Each entry records the fixed version and the date; the git commit message carries both:
    <name> <version> (<YYYY-MM-DD>)
Nothing here pushes or deploys. Pushing is a separate, explicit step."""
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
def day(ts): return datetime.fromtimestamp(ts,JST).strftime('%Y-%m-%d')
def entries(rows,searched_at):
    """rows = render.data_rows(...). Keep resolved items: adapter tested, or a generated version check."""
    out={}
    for r in rows:
        fl=floors(r.get('floor'))
        if not fl: continue
        try: lang,name=slug(r['lang']),slug(r['name'])
        except ValueError: continue
        ts=r['fixed'] or searched_at
        out[(lang,name)]=dict(name=r['name'],lang=r['lang'],version=', '.join(fl),floors=fl,date=day(ts),time=int(ts),status='adapter-tested' if r['fixed'] else 'version-check',ids=sorted(r['refs']))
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
        (d/'README.md').write_text(f"# {e['name']} ({e['lang']})\n\nFixed version: **{e['version']}** — checked {e['date']} (JST).\nStatus: {e['status']}. Advisories: {', '.join(e['ids'])}.\n\nA record of an upstream fix floor. It does not patch the product.\n\nCheck a version: `python check.py <version>` (exit 0 = meets the floor). Self test: `python check.py --test`.\n",encoding='utf8')
        (d/'README.japan.md').write_text(f"# {e['name']} ({e['lang']})\n\n修正版: **{e['version']}** — 確認日 {e['date']}(JST)。\n状態: {e['status']}。通知: {', '.join(e['ids'])}。\n\n上流の修正版の記録です。製品本体は修正しません。\n\n版の確認: `python check.py <版>`(終了コード 0 = 下限を満たす)。自己試験: `python check.py --test`。\n",encoding='utf8')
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
    for lang,name in changed[:MAX_COMMITS]:
        e=found[(lang,name)]
        p='ledger/'+lang+'/'+name
        run=lambda *a: subprocess.run(['git','-C',str(base),*a],capture_output=True,env=env)
        if run('add','--',p,'ledger/index.json').returncode: continue
        if run('-c','user.name=Open Sec','-c','user.email=local@localhost','commit','-q','-m',f"{e['name']} {e['version']} ({e['date']})",'--',p,'ledger/index.json').returncode==0: done+=1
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
