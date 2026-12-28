#!/usr/bin/env bash
# dashboard-off.sh: after "dashboard.sh keep". Ends the sessions, turns rt-vm
# off, checks that the dashboard says so, and turns it on again.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S/run" || exit 1
vm 'sudo -iu agent tmux kill-server'
for i in $(seq 15); do n=$(vm 'sudo -iu agent podman ps -aq | wc -l'); [ "$n" = 0 ] && break; sleep 1; done
echo "containers after the end: $n, want 0"
vm 'for p in dl-a dl-b; do
      sudo rm -rf /home/agent/{projects,.agentbox,.agentbox-editor}/$p /home/agent/{projects,.agentbox}/.run-$p
    done
    sudo ls -A /home/agent/projects /home/agent/.agentbox'
VBoxManage controlvm rt-vm acpipowerbutton; wait_off rt-vm

dashboard_env 8771
status() { curl -s -H "Authorization: Bearer $token" "http://127.0.0.1:$AGENTBOX_WEB_PORT/api/status"; }
python3 -u "$S/bin/agentbox-web" --no-open > "$S/off.log" 2>&1 & web=$!
for i in $(seq 20); do [ -s "$S/off.log" ] && break; sleep .25; done
token=$(sed -n 's/.*#\([^ ]*\) .*/\1/p' "$S/off.log")
status > /dev/null; sleep 6
status | python3 -c '
import json, sys
d = json.load(sys.stdin)
print("state:", d["virtualbox"]["state"], "reading:", d.get("reading"), "probe:", d.get("probe"))'
echo "ssh children: $(pgrep -c -P $web ssh), want 0"
kill -INT $web; wait $web; echo "dashboard rc=$?"
play d-on provision
