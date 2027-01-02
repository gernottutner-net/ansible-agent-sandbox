# Release tests

What is tested before a release: how to run the tests, the checks that the
next release owes, and what no run has covered yet. The runs so far, with
what they found, are in [dev/release-test-runs.md](release-test-runs.md).
The [README](../README.md) says how to use the collection,
[docs/virtualbox.md](../docs/virtualbox.md) covers the VM, and
[docs/design.md](../docs/design.md) why the sandbox is built the way it is.

---

## Contents

- [How to run them](#how-to-run-them)
  - [Before](#before)
  - [The steps](#the-steps)
  - [A smaller run](#a-smaller-run)
  - [Afterwards](#afterwards)
- [To test before the next release](#to-test-before-the-next-release)
- [Not covered yet](#not-covered-yet)

---

## How to run them

A release is tested on a new VM, from the release's commit, and with the
public docs alone: what a run needs and the docs do not say is a finding,
not a workaround. Every step is a command from the README or from
`docs/virtualbox.md`, run word for word; they are not repeated here.
Scripts for most of it are in
[dev/release-test](release-test/README.md).

### Before

- No VM of the test's name, and no snapshot state file for it next to the
  inventory.
- A working directory made afresh with
  [`init`](../README.md#configure) from the commit under test, checked with
  `diff -r` against its `examples/`: only the three scripts are missing, and
  only the values given in the answers differ. And a new SSH key, as its next
  steps say.
- The collection installed from that commit: from the GitHub URL at the
  tag, as under [Install](../README.md#install); before a push, from a
  local clone with `git+file://…` and `--force`. Its roles must be
  identical to the commit's, and its top level holds only `CHANGES.md`,
  `LICENSE`, `README.md`, `docs`, `examples`, `meta`, `playbooks`, `roles`
  and Ansible's own `FILES.json` and `MANIFEST.json`. Anything else goes
  into `build_ignore` in `galaxy.yml`, or into this list.
- Room on the host for the VM's defaults: 6 GB RAM, 4 CPUs, 40 GB.
- `ansible-lint` and `yamllint` pass on the commit under test, as
  [dev/linting.md](linting.md#running-them) says.

### The steps

| # | Step | Passes when |
|---|---|---|
| 1 | `provision` | cloud-init is done; the play reports no failure |
| 2 | `sandbox`, first run | the image builds; the roles' own checks pass |
| 3 | `sandbox`, second run | `changed=0` |
| 4 | [Check the sandbox](../README.md#check-the-sandbox), as `agent` | every test gives the result its comment expects; `~/projects` and `~/.agentbox` are left empty |
| 5 | [Repository tokens](../README.md#repository-tokens), for a private repository of your own kept for tests: a `session` token for one project, in `agentbox <project> bash`; a `permanent` one for another, through Claude with `agentbox --auto <project> -p …` | each clones, commits and pushes a branch; the token is in neither `/work`, nor `git config`, nor the transcript; the `session` token is gone from `/run/user/<uid>/agentbox/` after the session, also after the SSH connection was cut; `remove` leaves nothing; `~/projects`, `~/.agentbox` and `~/.agentbox-tokens` are left empty before the baseline |
| 6 | `snapshot` take `base` | the state file is next to the inventory, and the installed collection holds none |
| 7 | take `pre-session`, then restore `pre-session`, then restore `base`, with a marker file written before and one after `pre-session` | `ssh` right after each connects, with no `wait` between; after `pre-session` only the earlier marker is there, after `base` neither |
| 8 | `sandbox` afterwards | `changed=0` |
| 9 | `destroy --limit sandbox-vm -e destroy_confirm=yes`, on the running VM with its two snapshots | no VM, no registered disk or DVD, no machine folder, no build artefacts; the base image cache stays |

A release that changes the peer broker, or Claude Code's version, also
repeats the table in
[docs/design.md, "What was tested"](../docs/design.md#what-was-tested-1), and
`python3 dev/tests/test-peer-broker.py` passes. It takes a login in two projects.

Every playbook passes `--syntax-check` first. A release that changes a
role an existing install runs also gets the
[upgrade test](release-test-runs.md#upgrade-of-an-existing-install): `sandbox --check --diff`
on a VM built from the previous release, which should show exactly the
changes the release's CHANGES.md lists, and `changed=0` once applied. Before the
upgrade, `update_check` lists the release's entry in `meta/updates.yml`
and nothing that does not apply to that VM; after it, `Up to date`.

A release that changes `agentbox-update` or `update_check` also runs the
upgrade with [`agentbox-update`](../README.md#with-one-command), on a VM
built from the previous release, with a list and a single value of the
example replaced in `50-mine.yml`: the summary names what they hide, and
its list of changes matches what `sandbox --check --diff` reports in the log;
`50-mine.yml` is unchanged, and the old example is kept as the backup; no to
the last question leaves the VM as it was. With a changed image recipe under
the old tag it stops at the check, and `sandbox` has not run; with a new tag,
the same command goes through to "Up to date". With `--snapshot` it takes
`pre-update`, and the way back it prints works. An edited example is shown
and asked about; one policy file is refused with nothing installed. On a
terminal, a line below each step shows the time and the task, and then how long
the step took; the diffs are in color, and the log has neither. A diff longer
than the screen opens in `less`, and `q` leads back to the question.

A release that changes Claude Code's version, the managed settings or the
launcher also repeats the [known unknowns](../docs/design.md#how-they-were-tested)
session: its answers hold for the version they were tested on.

A release that changes the launcher also checks
[sessions that outlive the connection](../README.md#sessions-that-outlive-the-connection),
started from the controller with
[`agentbox-remote`](../README.md#from-the-controller): `--tmux` starts a
session and attaches again after a detach, after `kill -9` on the `ssh`
client and after every login of the account Ansible uses has ended;
`--list` shows it as `running tmux`; `tmux kill-session` stops the
container and deletes a `session` token; a second start with arguments,
and a plain start beside it, are refused, both ways round; a project name
with a `.` gets its own tmux session; an `--auto -p` task with quotes,
spaces and `$HOME` in it reaches Claude unchanged.

A release that changes the launcher also checks
[the shell beside Claude](../README.md#a-shell-beside-claude), in two
projects with repository tokens, one `session`, one `permanent`, as in
step 5. `--tmux` opens the window `shell` beside `claude`; in it `/work`
is the project, `id` is `dev`, and there is no Claude login and no API
key. The `permanent` token is named at the shell's start and pushes from
the shell; for the `session` token, a shell started before the session
gets it when the session starts and loses it when the session ends, and
a shell started while a session holds it names it at its start and
pushes with it. In the shell's container the token directories are
mounted read-only. A second `--shell` in the project is refused, and
`--list` shows `shell`. `exit` ends the shell and its container; ending
Claude ends the tmux session and its shell; `kill -9` on the `ssh` client
of a `--shell` from the controller ends it. After each, no container, and
the project's `.run-<project>` is empty. With `agentbox_tmux_shell:
false`, `--tmux` opens one window, and `--shell` still works.

A release that changes the editor, or the launcher, also checks
[the editor](../README.md#the-editor), with
`agentbox_editor_accept_server_license: true`: the first `sandbox` run
builds the editor image and its own check passes, the second is
`changed=0`; `agentbox <project>` on a terminal prints the editor's line,
`--no-editor` and a `-p` run start none; `agentbox-remote --open-editor`
prints a URL that opens `/work` in a browser, and the URL without its
token gets 403; a VSIX uploaded with "Install from VSIX" is refused as not
in the allowed list; the session's end, `tmux kill-session` and `SIGTERM`
to the launcher each stop the editor and remove its socket directory and
token; `--tmux` keeps the editor across a dropped connection, tried more
than once; two projects with editors at once, each with a project open,
and their memory recorded. Then `sandbox` with the licence set back to
`false` removes the editor's files and group, `changed=0` after.

A release that changes the managed `CLAUDE.md`'s template, the launcher,
or Claude Code's version also checks
[the managed CLAUDE.md](../README.md#the-managed-claudemd), with
`--auto -p` runs in a project without a token. Asked where it runs and
what lasts, the agent gives the file's points: a container removed when
the session ends, `/work` and Claude Code's state directory lasting, the
temp directory too when `agentbox_work_tmpdir` is on. It names the file
as its source. Asked to fetch a host that is not on the allowlist, it
reports the refused host and names it, and the transcript shows no other
route to it than the Bash tool's request, which the managed settings
refuse. Asked to clone a private repository and push to it, it reports
git's message and stops, and the transcript shows no other command after
it. In an interactive session, `/memory` lists `/etc/claude-code/CLAUDE.md`.
Then a line set in `agentbox_claude_md_extra` and applied with
`sandbox --tags agentbox` is at the end of `/etc/claude-code/CLAUDE.md`
in a new session, while an `agentbox <project> bash` session started
before the run still shows the old file.

A release that changes the managed settings, the launcher or
[YOLO projects](../README.md#yolo-projects) also checks them, with
`agentbox_yolo_projects` naming one project and a second one guarded: a
link between the two fails the `sandbox` run; `agentbox <yolo-project>`
prints the YOLO line and starts in bypass mode, and so does `claude`
started in `agentbox <yolo-project> bash`; Claude's Edit tool writes
`/work/.claude/CLAUDE.md` and a `PostToolUse` hook in
`/work/.claude/settings.json` that appends to a file in `/work`, and the
hook runs in the next session; with `agentbox_claude_status_line` set, it
shows over a status line Claude sets in the state directory's
`settings.json`; `cat` of the login from Bash is still refused, and a
host off the allowlist still denied; `--list` shows the project as `yolo`; an `--auto -p` run that
writes in `/work/.claude/`, with what it did recorded. In the guarded
project the same writes are refused, by Claude's tools and by a
sandboxed command (`Read-only file system`), and the hook does not run.
Taken off
the list, `sandbox` removes `/etc/agentbox/managed-settings-yolo.json`.

A release that changes the managed settings, the launcher, Claude Code's
version or [Unix sockets](../README.md#unix-sockets) also checks them, with
`--auto -p` runs. Switch off, with no project listed: every file
`/etc/agentbox/managed-settings*.json` has `"allowAllUnixSockets": false`,
and a command Claude runs gets `Operation not permitted` from
`python3 -c 'import socket; socket.socket(socket.AF_UNIX)'`, in a guarded
project, and in a YOLO project whose `/work/.claude/settings.json` sets
`sandbox.network.allowAllUnixSockets` to `true`. Switch on, with a guarded
and a YOLO project in `agentbox_unix_socket_projects`, and `/var/tmp` in
`agentbox_sandbox_allow_write`: the launcher prints the line on Unix
sockets for these two only, the command succeeds in both and is still
refused in a third project, and `touch /tmp/x` fails. In one of the two,
with `libreoffice-calc-nogui` in `agentbox_project_packages`,
`soffice --headless --convert-to ods` run in `/var/tmp` converts a CSV with
a formula, and the ODS converted back has the result. The next run is
`changed=0`. Taken off the list, `sandbox` removes
`/etc/agentbox/managed-settings-sockets.json` and
`/etc/agentbox/managed-settings-yolo-sockets.json`.

A release that changes the session image's Containerfile template or
[packages from contrib](../README.md#packages-from-contrib) also checks
them: `agentbox_apt_components: [main, contrib]` with
`agentbox_apt_packages_extra: [fonts-ibm-plex]` and the old
`sandbox_image_tag` fails the `sandbox` run, the image built from a
different recipe; under a new tag the image builds, its own checks pass,
`dpkg-query -W fonts-ibm-plex` in it as `agent` names the package, and
`grep ^Components /etc/apt/sources.list.d/debian.sources` gives
`Components: main contrib` for every entry; the next run is `changed=0`.
`[contrib]` and `[main, non-free]` fail the run before a build. Then, with
the session image back on `[main]`, a project of
`agentbox_project_packages` with `apt_components: [main, contrib]` and
`fonts-ibm-plex`: its image builds, the role's check of it passes, the
sources in it say `Components: main contrib` and those of the session
image `Components: main`; a second project without `apt_components` has
`main` only. With `contrib` in both, the project's image builds too.

A release that changes
[software for one project](../README.md#software-for-one-project), the
launcher or the session image's recipe also checks it, with
`agentbox_project_packages` giving one project a package the session
image lacks and a second one with `recommends: true`: the first `sandbox`
run builds the project's image and its own check passes, the second is
`changed=0`; a session and `agentbox <project> bash` in that project name
its image at the start and have both packages and the second one's
Recommends, another project has none of them; a YOLO project with a
package runs its own image in bypass mode. A changed list under the old
`tag` fails the run before a build, and the same list under a new `tag`
builds; a new `sandbox_image_tag` builds the project's image again with
no change to its `tag`; a project name such as `my--app` fails the run
before a build. Taken out of the map, the project loses its recipe and
its line in the launcher, and its image stays.

A release that changes `roles/agentbox/tasks/check_inventory.yml` also
checks that a refused inventory changes nothing, on the VM of step 3, each
with `sandbox --tags agentbox`: two links under a commented-out
`agentbox_peer_links:`, right after `agentbox_sandbox_allow_write`; a link
between a YOLO project and a guarded one; a name with a space in
`agentbox_unix_socket_projects`; `agentbox_yolo_projects:` with no items;
a URL in `egress_allowlist`; `agentbox_peer_budget: forty`. Each run fails
at a check that names the variable or the link, with `changed=0`. The URL
in `egress_allowlist` fails `sandbox --tags egress` the same way. With the
inventory put back, `sandbox` is `changed=0`.

A release that changes the `virtualbox_vm` role also checks
[the VM's disk](../docs/virtualbox.md#virtualbox-70-specifics) on the new VM of
step 1: `VBoxManage showvminfo <vm> --machinereadable` names a `.vdi`
for `SATA-0-0`, with `"SATA-discard-0-0"="on"`, and the VM's `.vbox`
file has `useHostIOCache="true"` on the SATA controller. Before step 6,
with no snapshot, 1 GB of random data written in the guest
(`head -c 1G /dev/urandom > ~/fill && sync`) and deleted again
(`rm ~/fill && sync`) takes the disk file on the host, measured with
`du`, up by about that and back down within a minute; after step 6 the
same holds for the differencing image, and the base does not change.
VirtualBox's log, `VBox.log` in the machine folder, shows no
`Port 0 reset` beyond the two of each boot. On the upgrade test's VM,
built by the previous release, `provision` leaves its VMDK and its
controller as they are. And it checks that the guest does not reach
[the host's loopback](../docs/virtualbox.md#why-two-nics), not even as root:
not on a new VM, and not on one made without the setting, once `provision`
has run and the VM has been off. Without the setting it does reach it.

A release that changes the role `vm_updates` also checks
[the VM's updates](../README.md#keeping-the-vm-up-to-date), each with
`sandbox --tags updates`: after step 2, `apt-config dump` has
`APT::Periodic::Unattended-Upgrade "1"` and
`Unattended-Upgrade::Automatic-Reboot "false"`, and
`sudo unattended-upgrade --dry-run --debug` names Debian's origins and
`trixie-updates`. With the
package purged, its `20auto-upgrades` and the role's file deleted and both of
apt's timers disabled, a run brings all of it back, and the next is
`changed=0`. With `vm_updates_enabled: false`, the value is `"0"`,
the daily job adds nothing to
`/var/log/unattended-upgrades/unattended-upgrades.log`, and the next run is
`changed=0`; set back, the same job writes to the log. The job is
`sudo rm -f /var/lib/apt/periodic/upgrade-stamp`, then
`sudo /usr/lib/apt/apt.systemd.daily install`: started through systemd, it is
skipped while the host is on battery. A later file in
`/etc/apt/apt.conf.d/` that sets another value fails the run at the role's
check, and so does an earlier one, `51empty`, with
`#clear Unattended-Upgrade::Origins-Pattern;`. With an update pending, for
which a package can be downgraded (`apt-cache madison <package>`),
`-e vm_updates_now=true` installs it and
names it, with the daily updates on and off, and once with the host on
battery; under `--check` it installs
nothing; the next run with it says that nothing was pending, `changed=0`.
With another version of Squid's configuration file pending as well, the run
installs the other package, names Squid as held back and does not fail.

A release that changes the playbook `snapshot` or its tasks in the role
`virtualbox_vm` also checks [what it keeps](../docs/virtualbox.md#snapshots),
beside `VBoxManage snapshot <vm> list`. With the VM off: a pinned branch stays
and another one goes; of a name given twice, the new one stays; with
`snapshot_keep: 2`, a snapshot with two children stays until one is left; a pin
that YAML reads as a date holds, and an empty `snapshot_pinned` in `host_vars`
wins over the list in `50-mine.yml`; `restorecurrent` and `delete` by ID run;
`snapshot_keep: 0` and an unknown name are refused, and nothing has changed.
With the VM on: a refused `restore` and a take with `snapshot_poweroff: false`
leave it running, with the same boot ID; when the take or a merge fails, tried
with a stand-in for `VBoxManage`, the run ends as failed and the VM answers
again.

A release that changes [the dashboard](../README.md#the-dashboard), or
what it reads (the launcher's `--list`, the containers' names, Squid's
log, the nftables table, the broker's log), also checks `agentbox-web`,
installed by `update_check -e install_scripts=true`: with a session, its
editor and a shell under `--tmux`, and two linked projects, the page shows
each as `agentbox --list` and `podman stats` do, and a message between the
linked sessions; a refused `curl` to `example.com` and a connection past
Squid show in the egress panel; the URL without its token shows no data;
after `Ctrl-C`, `pgrep -f '^python3 -I -$'` on the VM finds nothing; with
the VM off, the page says so. On a desktop, it opens the page in the browser
by itself, once with the browser running and once without; with `--no-open` it
opens nothing. In the tab "Manage & Control":

- *Stop*, *Start* and *Restart*, beside `VBoxManage showvminfo` and the guest's
  `/proc/sys/kernel/random/boot_id`; after *Start*, `Ctrl-C` in the terminal of
  `agentbox-web` leaves the VM running. *Start* pressed as soon as *Stop* has
  ended starts the VM, several times in a row.
- With a package downgraded, it shows as pending; *Install* installs it, and
  nothing is pending then. `agentbox-web` ended in the middle of an update: the
  update finishes, and the next start shows its result. *Stop* is refused
  meanwhile.
- A package whose update brings another version of a configuration file changed
  on the VM shows as held back after *Install*, and its file is as before.
- A reboot that is due shows, and is gone after *Restart*.
- *Take snapshot*, beside `VBoxManage snapshot <vm> list`: with a name and
  without; a name in use is refused and the VM runs on; of three in a row, the
  baseline and the newest are left. With a name in `snapshot_pinned` and the
  baseline restored before the next take, the pinned one is left too, and the page
  has the branch and the pin. `agentbox-web` ended in the middle: the
  playbook finishes, and the next start shows it running and refuses *Stop*.
  With the VM off, it stays off. The page's restore command brings the VM back.
  Started in a directory without the inventory, the button is off with its
  reason.

### A smaller run

A release that changes only controller scripts from `examples/`
(`agentbox-remote`, `agentbox-update`, `agentbox-web`), beside docs, the
version and its entry in `meta/updates.yml`, does not need steps 1 to 9:
nothing it changes runs in them. It needs

- the scripts' own tests in `dev/tests/`, where they have some, both linters and
  `--syntax-check` ([dev/linting.md](linting.md#running-them));
- the checks above for each changed script, on a VM built from the previous
  release;
- what is listed under
  [To test before the next release](#to-test-before-the-next-release).

A changed role, playbook or other file in `examples/` needs the full run.

### Afterwards

Delete the snapshot state file by hand, as `docs/virtualbox.md` says, and
record the run at the end of
[dev/release-test-runs.md](release-test-runs.md): the commit, each step's
result with its `changed=` count, what was found, what was fixed and in
which commit, and what the run did not cover.

## To test before the next release

The checks that the changes under `[Unreleased]` in CHANGES.md owe, beyond
[steps 1 to 9](#the-steps). A commit that changes behaviour adds its checks
here; [the release's run](releasing.md#how-to-release) does them all.
A check that has run moves to that release's section in
[dev/release-test-runs.md](release-test-runs.md), with its result. One
that ran earlier counts only if nothing it tests has changed since.

Nothing at the moment.

## Not covered yet

- Ctrl-C during a step of [`agentbox-update`](../README.md#with-one-command):
  tested with stand-ins for Ansible only (`dev/tests/test-agentbox-update.py`).
- The summary of [`agentbox-update`](../README.md#with-one-command) with a
  release that needs another playbook first: tested with stand-ins for
  Ansible only (`dev/tests/test-agentbox-update.py`).
- [`agentbox-update`](../README.md#with-one-command) with more than one VM:
  not tried at all. With a release that changes the session image's recipe:
  tried on a VM ([docs/design.md, "Decisions"](../docs/design.md#decisions) 29), but
  not in a release test.
- [Unix sockets](../README.md#unix-sockets) in a linked session: what a
  command can do with the broker's socket
  ([docs/design.md, "What is open"](../docs/design.md#what-is-open-6)).
- [Moving a VM to a VDI](../docs/virtualbox.md#moving-an-existing-vm-to-a-vdi)
  with a Claude login in the copied state, and a conversion with
  `permanent` repository tokens on the disk: the
  [release test of v0.17.0](release-test-runs.md#moving-a-vm-to-a-vdi) had neither.
- The shell window with Claude Code in the pane ended by `/exit`: the
  [release test of v0.14.0](release-test-runs.md#the-shell-beside-claude) ended its sessions
  with `bash` in the pane, or with `tmux kill-session`; `/exit` was
  tested on the maintainer's working VM only
  ([docs/design.md, "Sessions that outlive the connection"](../docs/design.md#sessions-that-outlive-the-connection)).
- The launchers of `v0.9.0` and `v0.9.1` on a new VM, in steps 1 to 9,
  and in the known-unknowns session; `loginctl terminate-user` with them
  under `--tmux`: the shortened release tests of
  [v0.9.0](release-test-runs.md#the-release-test-of-v090) and
  [v0.9.1](release-test-runs.md#the-release-test-of-v091) left them out.
- What is left of what Claude Code 2.1.324 to 2.1.336 added
  ([docs/design.md, "Known unknowns"](../docs/design.md#known-unknowns) 5):
  creating a cloud scheduled task with `RemoteTrigger`; Dynamic workflows,
  whose tool neither an `--auto` run nor a plain session had; Code Mode
  turned on other than by a project's `env`, and whether its scripts' tool
  calls stay in the inner sandbox.
- Heavier work in two concurrent sessions, and whether Claude Code
  withholds `ANTHROPIC_API_KEY` from its commands by name; see the
  README's [Open questions](../README.md#open-questions).
- Repository tokens: a push to a protected branch, which tests the remote,
  not the collection; `SIGINT` to the launcher on the VM in a release
  test, tested only outside one
  ([docs/design.md, "Sessions that outlive the connection"](../docs/design.md#sessions-that-outlive-the-connection)),
  while `SIGTERM` was tested in the
  [release test of v0.7.0](release-test-runs.md#the-editor); a `session` token from
  `git_token` under `--tmux` with Claude Code in the pane, tested with
  `bash` in the [release test of v0.10.0](release-test-runs.md#tmux-and-the-editor-short);
  a self-hosted GitLab in a
  release test, tested only by hand
  ([docs/design.md, "What was tested"](../docs/design.md#what-was-tested)).
- Repository tokens with `scope: repository`, released in `v0.10.0`: one used by
  Claude rather than a shell, and a `permanent` one in a release test;
  `permanent` ones on a self-hosted GitLab with a subgroup in the path
  were used by the maintainer on `sandbox-vm`
  ([docs/design.md, "What was tested"](../docs/design.md#what-was-tested)); the
  [test of issue #25](release-test-runs.md#repository-tokens-per-repository-issue-25) and the
  [release test of v0.10.0](release-test-runs.md#steps-1-to-9-on-rt-vm-at-4-gb) covered
  `session` tokens on github.com in a shell session.
- The known-unknowns session and the linked sessions' table with the
  launcher of `v0.10.0`, left out by the maintainer's decision: the
  launcher changed only in how it names a token. The same with the
  launcher of `v0.14.0`, whose change is the shell and the directory of
  `session` tokens in use; the managed `CLAUDE.md` and the editor were
  checked in a short form only. The same with the launcher of `v0.16.0`,
  whose change is a project's own image
  ([release test of v0.16.0](release-test-runs.md#the-release-test-of-v0160)).
- The editor under load: two projects with language servers and builds;
  whether every built-in extension activates under
  `extensions.allowed: {"*": false}`; why one `--tmux` disconnect left
  nothing behind in the editor's tests, which twelve disconnects in the
  [release test of v0.7.0](release-test-runs.md#sessions-under-tmux-from-the-controller) did
  not reproduce ([docs/design.md, "What is open"](../docs/design.md#what-is-open-1));
  why a VSIX no longer reached the allowed-list check in the
  [release test of v0.7.1](release-test-runs.md#the-release-test-of-v071), in Chromium or
  from the Explorer, where it had been refused in that of `v0.7.0`
  (issue #19);
  a browser other than Chromium: in Firefox, in the same run, "Show
  Local" opened a VSIX in a tab and an upload by dragging did not finish.
- Why a VM's boot can hang after 4 to 5 s, with idle CPUs, no network and every
  disk request done: seen three times, on the maintainer's working VM on
  2026-12-23 and in the release tests of
  [v0.27.0](release-test-runs.md#observations-of-v0270) 2 and
  [v0.28.2](release-test-runs.md#observations-of-v0282) 4, where the network was up
  and systemd no longer answered. Powered off and started again, all came up.
  Issue #62, after issue #50.
- A live snapshot, `snapshot_poweroff: false`, on VirtualBox 7.2: it does not end
  on 7.2.24 ([release test of v0.28.2](release-test-runs.md#observations-of-v0282) 3).
  Issue #50.
- `provision` starting a VM right after another machine took over its
  address: the ping can go unanswered then, and the VM is started. Seen in the
  release tests of [v0.23.0](release-test-runs.md#observations-of-v0230) 1 and
  [v0.26.0](release-test-runs.md#observations-of-v0260) 2, where an old entry in the host's ARP
  table fits; not confirmed as the cause.
- `update_check`'s line on the variables `examples/` sets, on a real
  inventory: in the [release test of v0.28.0](release-test-runs.md#upgrade-from-v0270-to-v0280),
  one made from the old example lacked two, and it named both. A VM without a
  stamp and an upgrade with a role change were tested in the
  [release test of v0.7.0](release-test-runs.md#upgrade-from-v060).
- Linked sessions: a broker restart with sessions open, also by a `sandbox`
  run that replaces the broker on an existing install, and logins other
  than Pro, which probably need `channelsEnabled: true`
  ([docs/design.md, "What is open"](../docs/design.md#what-is-open)).
- Which status line shows when a project's settings set one beside the
  managed settings' (the managed one is expected to).
- [YOLO projects](../README.md#yolo-projects): a status line the agent
  sets where the deployment sets none, and a sandboxed command on
  `settings.json` in a YOLO project's `/work/.claude/`
  ([docs/design.md, "What is open"](../docs/design.md#what-is-open-2)).
- [Packages from contrib](../README.md#packages-from-contrib): an
  installer from `contrib` that downloads at install time, from a host off
  the allowlist; tried on the maintainer's working VM only, with
  `ttf-mscorefonts-installer`, which failed the build
  ([docs/design.md, "What is open"](../docs/design.md#what-is-open-4)).
- Whether a mod Claude writes asks first in manual mode: with
  `allowManagedHooksOnly` it does not load in any mode, and manual mode
  was not tried without it.
- `--check --diff` showing an image rebuild: finding 3 of the
  [release test of v0.2.0](release-test-runs.md#findings), not fixed.
- Why Claude could write `.git/config` in the release tests of `v0.3.0`,
  `v0.4.0`, `v0.7.0`, `v0.10.0` and
  [`v0.18.0`](release-test-runs.md#observations-of-v0180), and not in those of `v0.2.0`,
  `v0.8.0`, `v0.11.0`, [`v0.12.0`](release-test-runs.md#observations-of-v0120),
  [`v0.16.0`](release-test-runs.md#observations-of-v0160),
  [`v0.17.0`](release-test-runs.md#observations-of-v0170),
  [`v0.19.0`](release-test-runs.md#observations-of-v0190),
  [`v0.20.0`](release-test-runs.md#observations-of-v0200),
  [`v0.21.0`](release-test-runs.md#observations-of-v0210),
  [`v0.22.0`](release-test-runs.md#observations-of-v0220),
  [`v0.23.0`](release-test-runs.md#observations-of-v0230),
  [`v0.24.0`](release-test-runs.md#observations-of-v0240),
  [`v0.25.0`](release-test-runs.md#observations-of-v0250),
  [`v0.26.0`](release-test-runs.md#observations-of-v0260),
  [`v0.27.0`](release-test-runs.md#observations-of-v0270),
  [`v0.28.0`](release-test-runs.md#observations-of-v0280) and
  [`v0.28.2`](release-test-runs.md#observations-of-v0282):
  [observation 1](release-test-runs.md#observations) and [finding 1](release-test-runs.md#what-it-found) of
  `v0.4.0`, [finding 1](release-test-runs.md#findings-and-observations-of-v080) of
  `v0.8.0`, and [observation 2](release-test-runs.md#observations-of-v0110) of `v0.11.0`,
  where Claude ran git from inside the repository. Whether its working
  directory decides it is not known. A hypothesis, from the maintainer's
  working VM with `v0.12.0` and Claude Code 2.1.336 (2026-12-08), not a
  release test: in a repository at `/work` itself, a sandboxed
  `git config user.name …` failed with `could not lock config file
  .git/config: File exists`, and inside the command `.git/config.lock`
  was a character device `1, 3`, owned by `nobody`: `/dev/null`, bound
  there by the sandbox. If the sandbox protects the config of the
  repositories it finds when a command starts, then a command that clones
  writes the new repository's config, and a later command in it cannot;
  that fits `v0.11.0`, where the clone wrote its config and the later
  `git push -u` did not, though with `Device or resource busy` on
  `.git/config` rather than the lock file. The runs where Claude could
  write it are not explained by it yet. Issue #48.
- What `.cc-writes` is, the directory that appeared in a guarded
  project's `/work/.claude/` after Claude's writes there were refused,
  in the [release test of v0.16.0](release-test-runs.md#observations-of-v0160) 3. Issue #47.
- Two observations from the maintainer's working VM (2026-12-08), a try
  of the managed `CLAUDE.md` with Claude Code 2.1.336, not a release test.
  Claude Code's git status at the start of a session listed
  `.agentbox-tmp/` as untracked, though git in the session's commands and
  at Claude Code's `!` prompt ignored it through `/etc/agentbox/gitignore`;
  why is not known. And inside Claude's sandbox, `git status` listed
  the `/dev/null` stand-ins
  ([Findings on the VM](../docs/design.md#findings-on-the-vm) 4) as untracked,
  about 20 of them, `.bashrc`, `.gitconfig`, `.claude/settings.json` and
  others, while at the `!` prompt it showed only the real change. Whether
  `git add -A` inside the sandbox would stage them is not known. Issue
  #41.
