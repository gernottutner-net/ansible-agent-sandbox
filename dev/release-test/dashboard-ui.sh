#!/usr/bin/env bash
# dashboard-ui.sh: clicks through the page of agentbox-web in headless Chromium,
# with stand-ins and made-up data, no VM. Takes under a minute; needs Node 22 or
# newer. Pictures in $S/shots.
RT=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$RT/../.." && pwd)
CONF=${RT_CONF:-$REPO/local/release-test.conf}
[ -r "$CONF" ] && . "$CONF"
: "${S:?set S to a directory for the pictures}"
export S CHROMIUM=${CHROMIUM:-chromium} CHROMIUM_DIR=${CHROMIUM_DIR:-$HOME/.cache}
mkdir -p "$S/shots"; rm -f "$S/ui.url"

python3 "$RT/dashboard-ui-server.py" 110 > "$S/ui.url" 2> "$S/ui.err" & server=$!
for i in $(seq 40); do [ -s "$S/ui.url" ] && break; sleep .1; done
read -r url fake < "$S/ui.url"
timeout 100 node "$RT/dashboard-ui.mjs" "$url" "$fake" "$S/shots"; rc=$?
kill $server; head -c 600 "$S/ui.err"
exit $rc
