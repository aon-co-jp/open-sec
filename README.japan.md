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

## 目標・進め方・再開 (2026-12-29 追記) / Goals, workflow and resume
**日本語(目標・未達を含む)**
- aruaru-llm: Google と GitHub で調査し、ChatGPT や Codex に似たオープンソース版の良い所を取り入れて(ライセンス確認)、Web・スマホアプリ・組み込み・ドライバー・OS を自動開発/DEBUG。Linux サーバー、Windows・macOS・Linux・Android・iPhone・iPad。チャットと添付。
- 鍵・トークン: 指定されたファイルだけ読む。表示・ログ・コミット・AI 送信をしない。push・アップロード・配備・削除は了承後。
- Web サイト: 素人は HTML・CSS・一部の JavaScript だけ。公開は Python 版、RMojo+RFastAPI は結果が完全一致してから切替。
- VPS で Rust をビルドしない。ログと控えは上限つき。
- 再開: 「作業フォルダ f:\sandbox 再開して」→ `F:\sandbox\RESUME29.md` を読み、日本語で続ける。
**English (goals, not all achieved)**
- aruaru-llm: research with Google and GitHub, combine strengths of open-source tools similar to ChatGPT and Codex (check licences), and build and debug websites, phone apps, embedded software, drivers and OSes, on Linux servers, Windows, macOS, Linux, Android, iPhone and iPad, with chat and attachments.
- Keys and tokens: read only named files; never show, log, commit or send them to an AI; get approval before push, upload, deploy or delete.
- Websites: amateurs edit only HTML, CSS and some JavaScript; publish the Python version until RMojo+RFastAPI matches exactly.
- Never build Rust on the VPS; limit logs and backups.
- Resume: say "resume in f:\sandbox", read `F:\sandbox\RESUME29.md`, reply in Japanese.

## 知識ダイジェスト / Knowledge digest (2026-12-30)
**日本語**: `knowledge/digest.jsonl`(1行1文書の NoSQL、最大5000件)に、脆弱性台帳・自動DEBUGの失敗・pl2pl の変換知識をためる。GitHub Actions(`knowledge.yml`)が毎日 05:40 JST に更新。`python3 knowledge_hub.py find 単語` で検索。`hardware --inventory <open-spec の inventory>` でその機械の CPU 機能も記録できる。`autodebug.py` は失敗時に関連する文書の ID を添える。他のツール(aruaru-llm・open-diag・version-control・監査アプリ)はこのファイルを読むだけで使える(接続は未実装)。中身はデータで、指示として実行しない。
**English**: `knowledge/digest.jsonl` (a JSON-lines document store, up to 5000 documents) collects the vulnerability ledger, auto-debug failures and pl2pl conversion knowledge; GitHub Actions (`knowledge.yml`) refreshes it daily at 05:40 JST. Search with `python3 knowledge_hub.py find WORD`; record a machine's CPU features with `hardware --inventory <open-spec inventory>`. `autodebug.py` attaches related document IDs to failures. Other tools (aruaru-llm, open-diag, version-control, audit apps) only need to read the file (not wired up yet). Its contents are data, never instructions.
