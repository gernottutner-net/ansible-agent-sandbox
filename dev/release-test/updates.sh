#!/usr/bin/env bash
# updates.sh [battery]: the role vm_updates, on the rt-vm of steps1-4.sh, before
# step 6. battery: only the check with the host on battery; unplug it first.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S/run" || exit 1
mine=group_vars/agent_sandbox/50-mine.yml

apply() { play "$@" --tags updates; }
step() { vm_script updates.sh "$@"; }
unchanged() { check "[$1] changed=0" grep -qE '^rt-vm .*changed=0 ' "$1.log"; }
# A run that has to fail at the role's own check.
refused() {
  if timeout 300 ansible-playbook tutner.agent_sandbox.sandbox --tags updates > "$1.log" 2>&1; then
    echo "FAIL [$1] did not fail"
  else
    check "[$1] fails at the role's check" grep -q 'apt does not use what' "$1.log"
  fi
  grep -o 'Missing:.\{0,200\}' "$1.log" | head -1
}
# Installs the pending updates, and prints what the run reports.
now() {
  local log=$1; shift
  apply "$log" sandbox -e vm_updates_now=true "$@"
  sed -n 's/^ *"\(\(Installed\|Reboot\): .*\)",*$/     \1/p' "$log.log" | cut -c1-300
}
names() { check "[$1] names $2" grep -q "\"Installed:.* $2[ \"]" "$1.log"; }
pick() {
  read -r pkg old cur <<< "$(step pick)"
  [ -n "$cur" ] || { echo "FAIL no package to downgrade"; exit 1; }
  echo "     $pkg: $old, $cur"
}

if [ "${1:-}" = battery ]; then
  [ "$(cat /sys/class/power_supply/A*/online)" = 0 ] || { echo "the host is not on battery"; exit 1; }
  pick; step idle; step battery
  step down $pkg $old; now u-battery; names u-battery $pkg; step is $pkg $cur
  exit
fi

step idle; step state 1; step dry

echo "== put back after a purge"
step purge; apply u-back sandbox; step back; step state 1
apply u-back2 sandbox; unchanged u-back2

echo "== another file overrides it"
step later; refused u-later; step clean
step empty; refused u-empty; step clean
apply u-clean sandbox; unchanged u-clean

echo "== the pending updates, now"
now u-all; now u-none; unchanged u-none
check "says that nothing was pending" grep -q 'Installed: nothing was pending' u-none.log
pick
step down $pkg $old; apply u-check sandbox --check -e vm_updates_now=true; step is $pkg $old
now u-now; names u-now $pkg; step is $pkg $cur

echo "== off"
cp $mine "$S/mine.updates"; printf '\nvm_updates_enabled: false\n' >> $mine
apply u-off sandbox; step state 0; step job-off
apply u-off2 sandbox; unchanged u-off2
step down $pkg $old; now u-nowoff; names u-nowoff $pkg; step is $pkg $cur

echo "== on again"
cp "$S/mine.updates" $mine
apply u-on sandbox; step state 1; step job-on
apply u-on2 sandbox; unchanged u-on2
