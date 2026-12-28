#!/usr/bin/env bash
# step5-cut.sh: cuts the connection of a session with a session token. The
# container and the token have to go with it.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"; export GIT_TERMINAL_PROMPT=0; cd "$S/run" || exit 1

play 5-gh-s2 git_token -e project=gh-s
state='u=$(id -u agent)
  echo "containers $(sudo -iu agent podman ps -aq | wc -l), session token files $(sudo find /run/user/$u/agentbox -type f | wc -l)"'

mkfifo "$S/in"; sleep 200 > "$S/in" & hold=$!       # an input that stays open
ssh -tt "${SSH_OPTS[@]}" "$VM" 'sudo -iu agent agentbox --no-editor gh-s bash' < "$S/in" > "$S/tt.out" 2>&1 & client=$!
for i in $(seq 15); do sleep 1; vm "$state" | grep -q "containers 1" && break; done
echo "before: $(vm "$state")"

kill -9 $client; start=$SECONDS
for i in $(seq 30); do
  now=$(vm "$state")
  [ "$now" = "containers 0, session token files 0" ] && break
  sleep 1
done
echo "after kill -9: $now, within $((SECONDS-start)) s"
check "container and token gone" [ "$now" = "containers 0, session token files 0" ]
kill $hold; rm "$S/in"
