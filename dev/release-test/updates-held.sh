#!/usr/bin/env bash
# updates-held.sh: vm_updates_now with an update pending and Squid held back for
# its configuration file, then with Squid alone, then after an update by hand.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S/run" || exit 1
step() { vm_script updates.sh "$@"; }
run() {
  timeout 300 ansible-playbook tutner.agent_sandbox.sandbox --tags updates -e vm_updates_now=true > "$1.log" 2>&1
  echo "[$1] rc=$? $(grep '^rt-vm' "$1.log" | tail -1)"
  grep -E '^fatal' "$1.log" | cut -c1-300
  sed -n 's/^ *"\(\(Installed\|Held back\|Reboot\): .*\)",*$/     \1/p' "$1.log" | cut -c1-300
}

for i in $(seq 40); do vm true 2>/dev/null && break; sleep 1; done
read -r pkg old cur <<< "$(step pick)"
[ -n "$cur" ] || { echo "FAIL no package to downgrade"; exit 1; }

step down $pkg $old; step oldsquid
run h-both; step is $pkg $cur
vm 'dpkg-query -W squid; sha256sum /etc/squid/squid.conf'
run h-squid
echo "== by hand"; step upgrade; run h-none
