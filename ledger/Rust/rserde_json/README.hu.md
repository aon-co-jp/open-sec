# serde_json — Javított verzió nyilvántartása

- Javított verzió: **1.0.157**
- Ellenőrzés napja (JST): 2026-12-29
- Kategória: Rust / Library
- Biztonsági közlemények: RUSTSEC-2026-0649, RUSTSEC-2026-0650, RUSTSEC-2026-0659
- Közlemény megjelenése: —

1. Közvetlen használat: másolja a check.py és a rule.json fájlt ugyanabba a mappába.
2. Hívás a programból: futtassa a `python check.py <verzió>` parancsot. Kilépési kód 0 = eléri a javított verziót, 2 = alacsonyabb, 1 = ismeretlen vagy másik ág.
3. Fordítás: nem szükséges (csak a Python 3.8+ szabványos könyvtára). Önteszt: `python check.py --test`.

Az eredeti projekt javított verzióját rögzíti. A terméket nem javítja.
