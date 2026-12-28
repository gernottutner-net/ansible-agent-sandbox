#!/usr/bin/env bash
# refuse.sh: refused inventories change nothing, when check_inventory.yml
# changes. On the rt-vm of steps1-4.sh.
. "$(dirname "$0")/config.sh"
use_collection "$NEW"
mkdir "$S/refused" || exit 1
python3 "$RT/refuse.py" "$S/run" "$S/refused" > "$S/refused/cases" || exit 1

while read -r name tag; do
  cd "$S/refused/$name" || exit 1
  timeout 200 ansible-playbook tutner.agent_sandbox.sandbox --tags "$tag" > r.log 2>&1 </dev/null; rc=$?
  check "$name, --tags $tag: fails with changed=0" [ $rc != 0 -a -n "$(grep -E '^rt-vm .*changed=0 .*failed=1' r.log)" ]
  grep '^TASK' r.log | tail -1 | tr -d '*'
  grep -oE '"msg": .*' r.log | tail -1 | cut -c1-230
done < "$S/refused/cases"

cd "$S/run" && play refused-after sandbox
