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

    def test_query_keeps_module_names_only(self):
        self.assertEqual(autodebug.query_for("ModuleNotFoundError: No module named 'tomllib'"), "python ModuleNotFoundError: No module named tomllib")
        self.assertNotIn("hunter", autodebug.query_for("ValueError: bad token 'hunter' at /home/a/b.py"))

    def test_cause_search_and_repeat_count(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "test_sample.py").write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n        {}['secret/key']\n",
                encoding="utf8",
            )
            log = Path(d, "log.jsonl")
            queries = []

            def search(q, n):
                queries.append(q)
                return [{"title": "t", "url": "https://example.com/a", "snippet": "ignored"}]

            autodebug.main(str(log), Path(d), search)
            autodebug.main(str(log), Path(d), search)
            first, second = [json.loads(x)["failures"][0] for x in log.read_text(encoding="utf8").splitlines()]
            self.assertTrue(first["error"].startswith("KeyError"))
            self.assertEqual(first["where"], "test_sample.py:4")
            self.assertEqual((first["seen_before"], second["seen_before"]), (0, 1))
            self.assertEqual(queries, ["python KeyError:"])
            self.assertEqual(first["refs"], [{"title": "t", "url": "https://example.com/a"}])


if __name__ == "__main__":
    unittest.main()
