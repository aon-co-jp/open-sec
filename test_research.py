import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import research


class Research(unittest.TestCase):
    def run_with(self, state, query, parsed=None):
        with mock.patch.object(research, 'query', query), \
             mock.patch.object(research, 'fetch', lambda url: ''), \
             mock.patch.object(research, 'parse', lambda *a: parsed), \
             mock.patch.object(research, 'open_sec_generate', lambda *a: ''), \
             mock.patch.object(research.time, 'sleep', lambda s: None):
            return research.open_sec_research(state)

    def test_all_sources_down_keeps_the_last_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            (state / 'research.json').write_text('{"rows": [1]}')
            self.assertFalse(self.run_with(state, lambda item: (item[0], None)))
            self.assertEqual((state / 'research.json').read_text(), '{"rows": [1]}')

    def test_earlier_findings_are_not_dropped(self):
        old = dict(name='pkg', lang='Python', id='GHSA-aaaa-bbbb-cccc', floor='1.2.3', affected='< 1.2.3')
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            (state / 'research.json').write_text(json.dumps({'rows': [old]}))
            self.assertTrue(self.run_with(state, lambda item: (item[0], [])))
            rows = json.loads((state / 'research.json').read_text())['rows']
            self.assertIn(old, rows)


if __name__ == '__main__':
    unittest.main()
