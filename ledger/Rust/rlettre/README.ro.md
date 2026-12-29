# lettre — Înregistrarea versiunii corectate

- Versiune corectată: **0.11.26**
- Verificat la (JST): 2026-12-29
- Categorie: Rust / Library
- Avertizări: RUSTSEC-2026-0665, RUSTSEC-2026-0666, RUSTSEC-2026-0667, RUSTSEC-2026-0668, RUSTSEC-2026-0669
- Avertizare publicată: —

1. Utilizare directă: copiați check.py și rule.json în același dosar.
2. Apel din program: rulați `python check.py <versiune>`. Cod 0 = atinge versiunea corectată, 2 = sub ea, 1 = necunoscută sau altă ramură.
3. Compilare: nu este necesară (doar biblioteca standard Python 3.8+). Autotest: `python check.py --test`.

Înregistrează versiunea corectată din amonte. Nu corectează produsul.
