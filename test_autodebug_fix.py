import subprocess
import tempfile
import unittest
from pathlib import Path

import autodebug_fix as af


class AutoFixTest(unittest.TestCase):
    def repo(self, tmp):
        repo = Path(tmp) / "repo"
        repo.mkdir()
        (repo / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
        (repo / "test_calc.py").write_text(
            "import unittest, calc\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(calc.add(2, 3), 5)\n",
            encoding="utf-8")
        for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@e", "commit", "-qm", "x"]):
            subprocess.run(["git", "-C", str(repo), *args], check=True)
        return repo

    def test_good_fix_goes_to_a_new_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.repo(tmp)
            code = af.main(repo, lambda p: '[{"file":"calc.py","old":"a - b","new":"a + b"}]')
            self.assertEqual(code, 1)
            self.assertIn("a - b", (repo / "calc.py").read_text(encoding="utf-8"))
            branches = subprocess.run(["git", "-C", str(repo), "branch"], capture_output=True, text=True).stdout
            self.assertIn("autofix/", branches)

    def test_changing_a_test_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = af.main(self.repo(tmp), lambda p: '[{"file":"test_calc.py","old":"5","new":"-1"}]')
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
