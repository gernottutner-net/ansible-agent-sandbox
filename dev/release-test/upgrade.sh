#!/usr/bin/env bash
# upgrade.sh a|b: the upgrade from OLD to NEW with agentbox-update. a creates
# rt-vm with OLD, and $S/try, to run the update by hand (upgrade-undo.sh takes
# that back; without a try, b can follow a directly). b runs the update in every
# way, the way back, and destroys rt-vm.
. "$(dirname "$0")/config.sh"
cd "$S/up" || exit 1
policy=group_vars/agent_sandbox
example=$policy/00-example.yml
mine=$policy/50-mine.yml
updater=$S/rel/examples/agentbox-update
use_collection up

part_a() {
  # NEW as a commit of a scratch clone, with galaxy.yml raised. Its tag does not
  # exist yet, so a wrapper around ansible-galaxy maps it to that commit.
  git clone -q "$SRC" "$S/clone"
  git -C "$S/clone" switch -q --detach "$(git -C "$SRC" rev-parse "$COMMIT")"
  sed -i "s/^version: .*/version: $NEW/" "$S/clone/galaxy.yml"
  git -C "$S/clone" -c commit.gpgSign=false -c user.name=t -c user.email=t@example.org commit -qam test
  mkdir "$S/bin-galaxy"
  printf '#!/bin/bash\na=("$@"); exec "%s" "${a[@]/%%,v%s/,%s}"\n' "$(command -v ansible-galaxy)" \
    "$NEW" "$(git -C "$S/clone" rev-parse HEAD)" > "$S/bin-galaxy/ansible-galaxy"
  chmod +x "$S/bin-galaxy/ansible-galaxy"
  ansible-galaxy collection install "git+file://$S/clone,v$OLD" 2>&1 | tail -1

  # values that hide a list and a single value of the example
  cat > $mine <<'Y'
---
egress_allowlist: [.debian.org, .npmjs.org, .github.com, .anthropic.com, platform.claude.com, deb.nodesource.com, .docker.io, .cloudflare.docker.com, production.cloudfront.docker.com]
sandbox_image_tag: "0.21.0-rt"
agentbox_claude_code_version: "2.1.336"
agentbox_project_packages:
  pre: {tag: "1", apt_packages: [tree]}
Y
  play provision provision
  play first sandbox
  play second sandbox

  # The update by hand, with a snapshot to come back to. The try changes the
  # settings itself, so that part b finds them as they are now.
  play trysnap snapshot -e snapshot_action=take -e snapshot_name=before-try
  cp -r $policy "$S/policy.try"
  cat > "$S/try" <<T
#!/bin/sh
cd "$S/up" || exit 1
sed -i 's/{tag: "1", apt_packages: \[tree\]}/{tag: "2", apt_packages: [tree, less]}/' $mine
ANSIBLE_COLLECTIONS_PATH="$S/cup" PATH="$S/bin-galaxy:\$PATH" \\
  AGENTBOX_UPDATE_SOURCE="git+file://$S/clone" exec "$updater" v$NEW
T
  chmod +x "$S/try"
  echo "To try the update by hand: $S/try, then bash $RT/upgrade-undo.sh"
}

# Whether the settings and the collection are as part a left them.
as_left_by_a() {
  diff -r "$S/policy.try" $policy &&
    ansible-galaxy collection list tutner.agent_sandbox | grep -qE "^tutner\.agent_sandbox +$OLD *$"
}

# What the roles leave on the VM, to compare before and after.
state() {
  vm 'sudo sh -c "cat /etc/agent-sandbox/deployed.json
        find /etc/apt/apt.conf.d /etc/agentbox /etc/squid /etc/nftables* /usr/local/bin /etc/agent-sandbox -type f |
          sort | xargs sha256sum"
      sudo -iu agent podman images --format "{{.Repository}}:{{.Tag}} {{.ID}}" | sort'
}
session() { vm 'sudo -iu agent podman ps --no-trunc -q'; }
same() { check "$1" cmp -s "$2" "$3"; }

# show <log> [lines]: the end of the screen, and what Ansible itself logged about
# each run, to compare the summary with.
show() {
  echo "line drawn $(grep -ao $'\r\033\[K  . [0-9]*:' $1.log | wc -l) times, e.g." \
    "$(grep -ao 'task [0-9]* of about[^\r]*' $1.log | tail -1 | cut -c1-90)"
  sed -E 's/.*\r\x1b\[K//; s/\r//g; s/\x1b\[[0-9;?]*[A-Za-z]//g' $1.log | tail -${2:-48} | cut -c1-200
  [ -f agentbox-update.log ] || return 0
  cp agentbox-update.log $1.full
  echo "-- log, mode $(stat -c %a agentbox-update.log): what each run changed, or where it failed"
  awk '/^==== /{print}
       /^(TASK|RUNNING HANDLER) \[/{t=$0; sub(/ \*+$/,"",t)}
       /^(changed|fatal): \[/{print "   " $1 " " t}' $1.full | cut -c1-200
}
# update <log> <answers> [option ...]
update() {
  local log=$1 answers=$2 start=$SECONDS; shift 2
  python3 "$RT/drive.py" "$S/up/$log.log" "$answers" "$updater" "v$NEW" "$@"
  echo "== $log $((SECONDS-start))s"; show $log $lines
}

part_b() {
  as_left_by_a || { echo "FAIL not as part a left it: after a try, run upgrade-undo.sh first" >&2; exit 1; }
  export PATH=$S/bin-galaxy:$PATH AGENTBOX_UPDATE_SOURCE=git+file://$S/clone
  lines=48
  cp $example "$S/example.orig"; state > "$S/state0"

  echo "== with NEW installed apart: what is due, and what sandbox would change"
  use_collection "$NEW"
  play due update_check; sed -n '/Report what/,/^TASK \[Checksum/p' due.log | cut -c1-300
  play chk sandbox --check --diff
  awk '/^(TASK|RUNNING)/{t=$0} /^changed/{print "   " t}' chk.log
  grep -E '^(\+\+\+|[-+])' chk.log | cut -c1-160
  state > "$S/state.chk"; same "VM unchanged" "$S/state0" "$S/state.chk"
  use_collection up

  echo "== an edited example, and another recipe under the old tag"
  # A release can leave the example as it was: this one then differs all the same.
  sed -i -e '/docs.ansible.com/d' -e 's/2\.1\.336/2.1.323/' \
    -e 's/^sandbox_image_tag: "0.10.0"/sandbox_image_tag: "0.9.0"/' $example
  cp $example "$S/example.edited"
  sed -i 's/\[tree\]/[tree, less]/' $mine; cp $mine "$S/mine.1"
  update noedit n; same "example untouched" $example "$S/example.edited"

  mv $policy "$S/policy.aside"; cp "$S/example.orig" $policy.yml
  update onefile ''
  rm $policy.yml; mv "$S/policy.aside" $policy
  ansible-galaxy collection list tutner.agent_sandbox | tail -1       # still OLD

  update stop y --snapshot
  check "stopped at the old tag" grep -qa 'sandbox cannot run yet' stop.log
  check "names the image" grep -qa 'localhost/agentbox-pre:0.21.0-rt-1 was built' stop.log
  state > "$S/state1"; same "VM unchanged" "$S/state0" "$S/state1"
  same "50-mine.yml unchanged" $mine "$S/mine.1"
  same "the backup is the old example" $example.*~ "$S/example.edited"

  echo "== a new tag, with a session running"
  sed -i 's/tag: "1"/tag: "2"/' $mine
  vm 'sudo -iu agent tmux new-session -d -s up "agentbox --no-editor pre bash"'
  for i in $(seq 10); do id1=$(session); [ -n "$id1" ] && break; sleep 1; done
  echo "session ${id1:0:12}"
  update no n; state > "$S/state2"; same "VM unchanged" "$S/state0" "$S/state2"
  update yes d,y
  echo "summaries shown: $(grep -ac "Full output:" yes.log), want 2"
  check "session kept running" [ -n "$id1" -a "$id1" = "$(session)" ]
  state > "$S/state3"; diff "$S/state0" "$S/state3"
  play again sandbox
  update nothing ''; echo "questions: $(grep -ac "y/N" nothing.log), want 0"
  vm 'sudo -iu agent tmux send-keys -t up exit Enter; sleep 5
      echo "left: $(sudo -iu agent podman ps -aq | wc -l) containers"
      sudo -iu agent agentbox pre bash -c "id -un; claude --version; command -v tree less" </dev/null 2>&1'

  echo "== the way back, as printed by the stopped run"
  sed -i 's/tag: "2"/tag: "1"/; s/, less//' $mine
  grep -aE '^  (ansible|cp)' stop.log | tr -d '\r' > "$S/back.sh"; cat "$S/back.sh"
  bash -e "$S/back.sh" > back.log 2>&1; echo "rc=$?"
  state > "$S/state4"; same "VM as before" "$S/state0" "$S/state4"
  same "example as before" $example "$S/example.edited"
  play backcheck sandbox --check

  echo "== the script of $OLD, as installed on an existing install, to $NEW"
  updater=$S/old/examples/agentbox-update; lines=60
  update oldscript y,y
  state > "$S/state5"; diff "$S/state0" "$S/state5"
  play oldagain sandbox

  echo "== provision of $NEW on the VM $OLD created"
  info() { VBoxManage showvminfo rt-vm --machinereadable | grep -E '^(macaddress|nic|memory|cpus|"SATA|hostonly)'; }
  info > "$S/info0"; cat "$S/info0"
  play prov-on provision; info > "$S/info1"; same "VM settings unchanged" "$S/info0" "$S/info1"
  vm 'sudo systemctl poweroff'; wait_off rt-vm
  sed -i -E '/^vm_(nat|hostonly)_mac:/d' host_vars/rt-vm.yml      # off, and without the MACs
  play prov-off provision; info > "$S/info2"; same "VM settings unchanged" "$S/info0" "$S/info2"
  play last sandbox

  play destroy destroy --limit rt-vm -e destroy_confirm=yes
  leftovers
}

case ${1:-} in
  a) part_a ;;
  b) part_b ;;
  *) echo "usage: upgrade.sh a|b"; exit 2 ;;
esac
