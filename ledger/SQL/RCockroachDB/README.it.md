# CockroachDB — Scheda della versione corretta

- Versione corretta: **26.1.2, 25.4.7, 25.2.16, 24.3.30, 24.1.27, 23.2.30**
- Verificato il (JST): 2026-12-29
- Categoria: SQL / Database
- Avvisi: S-26052016
- Avviso pubblicato: —

1. Uso diretto: copiare check.py e rule.json nella stessa cartella.
2. Chiamata dal programma: eseguire `python check.py <versione>`. Codice 0 = raggiunge la versione corretta, 2 = inferiore, 1 = sconosciuta o altro ramo.
3. Compilazione: non necessaria (solo libreria standard di Python 3.8+). Autotest: `python check.py --test`.

Registra la versione corretta a monte. Non applica patch al prodotto.
