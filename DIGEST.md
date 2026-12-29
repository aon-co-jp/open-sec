# DIGEST — open-sec (2026-12-29)
**日本語**: 公開済みのソース(GitHub aon-co-jp/open-sec、最終 push 済みコミットは 9e7e13a)に、このPCで次を追加(ローカルのコミットのみ、push と VPS 配備は未実施):
- `ledger.py`: 解決済みの項目を `ledger/<言語>/<名前>/` に記録(**R/r を付けない名前**)。修正版の番号と日付を entry.json に書き、コミットメッセージを `<名前> <版> (<日付>)` にする。`ledger/index.json` は言語・ABC 順。`python3 ledger.py public.json research.json verified.json . --commit`。
- `render.py`: 並べ替えに「言語別」を追加、「日付順」(対応確認日)、ABC 順は従来どおり。解決済みの行から GitHub の ledger へリンク。
- `autodebug.py`: 試験を実行し、失敗したら同じ試験を再実行して再現を確認し、`debug-log.jsonl` に記録(コードは自動では書き換えない。原因の修正はこのログを読んだ人か AI が行う)。
- 既存: research.py(Google ニュース RSS・GitHub Advisory・RustSec など)、aggregate.py、render.py、systemd timer、collect.py、guards.py(R/r 付きの私的な版確認プロジェクト)。
**試験**: Python 3.11 以上で `python3 autodebug.py`(全4モジュール合格、Python 3.13)。このPCの Linux 仮想環境は 3.10 のため test_open_sec は動かない(tomllib)。
**未了**: push(認証は利用者)、VPS 配備と easy-web.tokyo/open-sec への反映(明示指示のあと、render.py は ledger.py も同じ場所に置く)、ledger の定期実行 unit、実データでの `--commit` の試運転、Google 検索の応答形式の変化への追従。
**English**: On top of the published source (GitHub aon-co-jp/open-sec; last pushed commit 9e7e13a) this PC adds, as a local commit only (not pushed or deployed): `ledger.py` (resolved items recorded at `ledger/<language>/<name>/` with **no R/r prefix**; fixed version + date in entry.json and commit message `<name> <version> (<date>)`; `ledger/index.json` in language/A–Z order), `render.py` (new "By language" sort, "By date", A–Z kept; GitHub ledger link on resolved rows), `autodebug.py` (runs the tests, re-runs each failure to confirm reproduction, logs to `debug-log.jsonl`; it never edits code — a person or AI fixes the cause from the log). Tests: all 4 modules pass on Python 3.13 (needs 3.11+). Open: push (user's credentials), VPS deploy and publishing to easy-web.tokyo/open-sec (explicit go-ahead; copy ledger.py next to render.py), a timer for the ledger, a dry run of `--commit` on real data, tracking changes in Google result formats.
**再開 / Resume**: 「F:\sandbox で再開して」→ `F:\sandbox\HANDOFF28.japan.md` の末尾。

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

## スマホ計測と作業プログラム (2026-12-30) / Phone results and worker
- 日本語: Android(A78×4+A55×4、メモリー11.2GiB)で open-cpu を実測。NEON の RAID 用計算は1コアで約4.8倍、4コアが最速(23,686 MiB/s、内積33.4 GFLOP/s)で7コアは低下。スマホに任せる仕事は4本まで。処理の優先順は PC、スマホ、クラウド(重い仕事はスマホに回さない)。作業プログラムは aruaru-llm の `experiments/pyserver/worker.py`(軽い仕事のみ、https サーバー未公開)。
- English: open-cpu measured on an Android phone (4x A78 + 4x A55, 11.2 GiB). NEON GF math is about 4.8x faster on one core; 4 threads were fastest (23,686 MiB/s, dot 33.4 GFLOP/s), 7 were slower, so use at most 4 on the phone. Priority: PC, phone, cloud (no heavy jobs on phones). Worker: aruaru-llm `experiments/pyserver/worker.py` (light jobs only; no https server published yet).

2026-12-30: `autodebug.py` の不具合を修正(Python 3.11 以上では失敗の再実行名が二重になり、常に「再現した」と記録されていた)。試験ファイルは自動で全部拾う。時間切れは記録して続行。記録は新しい200件まで。試験 `test_autodebug.py` を追加。
2026-12-30: fixed `autodebug.py` (on Python 3.11+ the rerun name was doubled, so every failure was logged as reproduced); it now discovers all test files, records timeouts, keeps the newest 200 log entries. Added `test_autodebug.py`.

2026-12-30: `autodebug.py` が原因の行・場所・過去の回数を記録。`--search` で新しい再現する失敗に aruaru-search の参考リンクを付ける(検索語からパス・値は除く)。
2026-12-30: `autodebug.py` now logs the error line, location and repeat count; `--search` attaches aruaru-search links to new reproduced failures (paths and values are stripped from the query).
