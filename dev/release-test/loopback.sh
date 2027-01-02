#!/usr/bin/env bash
# loopback.sh: the guest does not reach what listens only on the host's 127.0.0.1,
# through NAT's 10.0.2.2: on the rt-vm of steps1-4.sh, and on one without the
# setting, as older releases made it. Turns rt-vm off and on three times.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S/run" || exit 1
key='VBoxInternal/Devices/e1000/0/LUN#0/Config/LocalhostReachable'
port=18099

mkdir -p "$S/loopback"; echo loopback-reached > "$S/loopback/index.html"
python3 -m http.server $port --bind 127.0.0.1 --directory "$S/loopback" > /dev/null 2>&1 &
trap "kill $!" EXIT
sleep 1

# As root, whom no egress rule of the guest stops.
reached() {
  vm "sudo python3 -c 'import urllib.request as u
print(u.build_opener(u.ProxyHandler({})).open(\"http://10.0.2.2:$port/\", timeout=5).read().decode())'" 2>/dev/null |
    grep -q loopback-reached
}
not_reached() { vm true && ! reached; }
off() { vm 'sudo systemctl poweroff'; wait_off rt-vm; }
value() { VBoxManage getextradata rt-vm "$key"; }
warned() { grep -A3 "Warn that the running VM still reaches" "$1.log" | grep -q '^ok'; }

check "control: the host reaches its own server" \
  grep -q loopback-reached <(curl -s -m 5 http://127.0.0.1:$port/)

echo "== the new VM"
check "the setting is there" [ "$(value)" = "Value: 0" ]
check "not reached" not_reached
check "names resolve" vm 'getent hosts deb.debian.org > /dev/null'
play lo-same provision
check "provision again: changed=0" grep -qE '^rt-vm .*changed=0' lo-same.log

echo "== a VM without the setting"
off; VBoxManage setextradata rt-vm "$key"
# VirtualBox forgets its own "off" once its service has ended.
for i in $(seq 30); do pgrep -x VBoxSVC > /dev/null || break; sleep 1; done
VBoxManage startvm rt-vm --type headless > /dev/null
for i in $(seq 60); do vm true 2>/dev/null && break; sleep 2; done
check "control: reached" reached
play lo-on provision
check "provision sets it on the running VM" [ "$(value)" = "Value: 0" ]
check "and warns" warned lo-on
check "still reached until the VM was off" reached
off; play lo-off provision
check "off and on: not reached" not_reached
check "no warning any more" eval '! warned lo-off'
check "names resolve" vm 'getent hosts deb.debian.org > /dev/null'
