import re
import unittest
from pathlib import Path

import aggregate
import guards

HERE = Path(__file__).resolve().parent


class Severity(unittest.TestCase):
    def test_buckets(self):
        crit = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
        low = "CVSS:3.1/AV:L/AC:H/PR:H/UI:R/S:U/C:L/I:N/A:N"
        self.assertEqual(aggregate.severity(crit), 4)
        self.assertEqual(aggregate.severity(low), 1)

    def test_not_scored(self):
        self.assertEqual(aggregate.severity(""), 0)
        self.assertEqual(aggregate.severity("CVSS:4.0/AV:N"), 0)


class Prefix(unittest.TestCase):
    def test_names(self):
        self.assertEqual(guards.prefix("Laravel"), "RLaravel")
        self.assertEqual(guards.prefix("requests"), "rrequests")
        self.assertEqual(guards.prefix("C++"), "RCPlusPlus")
        self.assertEqual(guards.prefix("C#"), "RCSharp")

    def test_rejects_bad_names(self):
        for bad in ["", "1abc", "../x", "a..b", "a b", "x" * 80]:
            with self.assertRaises(ValueError):
                guards.prefix(bad)


def rows(name):
    text = (HERE / name).read_text(encoding="utf-8-sig").splitlines()
    return [r.split("|") for r in text if r.strip() and not r.startswith("#")]


class Catalog(unittest.TestCase):
    def test_catalog_rows(self):
        data = rows("catalog.txt")
        self.assertTrue(data)
        for f in data:
            self.assertEqual(len(f), 11, f[0])
            self.assertRegex(f[1], r"^\d", f[0])
            self.assertTrue(all(re.fullmatch(r"\d{4}", x) for x in f[2].split()), f[0])
            self.assertIn("/", f[3], "need ja/en pair: " + f[0])
            self.assertIn("/", f[4], "need ja/en pair: " + f[0])

    def test_platform_rows(self):
        data = rows("platforms.txt")
        self.assertTrue(data)
        for f in data:
            self.assertEqual(len(f), 10, f[0])
            self.assertRegex(f[3], r"^(\d|\u2014$)", f[0])
            self.assertTrue(f[5].startswith("https://"), f[0])
            self.assertIn("/", f[6], "need ja/en pair: " + f[0])


if __name__ == "__main__":
    unittest.main()
