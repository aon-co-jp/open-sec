import json,tempfile,unittest
from pathlib import Path
import knowledge_hub as hub
class HubTest(unittest.TestCase):
    def test_build_keeps_old_and_hides_paths(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);store=d/'s.jsonl';log=d/'log.jsonl'
            log.write_text(json.dumps(dict(failures=[dict(test='t.a',error="KeyError: '/home/x/secret'",refs=[dict(url='https://e.example/')])]))+'\n')
            (d/'index.json').write_text(json.dumps([dict(name='curl',lang='Linux',version='8.4.0',status='version-check')]))
            self.assertEqual(hub.build(store,d,None,log,d/'none'),2)
            self.assertNotIn('secret',store.read_text())
            log.write_text('')
            self.assertEqual(hub.build(store,d,None,log,d/'none'),2)
            self.assertEqual(hub.find(['curl'],store)[0]['id'],'security:Linux/curl')
    def test_non_https_reference_is_dropped(self):
        self.assertEqual(hub.doc('k','x','t',[],'javascript:x')['ref'],'')
if __name__=='__main__':
    unittest.main()
