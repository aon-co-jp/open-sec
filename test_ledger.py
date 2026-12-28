import json,subprocess,tempfile,unittest
from pathlib import Path
import ledger,render

AGG=dict(time=1767000000,expected=1,scanned=1,files=10,skipped=0,locks=1,packages={})
class Slug(unittest.TestCase):
    def test_no_r_prefix(self):
        self.assertEqual(ledger.slug('Laravel'),'Laravel')
        self.assertEqual(ledger.slug('requests'),'requests')
        self.assertEqual(ledger.slug('C++'),'CPlusPlus')
        self.assertEqual(ledger.slug('C#'),'CSharp')
    def test_rejects(self):
        for bad in ['','../x','a..b','a b','x'*80]:
            with self.assertRaises(ValueError): ledger.slug(bad)
class Entries(unittest.TestCase):
    def rows(self):
        return render.data_rows(AGG,dict(time=1767000000,rows=[]),{'lettre':1767225600})
    def test_resolved_only_and_date(self):
        found=ledger.entries(self.rows(),1767000000)
        self.assertIn(('Rust','lettre'),found)
        e=found[('Rust','lettre')]
        self.assertEqual((e['version'],e['date']),('0.11.26','2026-01-01'))
        self.assertNotIn(('PHP','Laravel'),found)   # no adapter, no version check: not resolved
    def test_write_is_idempotent_and_sorted(self):
        found=ledger.entries(self.rows(),1767000000)
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            self.assertTrue(ledger.write(base,found))
            self.assertEqual(ledger.write(base,found),[])
            idx=json.loads((base/'ledger/index.json').read_text(encoding='utf8'))
            self.assertEqual(idx,sorted(idx,key=lambda x:(x['lang'].casefold(),x['name'].casefold())))
            self.assertTrue((base/'ledger/Rust/lettre/README.japan.md').is_file())
    def test_commit_message_has_version_and_date(self):
        found=ledger.entries(self.rows(),1767000000)
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            subprocess.run(['git','init','-q','-b','main',td],check=True)
            changed=ledger.write(base,found)
            self.assertEqual(ledger.commit(base,found,changed),len(changed))
            msg=subprocess.run(['git','-C',td,'log','--format=%s'],capture_output=True,text=True).stdout.splitlines()
            self.assertIn('lettre 0.11.26 (2026-01-01)',msg)
class Page(unittest.TestCase):
    def test_sort_by_language_and_github_link(self):
        html=render.render(AGG,dict(time=1767000000,rows=[]),{'lettre':1767225600})
        self.assertIn('id="lang"',html)
        self.assertIn('--langs:',html)
        self.assertIn('https://github.com/aon-co-jp/open-sec/tree/main/ledger/Rust/lettre',html)
if __name__=='__main__': unittest.main()
