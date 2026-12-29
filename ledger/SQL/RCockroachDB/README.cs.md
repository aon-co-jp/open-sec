# CockroachDB — Záznam opravené verze

- Opravená verze: **26.1.2, 25.4.7, 25.2.16, 24.3.30, 24.1.27, 23.2.30**
- Zkontrolováno (JST): 2026-12-29
- Kategorie: SQL / Database
- Bezpečnostní oznámení: S-26052016
- Datum zveřejnění oznámení: —

1. Přímé použití: zkopírujte check.py a rule.json do jedné složky.
2. Volání z programu: spusťte `python check.py <verze>`. Kód 0 = dosahuje opravené verze, 2 = nižší, 1 = neznámá nebo jiná větev.
3. Sestavení: není potřeba (pouze standardní knihovna Pythonu 3.8+). Samotest: `python check.py --test`.

Zaznamenává opravenou verzi původního projektu. Produkt neopravuje.
