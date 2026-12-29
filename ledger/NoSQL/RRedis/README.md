# Redis — Fixed version record

- Fixed version: **7.4.3, 7.2.8, 6.2.18**
- Checked on (JST): 2026-12-29
- Category: NoSQL / Database
- Advisories: CVE-2025-21605
- Advisory published: —

1. Use directly: copy check.py and rule.json together into one folder.
2. Call from your program: run `python check.py <version>`. Exit code 0 = meets the fixed version, 2 = below it, 1 = unknown or other branch.
3. Build: none needed (Python 3.8+ standard library only). Self test: `python check.py --test`.

This records the upstream fixed version. It does not patch the product.
