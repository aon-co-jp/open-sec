# snowflake-connector-python — 修正版の記録

- 修正版: **4.8.0**
- 確認日(JST): 2026-12-29
- 分類: Python / Library
- 通知: CVE-2026-114456
- 通知の公表日: —

1. 直接利用: check.py と rule.json を同じフォルダへ置きます。
2. 呼び出し利用: `python check.py <版>` を実行します。終了コード 0 = 修正版以上、2 = 未満、1 = 不明または別系列。
3. ビルド: 不要(Python 3.8 以上の標準ライブラリのみ)。自己試験: `python check.py --test`。

上流の修正版の記録です。製品本体は修正しません。
