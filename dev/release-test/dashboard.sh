#!/usr/bin/env bash
# dashboard.sh [keep]: the page of agentbox-web against rt-vm, with two linked
# sessions, their editors and shells. keep leaves the sessions running.
. "$(dirname "$0")/config.sh"
cd "$S" || exit 1
dashboard_env 8771
export CHROMIUM=${CHROMIUM:-chromium} CHROMIUM_DIR=${CHROMIUM_DIR:-$HOME/.cache}

holds=()      # each session gets an input that stays open
for p in dl-a dl-b; do
  mkfifo "$S/in-$p"; sleep 170 > "$S/in-$p" & holds+=($!)
  ssh -tt rt-vm "stty rows 40 cols 120; sudo -iu agent agentbox --tmux $p bash" < "$S/in-$p" > "$S/tt-$p.out" 2>&1 &
done
close() { kill "${holds[@]}" 2>/dev/null; rm -f "$S/in-dl-a" "$S/in-dl-b"; }
for i in $(seq 30); do n=$(vm 'sudo -iu agent podman ps -q | wc -l'); [ "$n" = 6 ] && break; sleep 1; done
echo "containers: $n, want 6"
[ "$n" = 6 ] || { tail -3 "$S"/tt-dl-*.out; close; exit 1; }

python3 -u "$S/bin/agentbox-web" --no-open > "$S/dashboard.log" 2>&1 & web=$!
python3 -I "$RT/dashboard.py" "$S" $web; echo "dashboard.py rc=$?"
close
[ "${1:-}" = keep ] && exit
vm 'sudo -iu agent tmux kill-server'; sleep 6
echo "containers after the end: $(vm 'sudo -iu agent podman ps -aq | wc -l'), want 0"
