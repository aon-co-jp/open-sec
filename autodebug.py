"""One automatic debug pass: run the tests, reproduce each failure once, and record it.
It never edits code or deploys. The log (debug-log.jsonl) is what a person or an AI session reads to fix the cause.
    python3 autodebug.py [--log debug-log.jsonl]      exit 0 = all passed, 1 = something failed"""
import json,re,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
MODULES=['test_open_sec','test_collect','test_store','test_ledger']
def run(args):
    return subprocess.run([sys.executable,'-B','-m','unittest','-q',*args],cwd=HERE,capture_output=True,text=True,timeout=300)
def failing(text):
    return sorted(set(re.findall(r'^(?:FAIL|ERROR): (\S+) \(([\w.]+)\)',text,re.M)))
def main(log):
    modules=[m for m in MODULES if (HERE/(m+'.py')).is_file()]
    first=run(modules)
    entry=dict(time=int(time.time()),ok=first.returncode==0,modules=modules,failures=[])
    if first.returncode:
        for test,cls in failing(first.stderr):
            again=run([cls+'.'+test]) if '.' not in cls else run([cls+'.'+test])
            entry['failures'].append(dict(test=cls+'.'+test,reproduced=again.returncode!=0,tail=(again.stderr or first.stderr)[-600:]))
        if not entry['failures']: entry['failures'].append(dict(test='(unparsed)',reproduced=True,tail=first.stderr[-600:]))
    with open(log,'a',encoding='utf8') as f: f.write(json.dumps(entry,ensure_ascii=False)+'\n')
    print('OK' if entry['ok'] else 'FAILED: '+', '.join(x['test'] for x in entry['failures']))
    return 0 if entry['ok'] else 1
if __name__=='__main__':
    log=sys.argv[sys.argv.index('--log')+1] if '--log' in sys.argv else str(HERE/'debug-log.jsonl')
    sys.exit(main(log))
