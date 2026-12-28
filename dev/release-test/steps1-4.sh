#!/usr/bin/env bash
# steps1-4.sh: creates rt-vm, applies the sandbox twice, and checks it as agent.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S/run" || exit 1

play provision provision
play first sandbox
play second sandbox

echo "== step 4"
timeout 300 ssh "${SSH_OPTS[@]}" "$VM" '
  sudo tee /tmp/step4.sh >/dev/null && sudo chmod 644 /tmp/step4.sh
  sudo -iu agent bash /tmp/step4.sh </dev/null 2>&1
  sudo rm /tmp/step4.sh' < "$RT/vm/step4.sh"

echo "ssh -t ${SSH_OPTS[*]} $VM 'sudo -iu agent agentbox --no-editor gh-p'" > "$S/login.txt"
echo "To log in to Claude for step 5, run the command in $S/login.txt"
