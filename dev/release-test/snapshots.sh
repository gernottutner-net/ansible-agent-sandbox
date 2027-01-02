#!/usr/bin/env bash
# snapshots.sh: what the playbook snapshot keeps, merges away and refuses, on the
# rt-vm of steps1-4.sh. Deletes every snapshot of rt-vm, before and after. Most
# of it runs with the VM off, where a take needs seconds; it ends with the VM on.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S/run" || exit 1
mine=group_vars/agent_sandbox/50-mine.yml
hostvars=host_vars/rt-vm.yml
failures=0

# is <name> <got> <wanted>: one line, ok or FAIL.
is() {
  if [ "$2" = "$3" ]; then echo "ok   $1"; return; fi
  echo "FAIL $1: got '$2', want '$3'"; failures=$((failures+1))
}
# snap <log> <error> <args>: runs the playbook. It has to succeed, or with an
# <error>, to fail and say that.
snap() {
  local log=s-$1 error=$2 start=$SECONDS rc got=failed; shift 2
  timeout 900 ansible-playbook tutner.agent_sandbox.snapshot --limit rt-vm "$@" > "$log.log" 2>&1 </dev/null; rc=$?
  if [ -z "$error" ]; then
    [ $rc = 0 ] && got=passed
    is "[$log] $((SECONDS-start))s" $got passed
  else
    [ $rc != 0 ] && grep -qF -- "$error" "$log.log" && got="$error"
    is "[$log] $((SECONDS-start))s, fails: $error" "$got" "$error"
  fi
}
take() { local log=$1 name=$2; shift 2; snap "$log" '' -e snapshot_action=take -e snapshot_name="$name" "$@"; }
restore() { snap "$1" '' -e snapshot_action=restore -e snapshot_name="$2"; }

list() { VBoxManage snapshot rt-vm list --machinereadable 2>/dev/null; }
# The tree in one line: a ">" per level, "*" after the current snapshot.
tree() {
  list | awk -F'="' '
    { value = substr($2, 1, length($2) - 1) }
    /^SnapshotName/ { key[++n] = $1; name[n] = value }
    /^CurrentSnapshotNode=/ { current = value }
    END { for (i = 1; i <= n; i++) {
            level = key[i]; gsub(/[^-]/, "", level); gsub(/-/, ">", level)
            printf "%s%s%s%s", (i > 1 ? " " : ""), level, name[i], (key[i] == current ? "*" : "") } }'
}
current_id() { list | sed -n 's/^CurrentSnapshotUUID="\(.*\)"/\1/p'; }
# Without the playbook: the last in the list has no children.
clean() {
  local id
  while id=$(list | sed -n 's/^SnapshotUUID[-0-9]*="\(.*\)"/\1/p' | tail -1); [ -n "$id" ]; do
    VBoxManage snapshot rt-vm delete "$id" > s-clean.log 2>&1 || { echo "FAIL cannot delete a snapshot:"; cat s-clean.log; exit 1; }
  done
  rm -f state/rt-vm-snapshot.yml      # the baseline recorded there is protected by name
}
boot_id() { vm cat /proc/sys/kernel/random/boot_id; }
answers() { is "VM on, and answers" "$(vm_state rt-vm) $(vm echo ssh)" "running ssh"; }

vm_exists rt-vm || { echo "no rt-vm: run steps1-4.sh first"; exit 1; }
cp "$mine" "$S/mine.snapshots" && cp "$hostvars" "$S/hostvars.snapshots" || exit 1
trap 'cp "$S/mine.snapshots" "$mine"; cp "$S/hostvars.snapshots" "$hostvars"' EXIT

if [ "$(vm_state rt-vm)" = running ]; then
  vm sudo systemctl poweroff
  wait_off rt-vm || wait_off rt-vm || { echo "FAIL rt-vm does not turn off"; exit 1; }
  sleep 3      # until VirtualBox has closed the VM's session
fi
clean

echo "== a pinned snapshot, and another branch"
pin='{"snapshot_pinned": ["before-upgrade"]}'
take pin1 base
take pin2 before-upgrade -e "$pin"
restore pin3 base
take pin4 test-1 -e "$pin"
is "two branches" "$(tree)" "base >before-upgrade >test-1*"
restore pin5 before-upgrade
take pin6 pre-session -e "$pin"
is "the other branch is merged away" "$(tree)" "base >before-upgrade >>pre-session*"

echo "== a name given twice"
take same1 same -e "$pin"; first=$(current_id)
take same2 same -e "$pin"
is "one is left" "$(tree)" "base >before-upgrade >>same*"
is "it is the new one" "$([ "$(current_id)" != "$first" ] && echo new)" new

echo "== snapshot_keep: 2, and a snapshot with two children"
clean
keep2='{"snapshot_keep": 2}'
take keep1 base
take keep2 fork -e "$keep2"
take keep3 left -e "$keep2"
is "two beside the baseline" "$(tree)" "base >fork >>left*"
restore keep4 fork
take keep5 right -e "$keep2"
take keep6 right-2 -e "$keep2"
is "the parent goes once one child is left" "$(tree)" "base >right >>right-2*"

clean
keep2='{"snapshot_keep": 2, "snapshot_pinned": ["left"]}'
take fork1 base
take fork2 fork -e "$keep2"
take fork3 left -e "$keep2"
restore fork4 fork
take fork5 right -e "$keep2"
take fork6 right-2 -e "$keep2"
is "with a pin, the parent of both branches stays" "$(tree)" "base >fork >>left >>right >>>right-2*"
take fork7 last
is "without the pin, both go" "$(tree)" "base >last*"

echo "== restorecurrent, and delete by ID"
snap current '' -e snapshot_action=restorecurrent
is "restorecurrent leaves the tree" "$(tree)" "base >last*"
snap delete '' -e snapshot_action=delete -e snapshot_name="$(current_id)"
is "the baseline is left" "$(tree)" "base*"

echo "== refused"
snap zero 'snapshot_keep has to be 1 or more' -e snapshot_action=take -e snapshot_name=zero -e '{"snapshot_keep": 0}'
snap nope1 "has no snapshot 'nope'" -e snapshot_action=restore -e snapshot_name=nope
snap nope2 "has no snapshot 'nope'" -e snapshot_action=delete -e snapshot_name=nope
is "nothing changed" "$(tree)" "base*"

echo "== pins in 50-mine.yml, one that YAML reads as a date, and none in host_vars"
clean
printf '\nsnapshot_pinned: [before-upgrade, 2027-01-01]\n' >> "$mine"
take vars1 base
take vars2 before-upgrade
take vars3 2027-01-01
take vars4 middle
take vars5 last
is "both pins are kept" "$(tree)" "base >before-upgrade >>2027-01-01 >>>last*"
printf '\nsnapshot_pinned: []\n' >> "$hostvars"
take vars6 final
is "the empty list in host_vars wins" "$(tree)" "base >final*"
cp "$S/mine.snapshots" "$mine"; cp "$S/hostvars.snapshots" "$hostvars"

is "the VM stayed off" "$(vm_state rt-vm)" poweroff

echo "== with the VM on"
VBoxManage startvm rt-vm --type headless > s-start.log 2>&1 || cat s-start.log
for i in $(seq 60); do vm true 2>/dev/null && break; sleep 3; done
answers
boot=$(boot_id)
snap on-nope "has no snapshot 'nope'" -e snapshot_action=restore -e snapshot_name=nope
is "a refused restore: the same boot" "$(boot_id)" "${boot:-a boot ID}"

# A VBoxManage that fails at the snapshot command named in FAIL_ON.
mkdir -p "$S/bin-vbox"
cat > "$S/bin-vbox/VBoxManage" <<F
#!/bin/sh
[ "\$1 \$2 \$3" = "snapshot rt-vm \$FAIL_ON" ] && { echo "VBoxManage: error: stand-in refuses \$FAIL_ON" >&2; exit 1; }
exec "$(command -v VBoxManage)" "\$@"
F
chmod 755 "$S/bin-vbox/VBoxManage"
path=$PATH

export FAIL_ON=take PATH=$S/bin-vbox:$path
snap on-take 'No snapshot was taken: VBoxManage: error: stand-in refuses take' \
  -e snapshot_action=take -e snapshot_name=take-fails
export PATH=$path
is "a take that fails: no snapshot" "$(tree)" "base >final*"
answers

export FAIL_ON=delete PATH=$S/bin-vbox:$path
snap on-merge 'not all others were merged away: VBoxManage: error: stand-in refuses delete' \
  -e snapshot_action=take -e snapshot_name=merge-fails
export PATH=$path
is "a merge that fails: the new snapshot is there" "$(tree)" "base >final >>merge-fails*"
answers

boot=$(boot_id)
take on-live live -e '{"snapshot_poweroff": false}'
is "snapshot_poweroff: false: the same boot" "$(boot_id)" "${boot:-a boot ID}"
is "the next take merges the leftovers away" "$(tree)" "base >live*"

clean
is "no snapshot is left" "$(tree)" ""
answers
echo "failures: $failures"
[ $failures = 0 ]
