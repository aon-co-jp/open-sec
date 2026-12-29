import json,subprocess,tempfile,unittest
from pathlib import Path
import ledger,render

AGG=dict(time=1767000000,expected=1,scanned=1,files=10,skipped=0,locks=1,packages={})
class Slug(unittest.TestCase):
    def test_r_prefix(self):
        self.assertEqual(ledger.pkg('Laravel'),'RLaravel')
        self.assertEqual(ledger.pkg('requests'),'rrequests')
        self.assertEqual(ledger.pkg('PHP','Language'),'PHP')
        self.assertEqual(ledger.slug('Laravel'),'Laravel')
        self.assertEqual(ledger.slug('C++'),'CPlusPlus')
        self.assertEqual(ledger.slug('C#'),'CSharp')
    def test_rejects(self):
        for bad in ['','../x','a..b','a b','x'*80]:
            with self.assertRaises(ValueError): ledger.slug(bad)
class Floors(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(ledger.floors('1.2.3'),['1.2.3'])
        self.assertEqual(ledger.floors('v1.2.3'),['1.2.3'])
        self.assertEqual(ledger.floors('0.11.6 (<0.12) / ≥0.12.1'),['0.11.6','0.12.1'])
        for bad in ['','—',None,'1','latest','1.2.3; rm -rf /']: self.assertEqual(ledger.floors(bad),[])
class Entries(unittest.TestCase):
    def rows(self):
        return render.data_rows(AGG,dict(time=1767000000,rows=[]),{'lettre':1767225600})
    def test_resolved_only_and_date(self):
        found=ledger.entries(self.rows(),1767000000)
        self.assertIn(('Rust','rlettre'),found)
        e=found[('Rust','rlettre')]
        self.assertEqual((e['version'],e['date']),('0.11.26','2026-01-01'))
        self.assertIn(('PHP','RLaravel'),found)     # every row with a usable floor gets a version check
        self.assertNotIn(('C','glibc'),found)      # no numeric floor: nothing honest to check
        self.assertEqual(found[('Rust','rlz4_flex')]['floors'],['0.11.6','0.12.1'])
    def test_write_is_idempotent_and_sorted(self):
        found=ledger.entries(self.rows(),1767000000)
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            self.assertTrue(ledger.write(base,found))
            self.assertEqual(ledger.write(base,found),[])
            idx=json.loads((base/'ledger/index.json').read_text(encoding='utf8'))
            self.assertEqual(idx,sorted(idx,key=lambda x:(x['lang'].casefold(),x['name'].casefold())))
            self.assertTrue((base/'ledger/Rust/rlettre/README.japan.md').is_file())
            import subprocess,sys
            d=base/'ledger/Rust/rlz4_flex'
            self.assertEqual(subprocess.run([sys.executable,'-I','-B','check.py','0.11.5'],cwd=d,capture_output=True).returncode,2)
            self.assertEqual(subprocess.run([sys.executable,'-I','-B','check.py','0.12.1'],cwd=d,capture_output=True).returncode,0)
            self.assertEqual(subprocess.run([sys.executable,'-I','-B','check.py','0.13.0'],cwd=d,capture_output=True).returncode,1)
            self.assertEqual(len(list(d.glob('README*.md'))),30)
            self.assertIn('0.12.1',(d/'README.zh-CN.md').read_text(encoding='utf8'))
    def test_commit_message_has_version_and_date(self):
        found=ledger.entries(self.rows(),1767000000)
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            subprocess.run(['git','init','-q','-b','main',td],check=True)
            changed=ledger.write(base,found)
            self.assertEqual(ledger.commit(base,found,changed),len(changed))
            msg=subprocess.run(['git','-C',td,'log','--format=%s'],capture_output=True,text=True).stdout.splitlines()
            self.assertIn('rlettre 0.11.26 (2026-01-01)',msg)
    def test_entries_over_the_cap_are_committed_next_run(self):
        found=ledger.entries(self.rows(),1767000000)
        self.assertGreater(len(found),2)
        old=ledger.MAX_COMMITS
        ledger.MAX_COMMITS=2
        try:
            with tempfile.TemporaryDirectory() as td:
                base=Path(td)
                subprocess.run(['git','init','-q','-b','main',td],check=True)
                total=ledger.commit(base,found,ledger.write(base,found))
                self.assertEqual(total,2)
                for _ in range(len(found)):
                    total+=ledger.commit(base,found,ledger.write(base,found))
                self.assertEqual(total,len(found))
                st=subprocess.run(['git','-C',td,'status','--porcelain'],capture_output=True,text=True).stdout
                self.assertEqual(st,'')
        finally:
            ledger.MAX_COMMITS=old
class Page(unittest.TestCase):
    def test_sort_by_language_and_github_link(self):
        html=render.render(AGG,dict(time=1767000000,rows=[]),{'lettre':1767225600})
        for key in ('lang','fw','ai','cmd','db','lib','priority','abc','category','done','recent'): self.assertIn('id="'+key+'"',html)
        self.assertIn('id="lang"',html)
        self.assertIn('--langs:',html)
        self.assertIn('https://github.com/aon-co-jp/open-sec/tree/main/ledger/Rust/rlettre',html)
        self.assertIn('https://raw.githubusercontent.com/aon-co-jp/open-sec/main/ledger/Rust/rlettre/check.py',html)
        self.assertIn('archive/refs/heads/main.zip',html)
if __name__=='__main__': unittest.main()

class Kinds(unittest.TestCase):
    def test_ai_library_and_framework_order(self):
        rows=render.ranks(render.data_rows(AGG,dict(time=1767000000,rows=[dict(name='numpy',lang='Python',id='GHSA-aaaa-bbbb-cccc',floor='1.26.4',affected='< 1.26.4')]),{}))
        by={r['name']:r for r in rows}
        self.assertEqual(by['numpy']['kind'],'AI Library')
        self.assertEqual(by['numpy']['ai'],0)                       # AI libraries first in the AI sort
        self.assertLess(by['Laravel']['fw'],by['requests']['fw'])   # frameworks before plain libraries
        self.assertLess(by['requests']['lib'],by['PHP']['lib'])     # libraries before language runtimes

class Bulletin(unittest.TestCase):
    def test_split_per_product(self):
        import bulletin
        rows=bulletin.rows(Path(__file__).parent)
        names={r.split('|')[0]:r.split('|') for r in rows}
        self.assertEqual(names['Snowflake-Connector-for-Python'][3],'4.8.0')
        self.assertEqual(names['Snowflake-Go-driver'][3],'2.3.0')
        self.assertGreaterEqual(len(rows),9)
        self.assertEqual(ledger.floors(names['Snowflake-ODBC-driver'][3]),['4.0.0'])
        self.assertEqual(bulletin.parse('url: http://x\nPatched Versions\n- A: 1.2.3\n','X'),[])   # only https URLs
        self.assertEqual(bulletin.parse('url: https://a.example/x\nPatched Versions\n- A b: 1.2.3; rm\n','X'),[])

class AutoFix(unittest.TestCase):
    LOCK='[[package]]\nname = "bytes"\nversion = "1.5.0"\n\n[[package]]\nname = "bytes"\nversion = "1.10.1"\n\n[[package]]\nname = "tokio"\nversion = "1.0.0"\n'
    def test_plan(self):
        import autofix
        self.assertEqual(autofix.plan(self.LOCK,'bytes',['1.5.2','1.10.5']),[('1.5.0','1.5.2'),('1.10.1','1.10.5')])
        self.assertEqual(autofix.plan(self.LOCK,'bytes',['1.11.1']),[])   # other branch: no jump to another minor
        self.assertEqual(autofix.plan(self.LOCK,'bytes',['2.0.0']),[])
        self.assertEqual(autofix.plan(self.LOCK,'serde',['1.0.0']),[])
    def test_refuses_bad_input_and_dirty_tree(self):
        import autofix,subprocess,tempfile
        self.assertEqual(autofix.fix('/nonexistent','bad name',['1.0.0']),'skipped')
        with tempfile.TemporaryDirectory() as d:
            for c in (['init','-q'],['config','user.email','a@b'],['config','user.name','a']): subprocess.run(['git']+c,cwd=d,check=True)
            (Path(d)/'Cargo.lock').write_text(self.LOCK); subprocess.run(['git','add','.'],cwd=d,check=True); subprocess.run(['git','commit','-qm','x'],cwd=d,check=True)
            (Path(d)/'Cargo.lock').write_text(self.LOCK+'\n')
            self.assertEqual(autofix.fix(d,'bytes',['1.11.1']),'dirty-tree')

class AutofixPush(unittest.TestCase):
    def test_push_only_fix_branch_to_remote(self):
        import autofix,subprocess,tempfile
        g=lambda *a,cwd:subprocess.run(['git','-c','user.name=t','-c','user.email=t@t',*a],cwd=cwd,capture_output=True,text=True,check=True)
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); remote=d/'remote.git'; work=d/'work'
            g('init','-q','--bare',str(remote),cwd=d); g('init','-q',str(work),cwd=d)
            (work/'a').write_text('x'); g('add','a',cwd=work); g('commit','-q','-m','i',cwd=work)
            g('remote','add','origin',str(remote),cwd=work)
            g('switch','-q','-c','open-sec/fix-bytes-1.5.2',cwd=work)
            self.assertEqual(autofix.push_branch(work,'open-sec/fix-bytes-1.5.2'),'pushed')
            self.assertIn('open-sec/fix-bytes-1.5.2',g('branch','-a',cwd=remote).stdout)
            for bad in ['main','master','open-sec/fix-x..y','--force','open-sec/fix-a;b']:
                self.assertEqual(autofix.push_branch(work,bad),'push-refused')
            self.assertEqual(autofix.push_branch(work,'open-sec/fix-bytes-1.5.2',remote='nowhere'),'no-remote')
