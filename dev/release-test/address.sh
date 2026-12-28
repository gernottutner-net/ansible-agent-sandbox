#!/usr/bin/env bash
# address.sh: init's suggestion, the addresses provision refuses, with a small
# second VM rt-vm2 beside the running rt-vm, and agentbox-remote with the ssh
# settings init prints. rt-vm answers at rt-vm2's address when a check needs it.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S" || exit 1
init() { ansible-playbook tutner.agent_sandbox.init "$@" </dev/null; }
refused() {
  ansible-playbook tutner.agent_sandbox.provision > "$1.log" 2>&1
  echo "[$1] rc=$?, want 2: $(grep '^rt-vm2' "$1.log" | tail -1)"
  grep -A12 '^fatal' "$1.log" | cut -c1-500
  echo "     rt-vm2 is [$(vm_state rt-vm2)]"
}
second() {    # second add|del: rt-vm2's address on rt-vm
  vm "sudo ip addr $1 $IP2/24 dev \$(ip -o -4 addr show to $IP | cut -d' ' -f2)"
  local i
  if [ "$1" = del ]; then
    ping -c2 -W1 $IP2 >/dev/null 2>&1 && echo "$IP2 answers" || echo "$IP2 silent"
    return
  fi
  for i in $(seq 60); do
    ping -c1 -W1 $IP2 >/dev/null 2>&1 && { echo "$IP2 answers after $i tries"; return; }
  done
  echo "FAIL $IP2 silent, a stale ARP entry?"
}

init -e dir="$S/suggested" > suggested.log 2>&1
grep -H '^vm_hostonly_ip' "$S"/suggested/host_vars/*
init -e dir="$S/run2" -e vm_name=rt-vm2 -e vm_hostonly_ip=$IP -e vm_memory_mb=1024 > init2.log 2>&1
grep 'is the address of' init2.log

cd run2 || exit 1
sed -i "s|~/.ssh/id_ed25519_rt-vm2|$KEY|" host_vars/rt-vm2.yml
refused a1-known
sed -i "s/$IP\b/$IP2/" host_vars/rt-vm2.yml
second add; refused a2-answers-new; second del
play a3-create provision
timeout 20 ssh -n "${SSH_OPTS[@]}" ansible@$IP2 'sudo systemctl poweroff'
wait_off rt-vm2; echo "rt-vm2 is $(vm_state rt-vm2)"
second add; refused a4-answers-off; second del
play a5-start provision; echo "rt-vm2 is $(vm_state rt-vm2)"
play a6-destroy destroy --limit rt-vm2 -e destroy_confirm=yes
check "rt-vm2 gone" [ -z "$(vm_state rt-vm2)" ]

echo "== agentbox-remote"
cd "$S/run" || exit 1
play scripts update_check -e install_scripts=true -e agent_sandbox_bin_dir="$S/bin2"; ls -l "$S/bin2"
sed -n 's/^ *"       \(Host rt-vm\)",*$/\1/p; s/^ *"           \(.*\)",*$/    \1/p' "$S/init.log" > "$S/sshconfig"
cat "$S/sshconfig"
mkdir -p "$S/sshbin"
printf '#!/bin/sh\nexec /usr/bin/ssh -F "%s" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR "$@"\n' \
  "$S/sshconfig" > "$S/sshbin/ssh"
chmod +x "$S/sshbin/ssh"
export PATH=$S/sshbin:$PATH AGENTBOX_HOST=rt-vm
timeout 60 python3 "$RT/drive.py" "$S/remote.log" '' \
  "$S/bin2/agentbox-remote" --no-editor remo bash -c 'id -un; claude --version; echo "$HOME"'
tr -d '\r' < "$S/remote.log" | tail -8
timeout 30 "$S/bin2/agentbox-remote" --list; echo "list rc=$?"
vm 'sudo rmdir /home/agent/projects/remo /home/agent/.agentbox/remo
    echo "left: [$(sudo ls -A /home/agent/projects /home/agent/.agentbox)]"'
