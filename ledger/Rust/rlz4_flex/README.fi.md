# lz4_flex — Korjatun version merkintä

- Korjattu versio: **0.11.6, 0.12.1**
- Tarkistettu (JST): 2026-12-29
- Luokka: Rust / Library
- Tiedotteet: RUSTSEC-2026-0041
- Tiedote julkaistu: —

1. Suora käyttö: kopioi check.py ja rule.json samaan kansioon.
2. Kutsu ohjelmasta: suorita `python check.py <versio>`. Poistumiskoodi 0 = täyttää korjatun version, 2 = sitä alempi, 1 = tuntematon tai toinen haara.
3. Rakennus: ei tarvita (vain Python 3.8+ -vakiokirjasto). Itsetesti: `python check.py --test`.

Tämä kirjaa ylävirran korjatun version. Tuotetta ei paikata.
