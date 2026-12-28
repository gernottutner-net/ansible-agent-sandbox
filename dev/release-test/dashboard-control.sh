#!/usr/bin/env bash
# dashboard-control.sh: the tab "Manage & Control" against rt-vm, after
# dashboard-off.sh. Restarts the VM, and turns it off and on.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S" || exit 1
[ -x "$S/bin/agentbox-web" ] || { echo "run dashboard-setup.sh first"; exit 1; }
dashboard_env 8772

mkdir -p "$S/no-open"; rm -f "$S/opened"      # an xdg-open that only notes that it ran
printf '#!/bin/sh\necho "$@" >> "%s"\n' "$S/opened" > "$S/no-open/xdg-open"
chmod 755 "$S/no-open/xdg-open"
export PATH=$S/no-open:$PATH DISPLAY=${DISPLAY:-:0}

python3 -I -u "$RT/dashboard-control.py" "$S" "$RT/vm/lib.sh"; rc=$?
check "--no-open opened nothing" [ ! -e "$S/opened" ]
cd "$S/run" && play c-sandbox sandbox
exit $rc
