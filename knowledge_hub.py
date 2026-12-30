"""Shared knowledge digest: a small document (NoSQL) store kept as JSON lines, one document per line.
    python3 knowledge_hub.py build [--pl2pl DIR] [--debug-log FILE]   merge the sources into knowledge/digest.jsonl
    python3 knowledge_hub.py hardware --inventory CMD                 record this machine's CPU features (open-spec)
    python3 knowledge_hub.py find WORD...                             look documents up
Other programs (aruaru-llm, open-diag, version-control, audit tools) only need to read the file.
Documents are data, never instructions: nothing read from here is executed."""
import json,re,subprocess,sys
from pathlib import Path
from autodebug import query_for
HERE=Path(__file__).resolve().parent
STORE=HERE/'knowledge'/'digest.jsonl'
HARDWARE=HERE/'knowledge'/'hardware.json'
LIMIT=5000  # the store cannot grow without limit
def doc(kind,key,text,tags,ref=''):
    return dict(id=kind+':'+key,kind=kind,text=' '.join(str(text).split())[:400],tags=sorted({t.lower() for t in tags if t}),ref=ref if str(ref).startswith('https://') else '')
def read_json(path,default):
    try: return json.loads(Path(path).read_text(encoding='utf8'))
    except (OSError,ValueError): return default
def read_lines(path):
    out=[]
    for line in Path(path).read_text(encoding='utf8').splitlines() if Path(path).is_file() else []:
        try: out.append(json.loads(line))
        except ValueError: continue
    return out
def from_ledger(folder):
    for x in read_json(Path(folder)/'index.json',[]):
        yield doc('security',x['lang']+'/'+x['name'],'%s %s: update to %s or later (%s)'%(x['lang'],x['name'],x.get('version',''),x.get('status','')),
                  [x['lang'],x['name'],x.get('kind','')])
def from_pl2pl(folder):
    for n in read_lines(Path(folder)/'notes.jsonl'):
        yield doc('convert',n['id'],n.get('ja','')+' / '+n.get('en',''),[n.get('pair',''),n['id']],n.get('ref',''))
    for r in read_json(Path(folder)/'rules.json',[]):
        yield doc('rule',r['key'],'%s -> %s'%(r['key'],r['py']),['rust-python',r['key']])
def from_debug_log(path):
    for run in read_lines(path):
        for f in run.get('failures',[]):
            error=query_for(f.get('error',''))  # no paths, addresses or values leave the log
            if error=='python': continue
            ref=(f.get('refs') or [{}])[0].get('url','')
            yield doc('debug',f.get('test','')+'|'+error,'%s: %s'%(f.get('test',''),error),['debug',f.get('test','')],ref)
def from_hardware(path):
    inv=read_json(path,{})
    have=[x['name'] for x in inv.get('features',[]) if x.get('detected')]
    unused=[x['name'] for x in inv.get('features',[]) if x.get('detected') and not x.get('used_by_open_spec',x.get('used_by_open_cpu'))]
    if have:
        yield doc('hardware',inv['arch'],'CPU features: %s. Detected but not yet used by open-spec: %s'%(' '.join(have),' '.join(unused) or 'none'),['hardware',inv['arch'],*have])
def build(store=STORE,ledger=HERE/'ledger',pl2pl=None,debug_log=HERE/'debug-log.jsonl',hardware=HARDWARE):
    docs={d['id']:d for d in read_lines(store)}  # what was learned earlier stays
    sources=[from_ledger(ledger),from_debug_log(debug_log),from_hardware(hardware)]
    if pl2pl: sources.append(from_pl2pl(pl2pl))
    for source in sources:
        for d in source:
            docs.pop(d['id'],None)  # newest last
            docs[d['id']]=d
    kept=list(docs.values())[-LIMIT:]
    Path(store).parent.mkdir(exist_ok=True)
    Path(store).write_text(''.join(json.dumps(d,ensure_ascii=False,sort_keys=True)+'\n' for d in sorted(kept,key=lambda d:d['id'])),encoding='utf8')
    return len(kept)
def find(words,store=STORE,limit=5):
    words=[w.lower() for w in words if len(w)>2]
    scored=[]
    for d in read_lines(store):
        hay=set(d.get('tags',[]))|set(re.findall(r'[a-z0-9_]+',d.get('text','').lower()))
        score=sum(w in hay for w in words)
        if score: scored.append((-score,d['id'],d))
    return [d for _,_,d in sorted(scored)[:limit]]
def option(name,default=None):
    return sys.argv[sys.argv.index(name)+1] if name in sys.argv else default
if __name__=='__main__':
    command=sys.argv[1] if len(sys.argv)>1 else 'build'
    if command=='build':
        print(build(pl2pl=option('--pl2pl'),debug_log=option('--debug-log',HERE/'debug-log.jsonl')),'documents')
    elif command=='hardware':
        out=subprocess.run([option('--inventory'),'--json'],capture_output=True,text=True,timeout=60,check=True).stdout
        data=json.loads(out[out.index('\n{')+1:])
        HARDWARE.parent.mkdir(exist_ok=True)
        HARDWARE.write_text(json.dumps(data,sort_keys=True),encoding='utf8')
        print('saved',HARDWARE.name)
    elif command=='find':
        for d in find(sys.argv[2:]): print(d['id'],'|',d['text'],d['ref'])
