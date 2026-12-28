#!/usr/bin/env bash
# step5-session.sh: tokens for gh-s and gh-p, then the session token in a shell.
# The credential helper may ask for a passphrase in a window: someone has to be
# there. Create $S/ready when they are.
. "$(dirname "$0")/config.sh"
: "${TEST_REPO:?set it in $CONF}" "${TOKENS_FILE:?set it in $CONF}"
use_collection "$NEW"; export GIT_TERMINAL_PROMPT=0; cd "$S/run" || exit 1
[ -e "$S/ready" ] || { echo "not started: touch $S/ready once someone can answer the passphrase window"; exit 1; }

grep -q '^agentbox_git_tokens' host_vars/rt-vm.yml ||
  { echo; cat "$TOKENS_FILE"; } >> host_vars/rt-vm.yml
for p in gh-s gh-p; do play "5-$p" git_token -e project=$p; done
echo "token prefixes in the logs: $(count_tokens 5-gh-s.log 5-gh-p.log), want 0"

sed -e "s|@BRANCH@|$BRANCH|g" -e "s|@REPO@|$TEST_REPO|g" "$RT/vm/session.sh" |
  timeout 200 ssh "${SSH_OPTS[@]}" "$VM" "$(cat "$RT/vm/run-session.sh")" 2>&1 | redact
