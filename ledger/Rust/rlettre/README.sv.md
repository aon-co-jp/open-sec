# lettre — Post om rättad version

- Rättad version: **0.11.26**
- Kontrollerad (JST): 2026-12-29
- Kategori: Rust / Library
- Säkerhetsmeddelanden: RUSTSEC-2026-0665, RUSTSEC-2026-0666, RUSTSEC-2026-0667, RUSTSEC-2026-0668, RUSTSEC-2026-0669
- Meddelande publicerat: —

1. Direkt användning: kopiera check.py och rule.json till samma mapp.
2. Anrop från ditt program: kör `python check.py <version>`. Slutkod 0 = når den rättade versionen, 2 = lägre, 1 = okänd eller annan gren.
3. Bygge: behövs inte (endast Python 3.8+ standardbibliotek). Självtest: `python check.py --test`.

Detta registrerar den rättade versionen uppströms. Produkten patchas inte.
