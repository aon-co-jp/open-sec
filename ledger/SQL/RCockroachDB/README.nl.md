# CockroachDB — Registratie van de opgeloste versie

- Opgeloste versie: **26.1.2, 25.4.7, 25.2.16, 24.3.30, 24.1.27, 23.2.30**
- Gecontroleerd op (JST): 2026-12-29
- Categorie: SQL / Database
- Meldingen: S-26052016
- Melding gepubliceerd: —

1. Direct gebruik: kopieer check.py en rule.json naar dezelfde map.
2. Aanroep vanuit uw programma: voer `python check.py <versie>` uit. Exitcode 0 = haalt de opgeloste versie, 2 = lager, 1 = onbekend of andere tak.
3. Bouwen: niet nodig (alleen de standaardbibliotheek van Python 3.8+). Zelftest: `python check.py --test`.

Dit legt de opgeloste upstream-versie vast. Het product wordt niet gepatcht.
