#!/usr/bin/env bash
# disk.sh: the VM's disk, when the role virtualbox_vm changes: before step 6, and
# again on a snapshot (DISK=1 bash steps6-9.sh).
. "$(dirname "$0")/config.sh"
dir="$HOME/VirtualBox VMs/rt-vm"
sizes() { find "$dir" -name '*.vdi' -printf '%k %P\n' | sort -k2 | awk '{printf "%s %d MB; ", $2, $1/1024} END {print ""}'; }

VBoxManage showvminfo rt-vm --machinereadable | grep -E '^"SATA-(0-0|discard-0-0)"'
grep -o 'useHostIOCache="[a-z]*"' "$dir/rt-vm.vbox" | sort | uniq -c

echo "start:   $(sizes)"
vm 'head -c 1G /dev/urandom > ~/fill && sync'
full=$(sizes); echo "written: $full"
vm 'rm ~/fill && sync'
for i in $(seq 12); do sleep 5; [ "$(sizes)" != "$full" ] && break; done
sleep 5; echo "deleted: $(sizes) after $((i*5+5)) s"
echo "Port 0 reset: $(grep -c 'Port 0 reset' "$dir/Logs/VBox.log"), want 2 per boot"
