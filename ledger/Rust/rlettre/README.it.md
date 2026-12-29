# lettre — Scheda della versione corretta

- Versione corretta: **0.11.26**
- Verificato il (JST): 2026-12-29
- Categoria: Rust / Library
- Avvisi: RUSTSEC-2026-0665, RUSTSEC-2026-0666, RUSTSEC-2026-0667, RUSTSEC-2026-0668, RUSTSEC-2026-0669
- Avviso pubblicato: —

1. Uso diretto: copiare check.py e rule.json nella stessa cartella.
2. Chiamata dal programma: eseguire `python check.py <versione>`. Codice 0 = raggiunge la versione corretta, 2 = inferiore, 1 = sconosciuta o altro ramo.
3. Compilazione: non necessaria (solo libreria standard di Python 3.8+). Autotest: `python check.py --test`.

Registra la versione corretta a monte. Non applica patch al prodotto.
