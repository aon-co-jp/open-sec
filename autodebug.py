"""One automatic debug pass: run the tests, reproduce each failure once, and record it.
It never edits code or deploys. The log (debug-log.jsonl) is what a person or an AI session reads to fix the cause.
    python3 autodebug.py [--log debug-log.jsonl]      exit 0 = all passed, 1 = something failed"""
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
def append(log,entry,keep=KEEP):
    path=Path(log)
    lines=path.read_text(encoding='utf8').splitlines() if path.is_file() else []
    lines.append(json.dumps(entry,ensure_ascii=False))
    path.write_text('\n'.join(lines[-keep:])+'\n',encoding='utf8')
def main(log,folder=HERE):
    modules=modules_in(folder)
    first=run(modules,folder)
    entry=dict(time=int(time.time()),ok=bool(modules) and first.returncode==0,modules=modules,failures=[])
    if not entry['ok']:
        for name in failing(first.stderr):
            again=run([name],folder)
            entry['failures'].append(dict(test=name,reproduced=again.returncode!=0,tail=(again.stderr if again.returncode else first.stderr)[-600:]))
        if not entry['failures']: entry['failures'].append(dict(test='(unparsed)',reproduced=True,tail=first.stderr[-600:]))
    append(log,entry)
    print('OK' if entry['ok'] else 'FAILED: '+', '.join(x['test'] for x in entry['failures']))
    return 0 if entry['ok'] else 1
if __name__=='__main__':
    log=sys.argv[sys.argv.index('--log')+1] if '--log' in sys.argv else str(HERE/'debug-log.jsonl')
    sys.exit(main(log))
