#!/usr/bin/env bash
# dashboard-setup.sh: turns on the editor and two linked projects on rt-vm, and
# installs the controller scripts into $S/bin.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; cd "$S/run" || exit 1
mine=group_vars/agent_sandbox/50-mine.yml
grep -q '^agentbox_peer_links: *$' $mine || cat >> $mine <<'Y'

# for the dashboard's check
agentbox_editor_accept_server_license: true
agentbox_peer_links:
  - { from: dl-a, to: dl-b }
  - { from: dl-b, to: dl-a }
agentbox_yolo_projects: [dl-a, dl-b]
Y
play d-sandbox sandbox --tags agentbox
play d-scripts update_check -e install_scripts=true -e agent_sandbox_bin_dir="$S/bin"
for s in "$S"/rel/examples/agentbox-*; do check "installed: ${s##*/}" cmp -s "$s" "$S/bin/${s##*/}"; done
