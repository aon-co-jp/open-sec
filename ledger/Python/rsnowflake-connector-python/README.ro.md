# snowflake-connector-python — Înregistrarea versiunii corectate

- Versiune corectată: **4.8.0**
- Verificat la (JST): 2026-12-29
- Categorie: Python / Library
- Avertizări: CVE-2026-114456
- Avertizare publicată: —

1. Utilizare directă: copiați check.py și rule.json în același dosar.
2. Apel din program: rulați `python check.py <versiune>`. Cod 0 = atinge versiunea corectată, 2 = sub ea, 1 = necunoscută sau altă ramură.
3. Compilare: nu este necesară (doar biblioteca standard Python 3.8+). Autotest: `python check.py --test`.

Înregistrează versiunea corectată din amonte. Nu corectează produsul.
