import unittest

import public_seed


class SeedTest(unittest.TestCase):
    def test_skips_bad_names_and_marks_empty(self):
        rows = public_seed.seed(["ok", "../x", "-o", "empty"],
                                lookup=lambda o, n: None if n == "empty" else "a" * 40)
        self.assertEqual([r["nameWithOwner"] for r in rows], ["aon-co-jp/ok", "aon-co-jp/empty"])
        self.assertIsNone(rows[1]["defaultBranchRef"])


if __name__ == "__main__":
    unittest.main()
