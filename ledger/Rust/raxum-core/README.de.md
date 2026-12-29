# axum-core — Eintrag zur korrigierten Version

- Korrigierte Version: **0.2.8**
- Geprüft am (JST): 2026-12-29
- Kategorie: Rust / Framework
- Hinweise: RUSTSEC-2022-0055
- Hinweis veröffentlicht: —

1. Direkte Nutzung: check.py und rule.json in denselben Ordner kopieren.
2. Aufruf aus Ihrem Programm: `python check.py <Version>` ausführen. Exit-Code 0 = erreicht die korrigierte Version, 2 = darunter, 1 = unbekannt oder anderer Zweig.
3. Build: nicht nötig (nur Python-3.8+-Standardbibliothek). Selbsttest: `python check.py --test`.

Dies hält die korrigierte Upstream-Version fest. Das Produkt wird nicht gepatcht.
