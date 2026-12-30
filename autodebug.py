"""One automatic debug pass: run the tests, reproduce each failure once, and record it.
It never edits code or deploys. The log (debug-log.jsonl) is what a person or an AI session reads to fix the cause.
    python3 autodebug.py [--log debug-log.jsonl] [--search]      --search: attach aruaru-search links to new failures
exit 0 = all passed, 1 = something failed"""
import json,re,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
TIMEOUT=300
KEEP=200  # the log keeps only the newest entries, so it cannot grow without limit
def run(args,cwd=HERE,timeout=TIMEOUT):
    try:
        return subprocess.run([sys.executable,'-B','-m','unittest','-q',*args],cwd=cwd,capture_output=True,text=True,timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args,124,'','timed out after %s s'%timeout)
def failing(text):
    """Dotted test ids. Python 3.11+ prints the method inside the parentheses, older versions do not."""
    found=set()
    for test,where in re.findall(r'^(?:FAIL|ERROR): (\S+) \(([\w.]+)\)',text,re.M):
        found.add(where if where==test or where.endswith('.'+test) else where+'.'+test)
    return sorted(found)
def modules_in(folder):
    return sorted(p.stem for p in Path(folder).glob('test_*.py'))
def cause(text,folder=HERE):
    """(last exception line, deepest traceback frame inside the project as 'file:line') for triage and grouping."""
    lines=re.findall(r'^([A-Za-z_][\w.]*(?:Error|Exception|Exit|Interrupt|Failure)\b.*)$',text,re.M)
    root=str(Path(folder).resolve())
    frames=[(f,n) for f,n in re.findall(r'^  File "(.+?)", line (\d+)',text,re.M) if f.startswith(root)]
    where='%s:%s'%(Path(frames[-1][0]).name,frames[-1][1]) if frames else ''
    return (lines[-1][:200] if lines else ''),where
def query_for(error):
    """A search query without paths, addresses, numbers or quoted values (nothing private leaves the machine)."""
    # module and attribute names are what makes a search useful; other quoted values are dropped
    error=re.sub(r"(No module named|has no attribute|cannot import name) '([A-Za-z_][A-Za-z_.]{0,60})'",r'\1 \2',error)
    q=re.sub(r"'[^']*'|\"[^\"]*\"|\S*[/\\]\S*|\S*@\S*|0x[0-9a-f]+|\d+",' ',error)
    return ' '.join(('python '+q).split())[:120]
def seen_before(log,failure):
    """How many earlier runs logged the same test with the same error."""
    path=Path(log)
    count=0
    for line in path.read_text(encoding='utf8').splitlines() if path.is_file() else []:
        try:
            old=json.loads(line).get('failures',[])
        except ValueError:
            continue
        count+=any(f.get('test')==failure['test'] and f.get('error')==failure['error'] for f in old)
    return count
def append(log,entry,keep=KEEP):
    path=Path(log)
    lines=path.read_text(encoding='utf8').splitlines() if path.is_file() else []
    lines.append(json.dumps(entry,ensure_ascii=False))
    path.write_text('\n'.join(lines[-keep:])+'\n',encoding='utf8')
def main(log,folder=HERE,search=None):
    modules=modules_in(folder)
    first=run(modules,folder)
    entry=dict(time=int(time.time()),ok=bool(modules) and first.returncode==0,modules=modules,failures=[])
    if not entry['ok']:
        for name in failing(first.stderr):
            again=run([name],folder)
            entry['failures'].append(dict(test=name,reproduced=again.returncode!=0,tail=(again.stderr if again.returncode else first.stderr)[-600:]))
        if not entry['failures']: entry['failures'].append(dict(test='(unparsed)',reproduced=True,tail=first.stderr[-600:]))
        for f in entry['failures']:
            f['error'],f['where']=cause(f['tail'],folder)
            f['seen_before']=seen_before(log,f)
            # reference links only for new, reproduced failures; results are untrusted text and are never executed
            if search and f['reproduced'] and f['error'] and not f['seen_before']:
                f['refs']=[dict(title=h['title'],url=h['url']) for h in search(query_for(f['error']),3)]
            if f['error']:  # what was learned before (shared digest)
                from knowledge_hub import find
                f['known']=[d['id'] for d in find(query_for(f['error']).split()[1:],limit=3)]
    append(log,entry)
    print('OK' if entry['ok'] else 'FAILED: '+', '.join(x['test'] for x in entry['failures']))
    return 0 if entry['ok'] else 1
if __name__=='__main__':
    log=sys.argv[sys.argv.index('--log')+1] if '--log' in sys.argv else str(HERE/'debug-log.jsonl')
    search=None
    if '--search' in sys.argv:
        from aruaru_search import SearchClient
        search=SearchClient().search
    sys.exit(main(log,search=search))
