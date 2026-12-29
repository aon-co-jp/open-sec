# lettre — Registratie van de opgeloste versie

- Opgeloste versie: **0.11.26**
- Gecontroleerd op (JST): 2026-12-29
- Categorie: Rust / Library
- Meldingen: RUSTSEC-2026-0665, RUSTSEC-2026-0666, RUSTSEC-2026-0667, RUSTSEC-2026-0668, RUSTSEC-2026-0669
- Melding gepubliceerd: —

1. Direct gebruik: kopieer check.py en rule.json naar dezelfde map.
2. Aanroep vanuit uw programma: voer `python check.py <versie>` uit. Exitcode 0 = haalt de opgeloste versie, 2 = lager, 1 = onbekend of andere tak.
3. Bouwen: niet nodig (alleen de standaardbibliotheek van Python 3.8+). Zelftest: `python check.py --test`.

Dit legt de opgeloste upstream-versie vast. Het product wordt niet gepatcht.
