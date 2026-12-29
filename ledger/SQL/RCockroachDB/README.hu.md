# CockroachDB — Javított verzió nyilvántartása

- Javított verzió: **26.1.2, 25.4.7, 25.2.16, 24.3.30, 24.1.27, 23.2.30**
- Ellenőrzés napja (JST): 2026-12-29
- Kategória: SQL / Database
- Biztonsági közlemények: S-26052016
- Közlemény megjelenése: —

1. Közvetlen használat: másolja a check.py és a rule.json fájlt ugyanabba a mappába.
2. Hívás a programból: futtassa a `python check.py <verzió>` parancsot. Kilépési kód 0 = eléri a javított verziót, 2 = alacsonyabb, 1 = ismeretlen vagy másik ág.
3. Fordítás: nem szükséges (csak a Python 3.8+ szabványos könyvtára). Önteszt: `python check.py --test`.

Az eredeti projekt javított verzióját rögzíti. A terméket nem javítja.
