# VPS 自動反映 / VPS auto-sync

## 日本語
VPS で root として1回だけ実行します。
```sh
git clone https://github.com/aon-co-jp/open-sec /root/open-sec-setup && sh /root/open-sec-setup/vps/setup.sh
```
以後は5分ごとに `main` を取得し、試験が通ったときだけ反映します。状態は `journalctl -u open-sec-sync` で確認します。

- `main` に push できる人は、VPS で root として任意のコードを実行できます。GitHub の2段階認証を必ず有効にしてください。
- render / ledger のタイマーは自動では有効にしません。`/var/lib/open-sec-input/{public,verified}.json`、`/var/lib/open-sec-public`、ユーザー `open-sec`、`/var/lib/open-sec-repo` が必要です。

## English
Run the command above once as root. Every 5 minutes `main` is fetched and installed only if the tests pass (`journalctl -u open-sec-sync`).
- Anyone who can push to `main` can run code as root on the VPS; keep two-factor authentication on.
- The render and ledger timers are not enabled automatically; they need the inputs, user and repository listed above.
