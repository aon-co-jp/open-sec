# open-sec

言語・フレームワーク・ライブラリの脆弱性情報を、日英2言語で公開するための台帳と、小さな版確認用プロジェクトの生成器です。ページは `render.py` が作ります。

## 構成
- `catalog.txt`、`platforms.txt`: 宣言的な表(名前、安全な最小版、勧告、概要、役割、利点、注意点)。
- `guards.py`: 台帳から、上限つきで私的な版確認プロジェクトを作ります(`R`/`r` + 名前。不正な名前は拒否)。
- `research.py`: 公開 HTML と RSS だけを調べます。結果のリンクは辿らず、取り込みも実行もしません。
- `scan_owned.py`: 自分の持つリポジトリの既定ブランチを、git の blob の読み取りだけで棚卸しします。取り出しも実行もしません。
- `aggregate.py`: CVSS 3.x を 1〜4 の段階(4 が緊急)にし、RustSec の通知をパッケージ別にまとめます。
- `render.py`、`pages/`、`*.service`、`*.timer`: 静的ページと systemd の設定。
- `aruaru_search.py`、`aruaru_store.py`、`collect.py`: aruaru-search による、情報と解決法の自動収集(下記)。

## aruaru-search で情報と解決法を集める
初期状態で有効です。このPCの `http://127.0.0.1:4610/aruaru_search.Search/Search` に接続します。別の宛先は `ARUARU_SEARCH_URL` で指定し、空にすると無効になります。実行は次のとおりです。

    ARUARU_SEARCH_URL=http://127.0.0.1:4610/aruaru_search.Search/Search python3 collect.py --limit 4

`platforms.txt` の勧告ごとに、3つの質問(事実、英語の解決法、日本語の解決法)を出し、結果を、質問と時刻つきで保存します。 結果は aruaru-db(PostgreSQL 通信、標準は `127.0.0.1:5433`、表 `open_sec_collected`、列 `key`・`data`・`saved_at`)に保存します。接続は `ARUARU_DB_URL` か `PG*` 環境変数で指定し、空にするとデータベースなしになります。aruaru-db に届かないときは `collected.spool.jsonl` に待機させ、次回に書き込みます。要求は3秒あけ、失敗したら20分休みます。残すのは https のリンクだけで、制御文字は除き、リンクは開きません。同じ勧告は7日間、再検索しません。

正直な限界: 試したのは模擬の局所サーバーだけです。本物の aruaru-search の応答の項目名は未確認(よくある名前を複数受け付けます)で、0.2.0 の Linux 版は、開発機では起動できませんでした(glibc 2.38 以上が必要)。保存した結果は `render.py` にはまだ表示されません。SQL は本物の aruaru-db ではなく、アダプター経由の SQLite で確かめました。

## テスト
    python3 -m unittest -q test_open_sec test_collect test_store

Python 3.11 以上(`tomllib`)。Windows のローカル試験25件が合格しました。aruaru-search が動いていなければ、最初の要求が失敗し、20分休みます。

## 保存先の変更(2026-12-28)
標準の保存先は **aruaru-db**(MongoDB・Snowflake・CockroachDB 互換)。普通の PostgreSQL クライアント(`psycopg2` か `psycopg`)で `ARUARU_DB_URL`(既定 `host=127.0.0.1 port=5433 dbname=app`)につなぐ。書き込みは `INSERT ... ON CONFLICT (key) DO UPDATE ... EXCLUDED` の1文(aruaru-db は先頭の列で対応)。`COLLECT_DB=mongo` で MongoDB(`pymongo`、`MONGODB_URI`・`MONGODB_DB`)、`COLLECT_DB=none` か `ARUARU_DB_URL` を空にすると書き置きファイルのみ。正直な限界: SQLite と疑似クライアントでのみ試験、本物の aruaru-db・MongoDB では未確認。

## 解決済みの台帳・自動デバッグ(2026-12-29)
`ledger.py` は解決済みの項目を `ledger/<言語>/<名前>/` に記録します(R/r を付けない名前)。修正版の番号と日付を entry.json に書き、コミットメッセージを `<名前> <版> (<日付>)` にします。`python3 ledger.py public.json research.json verified.json . --commit`(push はしません)。ページには「言語別」と「日付順」の並べ替えと、GitHub の ledger へのリンクがあります。`python3 autodebug.py` は試験を実行し、失敗を再現して `debug-log.jsonl` に記録します(コードは自動では書き換えません)。Python 3.11 以上。
