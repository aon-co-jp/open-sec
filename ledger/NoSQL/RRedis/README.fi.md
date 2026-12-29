# Redis — Korjatun version merkintä

- Korjattu versio: **7.4.3, 7.2.8, 6.2.18**
- Tarkistettu (JST): 2026-12-29
- Luokka: NoSQL / Database
- Tiedotteet: CVE-2025-21605
- Tiedote julkaistu: —

1. Suora käyttö: kopioi check.py ja rule.json samaan kansioon.
2. Kutsu ohjelmasta: suorita `python check.py <versio>`. Poistumiskoodi 0 = täyttää korjatun version, 2 = sitä alempi, 1 = tuntematon tai toinen haara.
3. Rakennus: ei tarvita (vain Python 3.8+ -vakiokirjasto). Itsetesti: `python check.py --test`.

Tämä kirjaa ylävirran korjatun version. Tuotetta ei paikata.
