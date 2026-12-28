"""Inventory owned default branches. Read blobs only. Do not check out or execute repository content."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json,subprocess as sp,tempfile,re,hashlib,time,collections
ENV=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',GIT_LFS_SKIP_SMUDGE='1')
QUERY='query($endCursor:String){viewer{repositories(first:100,after:$endCursor,ownerAffiliations:OWNER){nodes{nameWithOwner isPrivate defaultBranchRef{target{oid}}} pageInfo{hasNextPage endCursor}}}}'
RULES={
 'dynamic-eval':rb'\b(?:eval|exec)\s*\(\s*(?:request\.|\$_(?:GET|POST|REQUEST)|params\[|input\()',
 'unsafe-deserialization':rb'\b(?:pickle\.loads?|unserialize|Marshal\.load|BinaryFormatter\.Deserialize)\s*\(',
 'legacy-buffer':rb'\b(?:gets|strcpy|strcat|sprintf)\s*\(',
 'unverified-tls':rb'\b(?:verify\s*=\s*False|danger_accept_invalid_certs\(true\)|CURLOPT_SSL_VERIFYPEER\s*,\s*false)',
 'shell-review':rb'\bshell\s*=\s*True|\b(?:popen|system|execute_command_line)\s*\(',
 'embedded-sql-review':rb'(?i:EXEC\s+SQL\s+EXECUTE\s+IMMEDIATE)',
}
PATTERNS={k:re.compile(v) for k,v in RULES.items()}
EXT=set('php phtml py pyw rb erb pm pl cbl cob cpy f for f90 f95 f03 f08 c cc cpp cxx h hpp cs fs fsx rs js ts jsx tsx java go'.split())
def cmd(args,cwd=None,timeout=180):
 return sp.check_output(args,cwd=cwd,env=ENV,timeout=timeout,stderr=sp.DEVNULL)
def inventory():
 pages=json.loads(cmd(['gh','api','graphql','--paginate','--slurp','-f','query='+QUERY]))
 if any(p.get('errors') for p in pages): raise RuntimeError('incomplete inventory')
 return [x for p in pages for x in p['data']['viewer']['repositories']['nodes']]
def scan(row,state,roots):
 name=row['nameWithOwner']
 if not re.fullmatch('[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+',name) or '..' in name: return {'state':'invalid'}
 if not row['defaultBranchRef']:return {'state':'empty'}
 oid=row['defaultBranchRef']['target']['oid']
 if not re.fullmatch('[a-f0-9]{40}',oid): return {'state':'invalid'}
 repo=name.split('/')[1]
 with tempfile.TemporaryDirectory(dir=state) as td:
  td=Path(td)
  for root in roots:
   path=root/repo
   if not (path/'.git').exists():continue
   try:
    cmd(['git','cat-file','-e',oid+'^{commit}'],path,12)
    break
   except Exception:pass
  else:
   path=td/'objects'
   cmd(['git','-c','credential.helper=','-c','credential.https://github.com.helper=!gh auth git-credential','clone','--bare','--single-branch','--no-tags','--depth=1','--filter=blob:limit=2097153','--','https://github.com/'+name+'.git',str(path)],timeout=300)
  listing=cmd(['git','ls-tree','-rlz',oid],path)
  files=[];skipped=0;links=0
  for line in listing.split(b'\0'):
   if not line:continue
   meta,file=line.split(b'\t',1)
   mode,kind,sha,size=meta.split()
   if mode not in (b'100644',b'100755'):links+=1;continue
   file=file.decode('utf8','replace')
   if file.rsplit('.',1)[-1].lower() not in EXT and file.split('/')[-1]!='Cargo.lock':continue
   if not size.isdigit() or int(size)>2097152:skipped+=1;continue
   files.append((sha,file,int(size)))
  counts=collections.Counter()
  locks=[];examples=[];total=0
  with sp.Popen(['git','cat-file','--batch'],cwd=path,env=ENV,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL) as proc:
   for sha,file,size in files:
    proc.stdin.write(sha+b'\n');proc.stdin.flush()
    header=proc.stdout.readline().split()
    if len(header)!=3: skipped+=1;continue
    raw=proc.stdout.read(int(header[2]));proc.stdout.read(1)
    if len(raw)!=size or b'\0' in raw:skipped+=1;continue
    if file.split('/')[-1]=='Cargo.lock':
     locks.append((file,raw));continue
    total+=1
    for rule,pat in PATTERNS.items():
     match=pat.search(raw)
     if match:
      counts[rule]+=1
      if len(examples)<100:examples.append([file,raw.count(b'\n',0,match.start())+1,rule])
   proc.stdin.close()
  audit={}
  for file,raw in locks:
   key=hashlib.sha256(raw).hexdigest()
   if key in audit:continue
   (td/'Cargo.lock').write_bytes(raw)
   try:
    r=sp.run(['cargo','audit','--no-fetch','--json'],cwd=td,env=ENV,timeout=60,capture_output=True)
    result=json.loads(r.stdout)
    found=[[i['package']['name'],i['advisory']['id']] for i in result['vulnerabilities']['list']]
    if r.returncode and not found: raise ValueError()
    audit[key]=found
   except Exception:audit[key]=None
  return dict(state='scanned',oid=oid,files=total,skipped=skipped,links=links,signals=counts,examples=examples,audit=audit)
def main(state,roots,seed=None):
 state.mkdir(parents=True,exist_ok=True)
 rows=json.loads(seed.read_text(encoding='utf-8-sig')) if seed else inventory()
 root=state/'latest.json'
 old=json.loads(root.read_bytes()) if root.exists() else {}
 db=cmd(['git','rev-parse','HEAD'],Path.home()/'.cargo/advisory-db').decode().strip()
 version=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
 cache=old.get('repos',{}) if old.get('db')==db and old.get('version')==version else {}
 records={}
 def task(row):
  name=row['nameWithOwner']
  prev=cache.get(name,{})
  if row['defaultBranchRef'] and prev.get('oid')==row['defaultBranchRef']['target']['oid'] and None not in prev.get('audit',{}).values():return name,prev
  try:return name,scan(row,state,roots)
  except Exception as exc:return name,dict(state=type(exc).__name__)
 with ThreadPoolExecutor(3) as pool:
  for n,(name,data) in enumerate(pool.map(task,rows),1):
   records[name]=data
   if n%10==0 or n==len(rows):
    status=collections.Counter(r['state'] for r in records.values())
    print(n,len(rows),dict(status),flush=True)
    tmp=state/'current.tmp'
    tmp.write_text(json.dumps(dict(version=version,db=db,time=int(time.time()),expected=len(rows),repos=records)))
    tmp.replace(root if n==len(rows) else state/'progress.json')
if __name__=='__main__':
 main(Path(sys.argv[1]).resolve(),[Path.cwd(),Path.cwd().parent,Path.home()/'Development'],Path(sys.argv[2]) if len(sys.argv)>2 else None)
