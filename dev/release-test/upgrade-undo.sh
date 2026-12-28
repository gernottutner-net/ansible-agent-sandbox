#!/usr/bin/env bash
# upgrade-undo.sh: after $S/try, puts rt-vm, the configuration and the collection
# back to what upgrade.sh a left.
. "$(dirname "$0")/config.sh"
use_collection up; cd "$S/up" || exit 1
[ -d "$S/policy.try" ] || { echo "no $S/policy.try: run upgrade.sh a first"; exit 1; }
cp agentbox-update.log "$S/try.full" 2>/dev/null
ansible-galaxy collection install "git+file://$S/clone,v$OLD" --force 2>&1 | tail -1
rm -r group_vars/agent_sandbox; cp -r "$S/policy.try" group_vars/agent_sandbox
rm -f agentbox-update.log
play undo snapshot -e snapshot_action=restore -e snapshot_name=before-try
