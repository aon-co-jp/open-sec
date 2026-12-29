# Django — Scheda della versione corretta

- Versione corretta: **5.2.8**
- Verificato il (JST): 2026-12-29
- Categoria: Python / Framework
- Avvisi: CVE-2025-64458
- Avviso pubblicato: —

1. Uso diretto: copiare check.py e rule.json nella stessa cartella.
2. Chiamata dal programma: eseguire `python check.py <versione>`. Codice 0 = raggiunge la versione corretta, 2 = inferiore, 1 = sconosciuta o altro ramo.
3. Compilazione: non necessaria (solo libreria standard di Python 3.8+). Autotest: `python check.py --test`.

Registra la versione corretta a monte. Non applica patch al prodotto.
