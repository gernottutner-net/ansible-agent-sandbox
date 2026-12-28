#!/usr/bin/env bash
# steps6-9.sh: empties the projects of step 5, then the snapshots, sandbox after
# them, and destroy. DISK=1 also runs disk.sh on the snapshot.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S/run" || exit 1
take() { play "$1" snapshot -e snapshot_action=take -e snapshot_name="$2"; }
restore() { play "$1" snapshot -e snapshot_action=restore -e snapshot_name="$2"; }
markers() { vm 'echo "ssh ok, markers: $(ls ~ | tr "\n" " ")"'; }

vm 'for d in projects .agentbox .agentbox-tokens; do
      for p in gh-s gh-p .run-gh-s .run-gh-p; do sudo rm -rf /home/agent/$d/$p; done
      echo "$d: [$(sudo ls -A /home/agent/$d 2>/dev/null)]"
    done'

take 6-base base
find "$S/run" -name '*snapshot*.yml' -printf 'state file: %P\n'
echo "state files in the collection: $(find "$S/c$NEW" -name '*-snapshot.yml' | wc -l), want 0"

vm 'touch ~/m-before && sync'
take 7-take pre-session
vm 'touch ~/m-after && sync; ls ~/m-*'
restore 7-restore1 pre-session; markers     # only m-before
restore 7-restore2 base; markers            # neither
[ -z "${DISK:-}" ] || bash "$RT/disk.sh"

play 8-sandbox sandbox
VBoxManage snapshot rt-vm list | cut -c1-60
play 9-destroy destroy --limit rt-vm -e destroy_confirm=yes
leftovers
ls ~/.cache/ansible-vbox-images
VBoxManage list vms
