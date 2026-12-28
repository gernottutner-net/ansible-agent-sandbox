#!/usr/bin/env bash
# address-off.sh: provision refuses to start a VM that is off while its address
# answers. After address.sh, which can miss it: an old entry in the host's ARP
# table keeps the address silent. rt-vm2 is only an empty registered VM here.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S/run2" || exit 1
address() { vm "sudo ip addr $1 $IP2/24 dev \$(ip -o -4 addr show to $IP | cut -d' ' -f2)"; }

vm_exists rt-vm2 && { echo "rt-vm2 exists already"; exit 1; }
ip neigh show $IP2
VBoxManage createvm --name rt-vm2 --register | head -1
address add
for i in $(seq 30); do ping -c1 -W1 $IP2 >/dev/null && break; done
echo "answers after $i tries"; ip neigh show $IP2

timeout 120 ansible-playbook tutner.agent_sandbox.provision > a4b.log 2>&1; echo "rc=$?, want 2"
grep -A2 '^fatal' a4b.log | cut -c1-450; grep '^rt-vm2' a4b.log
check "rt-vm2 still off" [ "$(vm_state rt-vm2)" = poweroff ]

address del
VBoxManage unregistervm rt-vm2 --delete
check "rt-vm2 gone" [ -z "$(vm_state rt-vm2)" ]
