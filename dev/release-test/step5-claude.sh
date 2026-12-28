#!/usr/bin/env bash
# step5-claude.sh: the permanent token, through Claude in gh-p, which has to be
# logged in ($S/login.txt). Then searches for the token, and removes both.
. "$(dirname "$0")/config.sh"
: "${TEST_REPO:?set it in $CONF}"
use_collection "$NEW"; cd "$S/run" || exit 1

sed -e "s|@BRANCH@|$BRANCH|g" -e "s|@REPO@|$TEST_REPO|g" "$RT/vm/claude-task.txt" |
  timeout 400 ssh "${SSH_OPTS[@]}" "$VM" "$(cat "$RT/vm/run-claude.sh")" > "$S/claude.out" 2>&1
redact < "$S/claude.out"
echo "token prefixes in the output: $(count_tokens "$S/claude.out"), want 0"
grep -q 'claude rc=0' "$S/claude.out" || exit 1

echo "== leak search"
# The token goes into a file for grep -f, so that no command line holds it. The
# control shows that the search finds it where it belongs.
timeout 60 ssh "${SSH_OPTS[@]}" "$VM" 'sudo bash -s' <<'R'
umask 077
f=$(find /home/agent/.agentbox-tokens/gh-p -type f); p=/run/pat
sed -n 's/^password=//p' "$f" | tr -d '\n' > $p
[ -s $p ] || { echo "FAIL no token to search for"; rm $p; exit 1; }
echo "control, the token directory: $(grep -rlFf $p /home/agent/.agentbox-tokens | wc -l) file, want 1"
echo "projects and state: $(grep -rlFf $p /home/agent/projects /home/agent/.agentbox | wc -l) files, want 0," \
  "of $(find /home/agent/projects /home/agent/.agentbox -type f | wc -l)"
rm $p
R

for p in gh-s gh-p; do play "5r-$p" git_token -e project=$p -e git_token_action=remove; done
vm 'sudo ls -A /home/agent/projects/gh-s /home/agent/projects/gh-p'
