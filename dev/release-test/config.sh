# config.sh: settings and functions of the release test's scripts, which source it.
# What differs per release or per machine comes from a file that is not in git,
# made from example.conf. See README.md in this directory.

RT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(cd "$RT/../.." && pwd)

CONF=${RT_CONF:-$REPO/local/release-test.conf}
[ -r "$CONF" ] || { echo "no $CONF: copy $RT/example.conf there and fill it in" >&2; exit 1; }
. "$CONF"

: "${NEW:?set it in $CONF}" "${OLD:?set it in $CONF}"
: "${S:?set S to a new, empty directory for this run}"
export S

COMMIT=${COMMIT:-HEAD}                  # the commit under test
SRC=${SRC:-$REPO}                       # the repository it is in
IP=${IP:-192.168.56.30}                 # rt-vm
IP2=${IP2:-192.168.56.31}               # rt-vm2, the small second VM of some checks
KEY=$HOME/.ssh/id_ed25519_rt-vm         # the path init gives it; made by workdir.sh
BRANCH=rt${NEW//./}                     # prefix of the branches pushed to TEST_REPO
VM=ansible@$IP
SSH_OPTS=(-i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=no
          -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)

# Playbooks run from the collection in $S/c<version>, or $S/cup in the upgrade test.
use_collection() { export ANSIBLE_COLLECTIONS_PATH=$S/c$1; }

# vm <command>: on rt-vm, as the account Ansible uses.
vm() { timeout 60 ssh -n "${SSH_OPTS[@]}" "$VM" "$@"; }

# vm_script <file> <args>: a script of vm/, on rt-vm as root, with vm/lib.sh in
# front. The braces make bash read it whole before it runs: otherwise apt could
# read the rest of it from stdin.
vm_script() {
  local file=$1; shift
  { echo "{"; cat "$RT/vm/lib.sh" "$RT/vm/$file"; echo "} </dev/null"; } |
    timeout 900 ssh "${SSH_OPTS[@]}" "$VM" "sudo bash -s -- $*"
}

redact() { sed -E 's/(gh[a-z]_|github_pat_)[A-Za-z0-9_]+/<redacted>/g'; }

# Token prefixes in the given files, or in stdin: 0 is right.
count_tokens() { cat "$@" | grep -cE 'gh[a-z]_[A-Za-z0-9]{10}|github_pat_'; }

# play <log> <playbook> <args>: runs a playbook into <log>.log, prints one line,
# and ends the script if it failed.
play() {
  local log=$1 start=$SECONDS rc; shift
  timeout 900 ansible-playbook tutner.agent_sandbox."$@" > "$log.log" 2>&1; rc=$?
  echo "[$log] rc=$rc $((SECONDS-start))s $(grep '^rt-vm' "$log.log" | tail -1)"
  [ $rc = 0 ] && return
  grep -A8 -E '^(fatal|failed)' "$log.log" | cut -c1-600 | head -30 | redact
  exit 1
}

# check <name> <command>: one line, ok or FAIL.
check() { local name=$1; shift; if "$@"; then echo "ok   $name"; else echo "FAIL $name"; fi; }

vm_state() { VBoxManage showvminfo "$1" --machinereadable 2>/dev/null | sed -n 's/^VMState="\(.*\)"/\1/p'; }
vm_exists() { VBoxManage list vms | grep -q "^\"$1\" "; }
wait_off() { local i; for i in $(seq 60); do [ "$(vm_state "$1")" = poweroff ] && return; sleep 1; done; return 1; }

# What VirtualBox still knows of rt-vm.
leftovers() {
  echo "rt-vm left: VMs $(VBoxManage list vms | grep -c rt-vm)," \
    "disks $(VBoxManage list hdds | grep -c rt-vm), DVDs $(VBoxManage list dvds | grep -c rt-vm)," \
    "folder $(ls -d "$HOME/VirtualBox VMs/rt-vm" 2>/dev/null | wc -l)," \
    "build $(ls ~/.cache/ansible-vbox-build 2>/dev/null | grep -c rt-vm)"
}

# The environment agentbox-web gets: an ssh that finds rt-vm with the test's key.
dashboard_env() {
  mkdir -p "$S/ssh-rt"
  cat > "$S/ssh-rt/config" <<C
Host rt-vm
  HostName $IP
  User ansible
  IdentityFile $KEY
  IdentitiesOnly yes
  StrictHostKeyChecking no
  UserKnownHostsFile /dev/null
  LogLevel ERROR
C
  printf '#!/bin/sh\nexec /usr/bin/ssh -F "%s" "$@"\n' "$S/ssh-rt/config" > "$S/ssh-rt/ssh"
  chmod 755 "$S/ssh-rt/ssh"
  export PATH=$S/ssh-rt:$PATH AGENTBOX_HOST=rt-vm AGENTBOX_VM=rt-vm AGENTBOX_WEB_PORT=$1 AGENTBOX_DIR=$S/run
}
