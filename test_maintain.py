import subprocess
import tempfile
import unittest
from pathlib import Path

import maintain as m


class FakeSink:
    def __init__(self):
        self.records = []

    def put(self, key, value):
        self.records.append(value)


def runner(args, cwd=None, timeout=0):
    if args[:2] == ["git", "clone"]:
        Path(args[-1], ".git").mkdir(parents=True)
    if "bad" in str(args[-1]) and args[0] != "git":
        return subprocess.CompletedProcess(args, 1, "", "boom")
    return subprocess.CompletedProcess(args, 0, "+diff" if args[1] == "diff" else "ok", "")


class MaintainTest(unittest.TestCase):
    def test_reports_each_repo_and_counts_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            sink = FakeSink()
            failed = m.maintain(Path(tmp), ["good", "bad", "-x"], Path("fixer.py"), False, sink, runner)
            self.assertEqual(failed, 2)
            self.assertEqual([r["status"] for r in sink.records], ["checked", "audit-error", "failed"])
            self.assertEqual((Path(tmp) / "reports/good.patch").read_text(), "+diff")


if __name__ == "__main__":
    unittest.main()
