#!/bin/sh
# Fetch main; if it changed, test it and install only when the tests pass.
# main を取得し、変わっていれば試験して、通ったときだけ反映する。
set -eu
REPO=${REPO:-https://github.com/aon-co-jp/open-sec}
STATE=${STATE:-/var/lib/open-sec-sync}
LIB=${LIB:-/usr/local/lib/open-sec}
UNITS=${UNITS:-/etc/systemd/system}
BIN=${BIN:-/usr/local/sbin}
SYSTEMCTL=${SYSTEMCTL:-systemctl}

mkdir -p "$STATE"
[ -d "$STATE/src/.git" ] || git clone -q "$REPO" "$STATE/src"
git -C "$STATE/src" fetch -q origin main
new=$(git -C "$STATE/src" rev-parse FETCH_HEAD)
[ "$new" = "$(cat "$STATE/deployed" 2>/dev/null || true)" ] && exit 0
[ "$new" = "$(cat "$STATE/failed" 2>/dev/null || true)" ] && exit 0

tmp=$(mktemp -d)
trap 'find "$tmp" -delete' EXIT
mkdir "$tmp/tree" "$tmp/home"
git -C "$STATE/src" archive "$new" | tar -x -C "$tmp/tree"
cd "$tmp/tree"
if ! HOME="$tmp/home" python3 -B -m unittest -q test_ledger test_collect test_store; then
  echo "$new" > "$STATE/failed"
  echo "open-sec-sync: tests failed, keeping the old version ($new)" >&2
  exit 1
fi

install -d "$LIB/pages" "$LIB/bulletins"
for f in *.py *.txt; do
  case $f in test_*) ;; *) install -m 644 "$f" "$LIB/" ;; esac
done
install -m 644 pages/index.html "$LIB/pages/"
install -m 644 bulletins/* "$LIB/bulletins/"
install -m 644 *.service *.timer vps/*.service vps/*.timer "$UNITS/"
install -m 755 vps/open-sec-sync.sh "$BIN/open-sec-sync.new"
mv "$BIN/open-sec-sync.new" "$BIN/open-sec-sync"
$SYSTEMCTL daemon-reload
echo "$new" > "$STATE/deployed"
echo "open-sec-sync: installed $new"
if $SYSTEMCTL is-enabled -q open-sec-render.timer; then $SYSTEMCTL start open-sec-render.service; fi
