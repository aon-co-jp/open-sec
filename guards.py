"""Generate a bounded set of private version-check projects from declarative metadata."""
import json,re,subprocess,sys,os,tempfile
from pathlib import Path
def prefix(name):
    if not re.fullmatch('[A-Za-z][A-Za-z0-9_.+#/-]{0,78}',name) or '..' in name: raise ValueError('name')
    return ('R' if name[0].isupper() else 'r')+name.replace('/','-').replace('++','PlusPlus').replace('#','Sharp')
def open_sec_generate(base,row):
    row=dict(row)
    version=row['floor'].strip()
    if re.fullmatch(r'v[0-9]+(?:[.][0-9]+){2,3}',version):
        version=version[1:]
    row['floor']=version
    name=prefix(row['name'].replace(' ', '-'))
    if not re.fullmatch(r'[0-9]{1,5}(?:\.[0-9]{1,5}){2,3}',row['floor']): return None
    base.mkdir(exist_ok=True,parents=True)
    dest=base/name
    meta={k:row[k] for k in ('name','lang','id','floor','affected')}
    if dest.exists():
        if dest.is_symlink() or not (dest/'verified.json').is_file(): return None
        return name if json.loads((dest/'verified.json').read_bytes())==meta else None
    if len(list(base.iterdir()))>=64: return None
    with tempfile.TemporaryDirectory(dir=base) as td:
        tmp=Path(td)
        work=tmp/'project'
        work.mkdir()
        (work/'rule.json').write_text(json.dumps(meta))
        template=Path(__file__).with_name('guard_template.py')
        (work/'check.py').write_bytes(template.read_bytes())
        for f,body in [('README.md','Check a three- or four-part version on one known branch. This tool does not patch the upstream product.'),('README.japan.md','指定系列の3または4要素の版番号を検査します。上流製品の修正は行いません。')]:
            (work/f).write_text('# '+name+'\n\n'+body+'\n\n    python -I -B check.py --test\n',encoding='utf8')
        def run(*args):
            return subprocess.run(args,cwd=work,timeout=15,capture_output=True,env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull))
        for _ in range(2):
            result=run(sys.executable,'-I','-B','check.py','--test')
            if result.returncode:
                replay=run(sys.executable,'-I','-B','check.py','--test')
                (base.parent/'last-debug.json').write_text(json.dumps({'name':name,'code':result.returncode,'repeat':replay.returncode,'step':'boundary-tests'}))
                return None
        (work/'verified.json').write_text(json.dumps(meta))
        for args in [('init','-q','-b','main'),('add','--','rule.json','check.py','verified.json','README.md','README.japan.md'),('-c','user.name=Open Sec','-c','user.email=local@localhost','commit','-q','-m','Verify version check')]:
            if run('git',*args).returncode: return None
        work.rename(dest)
    return name
