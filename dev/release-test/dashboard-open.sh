#!/usr/bin/env bash
# dashboard-open.sh running|closed: agentbox-web opens the page in the desktop's
# default browser, which is running or closed beforehand. Someone looks at the
# page: after 20 s its code is used a second time, and it has to close and say so.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S" || exit 1
want=${1:?running or closed}; have=closed
browser=${BROWSER_PROCESS:-firefox}
pgrep -u $UID -f "(^|/)$browser( |\$)" >/dev/null && have=running
[ "$want" = $have ] || { echo "$browser is $have, not $want"; exit 1; }
dashboard_env 8773
python3 -I "$RT/dashboard-open.py" "$S" "$want"
