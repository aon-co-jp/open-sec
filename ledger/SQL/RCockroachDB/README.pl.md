# CockroachDB — Zapis poprawionej wersji

- Poprawiona wersja: **26.1.2, 25.4.7, 25.2.16, 24.3.30, 24.1.27, 23.2.30**
- Sprawdzono (JST): 2026-12-29
- Kategoria: SQL / Database
- Komunikaty: S-26052016
- Data publikacji komunikatu: —

1. Użycie bezpośrednie: skopiuj check.py i rule.json do jednego folderu.
2. Wywołanie z programu: uruchom `python check.py <wersja>`. Kod 0 = osiąga poprawioną wersję, 2 = niższa, 1 = nieznana lub inna gałąź.
3. Budowanie: niepotrzebne (tylko biblioteka standardowa Pythona 3.8+). Autotest: `python check.py --test`.

To zapis poprawionej wersji z oryginalnego projektu. Nie łata produktu.
