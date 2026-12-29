import json
import tempfile
import unittest
from pathlib import Path

import autodebug

FLAKY = """import unittest
from pathlib import Path

class T(unittest.TestCase):
    def test_once(self):
        mark = Path(__file__).with_name("ran")
        first = not mark.exists()
        mark.write_text("x")
        self.assertFalse(first)

    def test_always(self):
        self.fail("boom")
"""


class AutoDebugTests(unittest.TestCase):
    def test_ids_with_and_without_method_name(self):
        text = "FAIL: test_a (m.C.test_a)\nERROR: test_b (m.C)\n"
        self.assertEqual(autodebug.failing(text), ["m.C.test_a", "m.C.test_b"])

    def test_flaky_failure_is_not_reported_as_reproduced(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "test_sample.py").write_text(FLAKY, encoding="utf8")
            log = Path(d, "log.jsonl")
            self.assertEqual(autodebug.main(str(log), Path(d)), 1)
            entry = json.loads(log.read_text(encoding="utf8"))
            got = {f["test"].rsplit(".", 1)[1]: f["reproduced"] for f in entry["failures"]}
            self.assertEqual(got, {"test_always": True, "test_once": False})

    def test_log_is_capped(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d, "log.jsonl")
            for i in range(5):
                autodebug.append(log, {"n": i}, keep=3)
            self.assertEqual([json.loads(x)["n"] for x in log.read_text().splitlines()], [2, 3, 4])


if __name__ == "__main__":
    unittest.main()
