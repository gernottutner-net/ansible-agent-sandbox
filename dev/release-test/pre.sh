#!/usr/bin/env bash
# pre.sh: before step 1. Installs the commit under test and the old release
# apart, checks the install and what needs no VM, and makes the two working
# directories: run for steps 1 to 9, up for the upgrade.
. "$(dirname "$0")/config.sh"
set -uo pipefail
cd "$SRC" || exit 1
mkdir "$S/rel" "$S/old" || exit 1

git archive "$COMMIT" | tar x -C "$S/rel"
sed -i "s/^version: .*/version: $NEW/" "$S/rel/galaxy.yml"
git archive "v$OLD" | tar x -C "$S/old"
ansible-galaxy collection install "$S/rel" -p "$S/c$NEW" --force 2>&1 | tail -1 &
ansible-galaxy collection install "$S/old" -p "$S/c$OLD" --force 2>&1 | tail -1 &
wait

echo "== the install against the commit"
C=$S/c$NEW/ansible_collections/tutner/agent_sandbox
for d in roles playbooks meta examples; do check "$d identical" diff -r "$S/rel/$d" "$C/$d"; done
extra=$(ls -A "$C" | grep -vxE 'CHANGES.md|LICENSE|README.md|docs|examples|meta|playbooks|roles|FILES.json|MANIFEST.json')
check "nothing else at its top level $extra" [ -z "$extra" ]
git diff --stat "v$OLD" "$COMMIT" -- roles playbooks

echo "== without a VM"
for t in "$S"/rel/dev/tests/test-*.py; do
  (echo "$(basename "$t"): $(cd "$S/rel" && python3 "$t" 2>&1 | tail -1)") &
done
wait
use_collection "$NEW"
for p in "$C"/playbooks/*.yml; do
  p=$(basename "$p" .yml)
  (cd "$S/rel/examples" && export ANSIBLE_LOG_PATH=/dev/null
   check "syntax $p" ansible-playbook -i inventory.yml "tutner.agent_sandbox.$p" --syntax-check > "$S/syntax-$p.log" 2>&1
   tail -1 "$S/syntax-$p.log") &
done
wait

bash "$RT/workdir.sh" run new
bash "$RT/workdir.sh" up old
