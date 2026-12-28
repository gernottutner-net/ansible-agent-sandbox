#!/usr/bin/env bash
# workdir.sh <directory> new|old: a working directory for rt-vm in $S. new: made
# with init of the version under test, which also makes the SSH key; run it
# first. old: a copy of the old release's examples/, with MACs of its own.
. "$(dirname "$0")/config.sh"
set -euo pipefail
W=$S/$1
[ ! -e "$W" ] || { echo "$W exists already"; exit 1; }

if [ "$2" = new ]; then
  use_collection "$NEW"; cd "$S"
  ansible-playbook tutner.agent_sandbox.init -e dir="$W" -e vm_name=rt-vm \
    -e vm_hostonly_ip="$IP" -e vm_memory_mb=4096 </dev/null > "$S/init.log" 2>&1 ||
    { cat "$S/init.log"; exit 1; }
  sed -n '/Show what to know/,$p' "$S/init.log"
  [ -e "$KEY" ] || ssh-keygen -q -t ed25519 -N '' -f "$KEY"
  echo "== against examples/"; diff -r "$S/rel/examples" "$W" || true
else
  mkdir "$W"
  cp -r "$S"/old/examples/{ansible.cfg,inventory.yml,group_vars,host_vars} "$W/"
  mv "$W/host_vars/sandbox-vm.yml" "$W/host_vars/rt-vm.yml"
  sed -i 's/sandbox-vm:/rt-vm:/' "$W/inventory.yml"
  sed -i -e "s|~/.ssh/id_ed25519_sandbox-vm|$KEY|" -e "s/192.168.56.20/$IP/" \
    -e 's/080027A9E521/080027A9E531/' -e 's/080027A9E520/080027A9E530/' \
    -e 's/^# vm_memory_mb: 6144/vm_memory_mb: 4096/' "$W/host_vars/rt-vm.yml"
  grep -vE '^ *#|^$' "$W/host_vars/rt-vm.yml"
fi
