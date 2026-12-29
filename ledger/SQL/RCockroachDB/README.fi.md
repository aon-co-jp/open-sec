# CockroachDB — Korjatun version merkintä

- Korjattu versio: **26.1.2, 25.4.7, 25.2.16, 24.3.30, 24.1.27, 23.2.30**
- Tarkistettu (JST): 2026-12-29
- Luokka: SQL / Database
- Tiedotteet: S-26052016
- Tiedote julkaistu: —

1. Suora käyttö: kopioi check.py ja rule.json samaan kansioon.
2. Kutsu ohjelmasta: suorita `python check.py <versio>`. Poistumiskoodi 0 = täyttää korjatun version, 2 = sitä alempi, 1 = tuntematon tai toinen haara.
3. Rakennus: ei tarvita (vain Python 3.8+ -vakiokirjasto). Itsetesti: `python check.py --test`.

Tämä kirjaa ylävirran korjatun version. Tuotetta ei paikata.
