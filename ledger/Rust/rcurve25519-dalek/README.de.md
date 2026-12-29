# curve25519-dalek — Eintrag zur korrigierten Version

- Korrigierte Version: **5.1.0**
- Geprüft am (JST): 2026-12-29
- Kategorie: Rust / Library
- Hinweise: RUSTSEC-2026-0620
- Hinweis veröffentlicht: —

1. Direkte Nutzung: check.py und rule.json in denselben Ordner kopieren.
2. Aufruf aus Ihrem Programm: `python check.py <Version>` ausführen. Exit-Code 0 = erreicht die korrigierte Version, 2 = darunter, 1 = unbekannt oder anderer Zweig.
3. Build: nicht nötig (nur Python-3.8+-Standardbibliothek). Selbsttest: `python check.py --test`.

Dies hält die korrigierte Upstream-Version fest. Das Produkt wird nicht gepatcht.
