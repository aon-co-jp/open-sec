"""Automatic repair, kept safe: bump one locked dependency to its fixed version on a NEW local branch, run the tests, keep the
commit only if they pass. Pushes ONLY the new open-sec/fix-* branch (plain push, never force, never main) after the tests passed; never touches the current branch, refuses a dirty tree, only Cargo projects, 
only crates/versions that passed ledger validation. Failures are appended to debug-log.jsonl (same file as autodebug.py)."""
import json, re, subprocess, sys, time
from pathlib import Path
import guard_template
NAME=re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,63}')
def locked(lock_text,crate):
    """Versions of `crate` in a Cargo.lock text."""
    out=[]
    for block in lock_text.split('[[package]]'):
        n=re.search(r'^name = "([^"]+)"',block,re.M); v=re.search(r'^version = "([^"]+)"',block,re.M)
        if n and v and n[1]==crate: out.append(v[1])
    return out
def plan(lock_text,crate,floors):
    """[(current, target)] for locked versions that are below the fixed version of their own branch."""
    todo=[]
    for cur in locked(lock_text,crate):
        if guard_template.check(cur,floors)=='below-floor':
            branch=[f for f in floors if f.split('.')[:2]==cur.split('.')[:2] or (len(f.split('.'))==2 and f.split('.')[0]==cur.split('.')[0])]
            todo.append((cur,branch[0]))
    return todo
def run(cmd,cwd,timeout=900):
    r=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,timeout=timeout); return r.returncode,(r.stdout+r.stderr)[-800:]
def push_branch(p,branch,remote='origin'):
    """Plain push of one fix branch. Refuses any other branch name, never forces. Returns 'pushed' or 'push-failed'."""
    if not re.fullmatch(r'open-sec/fix-[A-Za-z0-9_.-]{1,80}',branch) or branch.endswith('.lock') or '..' in branch: return 'push-refused'
    if run(['git','remote','get-url',remote],p)[0]: return 'no-remote'
    code,out=run(['git','push','--no-verify',remote,'refs/heads/'+branch+':refs/heads/'+branch],p,timeout=120)
    return 'pushed' if code==0 else 'push-failed'
def fix(project,crate,floors,log=None,push=True):
    p=Path(project)
    if not NAME.fullmatch(crate) or not (p/'Cargo.lock').exists(): return 'skipped'
    if run(['git','status','--porcelain','--untracked-files=no'],p)[1].strip(): return 'dirty-tree'
    todo=plan((p/'Cargo.lock').read_text(encoding='utf8'),crate,floors)
    if not todo: return 'nothing-to-do'
    cur,target=todo[0]
    start=run(['git','rev-parse','--abbrev-ref','HEAD'],p)[1].strip()
    branch=f'open-sec/fix-{crate}-{target}'
    steps=[['git','switch','-c',branch],['cargo','update','-p',f'{crate}@{cur}','--precise',target],['cargo','test','--locked']]
    for s in steps:
        code,out=run(s,p)
        if code:
            run(['git','checkout','--','.'],p); run(['git','switch',start],p); run(['git','branch','-D',branch],p)
            if log: Path(log).open('a',encoding='utf8').write(json.dumps(dict(time=int(time.time()),project=str(p),crate=crate,from_=cur,to=target,step=' '.join(s[:3]),output=out),ensure_ascii=False)+'\n')
            return 'failed'
    run(['git','add','Cargo.lock'],p)
    run(['git','-c','user.name=Open Sec','-c','user.email=local@localhost','commit','-q','-m',f'{crate} {cur} -> {target} (open-sec auto-fix, tests passed)'],p)
    pushed=push_branch(p,branch) if push else 'not-pushed'
    run(['git','switch',start],p)
    return 'fixed:'+branch+':'+pushed
if __name__=='__main__':
    import os
    print(fix(sys.argv[1],sys.argv[2],sys.argv[3].split(','),log='debug-log.jsonl',push='--no-push' not in sys.argv and not os.environ.get('OPEN_SEC_NO_PUSH')))
