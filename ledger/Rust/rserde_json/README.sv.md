# serde_json — Post om rättad version

- Rättad version: **1.0.157**
- Kontrollerad (JST): 2026-12-29
- Kategori: Rust / Library
- Säkerhetsmeddelanden: RUSTSEC-2026-0649, RUSTSEC-2026-0650, RUSTSEC-2026-0659
- Meddelande publicerat: —

1. Direkt användning: kopiera check.py och rule.json till samma mapp.
2. Anrop från ditt program: kör `python check.py <version>`. Slutkod 0 = når den rättade versionen, 2 = lägre, 1 = okänd eller annan gren.
3. Bygge: behövs inte (endast Python 3.8+ standardbibliotek). Självtest: `python check.py --test`.

Detta registrerar den rättade versionen uppströms. Produkten patchas inte.
