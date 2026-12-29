#!/bin/sh
# Run once as root on the VPS. VPS で root として1回だけ実行する。
set -eu
here=$(cd "$(dirname "$0")" && pwd)
for c in git python3 tar systemctl; do command -v "$c" >/dev/null || { echo "missing: $c" >&2; exit 1; }; done
install -m 755 "$here/open-sec-sync.sh" /usr/local/sbin/open-sec-sync
install -m 644 "$here/open-sec-sync.service" "$here/open-sec-sync.timer" /etc/systemd/system/
systemctl daemon-reload
/usr/local/sbin/open-sec-sync
systemctl enable --now open-sec-sync.timer open-sec-research.timer
echo "done. render/ledger timers need their inputs; see vps/README.md"
