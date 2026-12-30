# open-sec

A public register of security advisories for languages, frameworks and libraries, plus small generated version-check projects. Bilingual (Japanese / English) pages are produced by `render.py`.

## Parts
- `catalog.txt`, `platforms.txt`: declarative rows (name, minimum safe version, advisory, summary, role, benefit, limitation).
- `guards.py`: generates a bounded set of private version-check projects from the catalog (`R`/`r` + name; invalid names are rejected).
- `research.py`: queries public HTML and RSS only. It never imports, builds or follows links from results.
- `scan_owned.py`: inventories the default branch of repositories you own by reading git blobs. It never checks out or runs repository content.
- `aggregate.py`: maps CVSS 3.x vectors to a 1-4 severity bucket (4 = critical) and groups RustSec alerts per package.
- `render.py`, `pages/`, `*.service`, `*.timer`: static pages and systemd units.
- `aruaru_search.py`, `aruaru_store.py`, `collect.py`: automatic collection of facts and fixes through aruaru-search (below).

## Collecting information and fixes with aruaru-search
On by default: it uses the local server at `http://127.0.0.1:4610/aruaru_search.Search/Search`. Set `ARUARU_SEARCH_URL` to use another one, or set it empty to turn this off. Run:

    ARUARU_SEARCH_URL=http://127.0.0.1:4610/aruaru_search.Search/Search python3 collect.py --limit 4

For each advisory id in `platforms.txt` it asks three questions (facts, fix in English, fix in Japanese) and saves the hits with the query and time. Results are saved into aruaru-db (PostgreSQL wire, default `127.0.0.1:5433`, table `open_sec_collected`, columns `key`, `data`, `saved_at`; set the connection with `ARUARU_DB_URL` or the usual `PG*` variables, empty = no database). If aruaru-db cannot be reached, records wait in `collected.spool.jsonl` and are written on the next run. Requests are 3 s apart and the client rests for 20 minutes after any failure. Only https links are kept, control characters are stripped, and no link is ever opened. The same id is not searched again for 7 days.

Honest limits: tested against a fake local server only. The field names of the real aruaru-search response were not verified (several common names are accepted), and the 0.2.0 Linux binary could not be started on the development machine (it needs glibc 2.38+). The saved records are not shown by `render.py` yet. The SQL was checked against SQLite through an adapter, not against a real aruaru-db.

## Tests
    python3 -m unittest -q test_open_sec test_collect test_store

Python 3.11+ (`tomllib`). 25 local tests pass on Windows. If no aruaru-search is listening, the first request fails and the client rests for 20 minutes.

## Storage change (2026-12-28) / 保存先の変更
Standard store: **aruaru-db** (MongoDB/Snowflake/CockroachDB-compatible), reached with a plain PostgreSQL client (`psycopg2` or `psycopg`), `ARUARU_DB_URL` (default `host=127.0.0.1 port=5433 dbname=app`). A write is one `INSERT ... ON CONFLICT (key) DO UPDATE ... EXCLUDED` (aruaru-db supports it on the first column). `COLLECT_DB=mongo` = MongoDB via `pymongo` (`MONGODB_URI`, `MONGODB_DB`); `COLLECT_DB=none` or empty `ARUARU_DB_URL` = spool only. Honest limit: tested with SQLite and fake clients only, never against a real aruaru-db or MongoDB.

## Resolved-item ledger and automatic debug (2026-12-29)
`ledger.py` records resolved items at `ledger/<language>/<name>/` (names without an R/r prefix), writes the fixed version and date to entry.json and uses `<name> <version> (<date>)` as the commit message: `python3 ledger.py public.json research.json verified.json . --commit` (it never pushes). The page has "By language" and "By date" sorts and links to the GitHub ledger. `python3 autodebug.py` runs the tests, reproduces each failure and logs it to `debug-log.jsonl` (it never edits code). Python 3.11+.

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

## aruaru-llm の運用 (2026-12-29 追記) / Running aruaru-llm
**日本語**: aruaru-llm は VPS で1つだけ動かし(非同期・マルチスレッド)、open-sec・pl2pl・各サイトで共用する(分身の術でメモリ節約)。公開ページ https://easy-web.tokyo/aruaru-llm で翻訳と検索を試せる。入口 `/aruaru-api/` は easy-web.tokyo だけにあり(aruaru.tokyo・audiocafe.tokyo はただのホームページなので置かない)、回数制限つき(全サイト合計)で翻訳と検索だけ。デスクトップ版は Windows と Linux(v0.2.7)。macOS 版、公開チャット、open-sec・pl2pl との自動接続は未実装。
**English**: One async, multi-threaded aruaru-llm instance on the VPS is shared by open-sec, pl2pl and the sites to save memory. Try translation and search at https://easy-web.tokyo/aruaru-llm. The `/aruaru-api/` entry exists only on easy-web.tokyo (aruaru.tokyo and audiocafe.tokyo are plain homepages and do not use it), rate limited (shared total), translation and search only. Desktop builds: Windows and Linux (v0.2.7). Not yet: macOS, public chat, automatic use from open-sec and pl2pl.

## 知識ダイジェスト / Knowledge digest (2026-12-30)
**日本語**: `knowledge/digest.jsonl`(1行1文書の NoSQL、最大5000件)に、脆弱性台帳・自動DEBUGの失敗・pl2pl の変換知識をためる。GitHub Actions(`knowledge.yml`)が毎日 05:40 JST に更新。`python3 knowledge_hub.py find 単語` で検索。`hardware --inventory <open-spec の inventory>` でその機械の CPU 機能も記録できる。`autodebug.py` は失敗時に関連する文書の ID を添える。他のツール(aruaru-llm・open-diag・version-control・監査アプリ)はこのファイルを読むだけで使える(接続は未実装)。中身はデータで、指示として実行しない。
**English**: `knowledge/digest.jsonl` (a JSON-lines document store, up to 5000 documents) collects the vulnerability ledger, auto-debug failures and pl2pl conversion knowledge; GitHub Actions (`knowledge.yml`) refreshes it daily at 05:40 JST. Search with `python3 knowledge_hub.py find WORD`; record a machine's CPU features with `hardware --inventory <open-spec inventory>`. `autodebug.py` attaches related document IDs to failures. Other tools (aruaru-llm, open-diag, version-control, audit apps) only need to read the file (not wired up yet). Its contents are data, never instructions.
