#!/usr/bin/env bash
# provision.sh: provision fetches the image only for a new VM. The running rt-vm
# of steps1-4.sh and a new, small rt-vm2 in one run; then rt-vm2, off, started
# with an address for the image that nothing answers at.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S" || exit 1
[ ! -e "$S/two" ] || { echo "$S/two exists already"; exit 1; }
vm_exists rt-vm2 && { echo "rt-vm2 exists already"; exit 1; }

info() {
  VBoxManage showvminfo $1 --machinereadable |
    grep -E '^(VMState|VMStateChangeTime|macaddress|nic|memory|cpus|"SATA|hostonly|UUID)'
}
boot() { vm 'cat /proc/sys/kernel/random/boot_id'; }
# results <log> <task>: on how many hosts a task ran, skipped ones left out
results() {
  awk -v t="$2" '/^TASK/{p=index($0,t)} p&&/^(ok|changed|fatal|failed)/{n++} END{print n+0}' "$1.log"
}

ansible-playbook tutner.agent_sandbox.init -e dir="$S/two" -e vm_name=rt-vm2 -e vm_hostonly_ip=$IP2 \
  -e vm_memory_mb=1024 </dev/null > two.log 2>&1 || { tail -20 two.log; exit 1; }
cd two || exit 1
sed -i "s|~/.ssh/id_ed25519_rt-vm2|$KEY|" host_vars/rt-vm2.yml
cp ../run/host_vars/rt-vm.yml host_vars/
sed -i 's/^\( *\)rt-vm2:/\1rt-vm:\n&/' inventory.yml; cat inventory.yml

info rt-vm > "$S/rt-vm.before"; before=$(boot)
play v-both provision; grep '^rt-vm' v-both.log
check "checksum list fetched once" [ "$(results v-both 'Fetch the published SHA512SUMS')" = 1 ]
check "image checked once" [ "$(results v-both 'Download the base cloud image')" = 1 ]
check "rt-vm2 runs" [ "$(vm_state rt-vm2)" = running ]
check "rt-vm neither changed nor restarted" cmp -s "$S/rt-vm.before" <(info rt-vm)
check "rt-vm: the same boot" [ -n "$before" -a "$before" = "$(boot)" ]
check "rt-vm: changed=0" grep -qE '^rt-vm .*changed=0' v-both.log

echo "== rt-vm2 off, and no image server"
timeout 20 ssh -n "${SSH_OPTS[@]}" ansible@$IP2 'sudo systemctl poweroff'; wait_off rt-vm2
check "rt-vm2 is off" [ "$(vm_state rt-vm2)" = poweroff ]
url=https://192.0.2.1/SHA512SUMS
curl -s -o /dev/null --max-time 5 $url; check "control: nothing answers at $url" [ $? != 0 ]
play v-off provision --limit rt-vm2 -e vm_image_checksum_url=$url
check "rt-vm2 runs" [ "$(vm_state rt-vm2)" = running ]
check "no download task ran" [ "$(results v-off SHA512SUMS)$(results v-off 'Download the base cloud image')" = 00 ]

play v-destroy destroy --limit rt-vm2 -e destroy_confirm=yes
check "rt-vm2 gone" [ -z "$(vm_state rt-vm2)" ]
check "rt-vm still runs" [ "$(vm_state rt-vm)" = running ]
