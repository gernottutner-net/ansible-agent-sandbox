# Changes

All notable changes to this repository are recorded here. Newest first at every
level.

## [Unreleased]

### 2027-01-02

#### Decisions

- `.claude/CLAUDE.md`: texts are written technically and briefly, naming mechanism, component, setting and value.

## [0.28.2] - 2027-01-02 — The Host's Loopback Is Closed

### 2027-01-02

#### Added

- `meta/updates.yml`: the entry for 0.28.2. **Action needed on an existing install:** `provision`, the VM off, then `provision` again, as under "Changed" below.
- `dev/release-test/loopback.sh`: whether the guest reaches the host's `127.0.0.1`, on a new VM and on one made without the setting, for a release that changes the role `virtualbox_vm`.
- `docs/design.md`, "The actions": when an action of the dashboard runs a playbook and when a direct command, and that *Install* and the role `vm_updates` hold the same logic twice, so a change to one is checked against the other.
- `dev/release-test/snapshots.sh`: what the playbook `snapshot` keeps, merges away and refuses, for a release that changes it. It prints `ok` or `FAIL` for each check. `dev/release-tests.md`, "The steps", says what has to be true.

#### Changed

- **Security:** the VM no longer reaches what listens only on the host's `127.0.0.1`. Through VirtualBox's NAT, as `10.0.2.2`, root and `ansible` on the VM could, and so could whoever became root there; the egress rules refused it to `agent`. `provision` now closes it, on a new VM before its first start. **Action needed on an existing install:** run `provision`, shut the VM down, and run `provision` again. `docs/virtualbox.md`, "Why two NICs", has the details and a check.
- `docs/images/provision.svg` and its text alternative: the new step.

#### Notes

- The release test of `v0.28.2` ran on `6075dfc`, the first on VirtualBox 7.2.24: `dev/release-test-runs.md`. Nothing is owed before the release.
- **Known problem on VirtualBox 7.2.24:** a snapshot with `snapshot_poweroff: false` does not end. It is not new in this release, and the default, which shuts the VM down first, is not affected. Issue #50.
- VirtualBox's own option, `modifyvm --nat-localhostreachable1=off`, does not last: 7.2.24 reads the saved setting back as on once its service has ended. The role sets the VM's extra data instead. Tested on VirtualBox 7.2.24 with `dev/release-test/loopback.sh`, not on 7.0.26.

## [0.28.1] - 2027-01-02 — Snapshots at a Click => The Right Commit!

### 2027-01-01

#### Added

- `meta/updates.yml`: the entry for 0.28.1. **Action needed on an existing install:** that of 0.28.0, below; 0.28.1 adds nothing to it.
- `dev/releasing.md`, "How to release": before the push, the tag is installed from the local clone, which shows the version it holds, and the push runs only if the tag is on the last commit of `main`.

#### Changed

- `dev/releasing.md`, "How to release": the tag is signed only once the release commit exists.

#### Notes

- **Do not install `v0.28.0`.** Its tag is on the commit before the release commit: the code is that of the release, but the collection reports 0.27.0, and `agentbox-update v0.28.0` stops after the install. A pushed tag is never moved, so `v0.28.1` replaces it, with the same roles, playbooks and examples.
- The release test of `v0.28.1` ran on `92d13eb`, without a finding: `dev/release-test-runs.md`. Nothing is owed before the release.

## [0.28.0] - 2027-01-01 — Snapshots at a Click

### 2027-01-01

#### Added

- `meta/updates.yml`: the entry for 0.28.0, with no run, `snapshot_keep` and `snapshot_pinned`, which are new only in `00-example.yml`, and the changed controller script `agentbox-web`. **Action needed on an existing install:** `update_check -e install_scripts=true` for the new `agentbox-web`; a `snapshot_keep` below 1 in your inventory has to become 1 or more.
- `dev/diagrams.md`, "Checking it against the code": a commit that changes what a diagram depends on checks the whole diagram at once, and follows each step that can fail to the end of the run.
- `agentbox-web`, panel "Snapshots": "pinned" under the snapshots that `snapshot_pinned` names, a line for a pin without a snapshot, and the pinned ones in the question before *Take snapshot*. The inventory is read for it on a reload of the page, when that question opens, and once a minute. Issue #64.
- `agentbox-web`, panel "Snapshots": the snapshots as a tree, which shows what builds on what. This goes beyond issue #64.
- `dev/release-test/dashboard-control.sh` and `dashboard-ui.sh`: checks of the pins and the tree.
- `examples/group_vars/agent_sandbox/00-example.yml`: `snapshot_keep` and `snapshot_pinned`, and commented out `snapshot_poweroff` and `snapshot_poweroff_timeout`, with the role's defaults, to copy into `50-mine.yml`. README, "Snapshots and teardown", says what a pin means. Issue #64.
- The playbook `snapshot` with `restore` or `delete` stops before anything changes if there is no such snapshot. Until now, `restore` with a mistyped name left a running VM off. Issue #64.
- `docs/images/snapshot.svg`, in `docs/virtualbox.md`, "Snapshots": a flowchart of the playbook `snapshot`, with how `take` decides which snapshots it keeps. `dev/diagrams.md` lists it. Issue #64.

#### Changed

- `docs/images/snapshot.svg` and its text alternative: a failed take does not stop the run there. It skips the pruning, and the run ends as failed once the VM is up again.
- `examples/group_vars/agent_sandbox/00-example.yml`: the snapshot variables are at the top; no value changes.
- README, "The dashboard": both pictures are new, with a tree of snapshots.
- `snapshot_pinned` also protects a name that YAML does not read as text, such as `2026` or `2027-01-01` without quotes. Until now, `take` merged such a snapshot away. Issue #64.
- The playbook `snapshot` with `take` always keeps the snapshot it just took. Until now it kept the last one in VirtualBox's list, which follows the tree: with a pinned snapshot and another branch, it could merge away the one just taken. Issue #64.
- `snapshot_keep` above 1 keeps the one just taken and those it builds on, on its branch. Less than 1 is refused; until now, 0 pruned nothing. Issue #64.
- `take` leaves a snapshot with two or more children until one is left, as VirtualBox refuses to delete it. If the take or a merge fails, the VM is started again, and the run ends as failed; until now it left the VM off. Issue #64.

#### Notes

- The release test of `v0.28.0` ran on `e177bd1`, without a finding: `dev/release-test-runs.md`. Nothing is owed before the release.

### 2026-12-31

#### Added

- `agentbox-web`, tab "Manage & Control": the panel "Snapshots" lists the VM's snapshots, each with the command to go back to it, and *Take snapshot* takes one, with a name if you type one. It runs the playbook `snapshot` in your Ansible working directory: the one `agentbox-web` was started in, or `AGENTBOX_DIR`. Issue #63.
- `examples/.gitignore`: `agentbox-web-snapshot.log`, the output of that playbook. If your working directory is a Git repository, add the line there: the log can hold values of your inventory.
- `dev/release-test/dashboard-control.sh` and `dashboard-ui.sh`: checks of the snapshots.

#### Decisions

- `docs/design.md`, Decision 37: the dashboard takes snapshots, through the playbook and with a name as its only parameter, and does not restore or delete them.

### 2026-12-29

#### Changed

- `dev/release-test/upgrade.sh`: part `b` no longer needs `upgrade-undo.sh` when there was no try by hand, stops when a try was not taken back, and reports `FAIL` when `agentbox-update` does not stop at a changed image recipe under the old tag.
- `dev/release-tests.md`, "Not covered yet": the boot that hung twice is issue #62.

## [0.27.0] - 2026-12-29 — Open Source Forever

### 2026-12-29

#### Changed

- `.claude/CLAUDE.md`: related issues are looked for before a new one is opened, and when one is finished.
- `docs/design.md`, "The dashboard", "What is open": showing a due reboot on every tab, and whether the daily updates are on, issue #61.
- `agentbox-web`, panel "Agent Intercom": the start of the peer broker reads "broker started, for: `<linked projects>`", no longer a bare "up".

### 2026-12-28

#### Added

- `dev/diagrams.md`, "Checking it against the code": which files each diagram depends on, and how to find the diagrams a release has to check. `dev/releasing.md`, "How to release", has it as a step of its own, before the release tests.
- `dev/tests/test-diagrams.py`: checks that each diagram's published file is what its source makes; `dev/linting.md`, "The diagrams", new.
- `dev/release-test/`: the scripts that run most of the release tests on a VirtualBox host, until now only on the maintainer's computer, rewritten to be readable. What differs per release and per machine is in a file git does not see. They ran on a VM for the first time in the release test of `v0.27.0`.
- `dev/check-toc.py`: checks the links between the doc files, and their tables of contents; `dev/linting.md`, "Links and tables of contents", new.

#### Changed

- README: the section "What an update needs" is now "Update Check"; the links to it follow, in `docs/design.md` and in a comment of `examples/group_vars/agent_sandbox/00-example.yml` too. Older entries here name the old heading.
- The licence is GPL-3.0-or-later, no longer MIT: `LICENSE`, `galaxy.yml` and README, "Licence". The releases up to `v0.26.0` stay under MIT. The font in `examples/agentbox-web` stays under the SIL Open Font License.
- The three controller scripts in `examples/`, the launcher, the peer broker and `vm-addresses.py` name their copyright and licence at the top; nothing they do changes. In `examples/agentbox-web`, a comment also names the current path of its tests.
- README, "Repository tokens", names git-credential-pass-agent as one credential helper that fits, for tokens kept in `pass`.
- README, "Requirements", names the git credential helper on the controller, which only repository tokens need.
- `docs/design.md`, "Tools the agent writes for itself", "What is open": there are up to four managed settings files, not one; whether the variants for YOLO projects need the list of agent tools is open.
- Four diagrams corrected against the code; no behaviour changes. `docs/images/architecture.svg` lists all that is mounted into a session: the managed `CLAUDE.md`, the git ignore file, and the peer socket and MCP configuration of linked sessions were missing. It also says that Claude's settings are denied to Edit only, and not in YOLO projects, and that the roles of the playbook `sandbox` check what they set up, not every role. `docs/images/agent-tools.svg`: in YOLO projects, a status line or hook the agent wrote does run. `docs/images/agentbox.svg`: the editor's state stays too when the editor is removed. `docs/images/podman.svg`: a session sees its repository tokens. The text alternatives of the first two in `docs/design.md` follow.
- `.ansible-lint` leaves out `local/`, local files that it read although git ignores them.
- The tests that need no VM moved from `dev/` to `dev/tests/`, under the same names; `dev/linting.md` has the commands.
- `docs/release-tests.md` is now `dev/release-tests.md`, and holds only how to run the release tests, what the next release owes and what is not covered yet. The runs so far moved, unchanged but for their links, to `dev/release-test-runs.md`, new. Older entries here name the old file.
- `galaxy.yml`, `build_ignore`: the installed collection no longer holds `dev/`, `security/`, `.claude/`, the linters' configs, `.gitignore` and `allowed_signers`. Only development, or verifying a tag in a clone, needs them; they are in the repository. A build or an install from the clone's directory leaves out the local files that git ignores too: `local/`, `CLAUDE.local.md`, `.ansible/`, `.vscode/` and `examples/state/`. The release test checks what an install holds: `dev/release-tests.md`, "Before".

#### Decisions

- The licence is GPL-3.0-or-later: `docs/design.md`, "Decisions" 3, revised.

#### Notes

- `roles/agentbox/files/git-credential-agentbox` has no licence line yet: it is part of the image's build hash, so a comment alone would need a new `sandbox_image_tag`. To be added with the next change of the image recipe: `docs/design.md`, "`agentbox`: image, managed settings and launcher", "What is open".
- On an existing install, nothing has to be run. The next `sandbox` run replaces the launcher and, where sessions are linked, the peer broker, which restarts: start linked sessions again afterwards. `update_check` reports the controller scripts as changed, and `-e install_scripts=true` replaces them.

## [0.26.0] - 2026-12-28 — Manage & Control

### 2026-12-28

#### Added

- `docs/release-tests.md`: the release test of `v0.26.0`, on `469dfa3`: steps 1 to 9, `provision`, the role `vm_updates`, the dashboard and the upgrade from `v0.25.0`. Three findings, fixed before the release, below; "To test before the next release" is empty.
- `docs/release-tests.md`, "The steps": updates with a package held back, and *Start* right after *Stop*.
- `meta/updates.yml`: the entry for 0.26.0, with one run, `sandbox` without `--tags`, the new variables `vm_updates_enabled` and `vm_updates_now`, and the changed controller scripts `agentbox-update` and `agentbox-web`.

#### Changed

- Found by the release test, in what is new since 0.25.0: with a package held back for its changed configuration file, such as Squid, `-e vm_updates_now=true` installed the other updates and then failed the run. It now ends well and names what is held back; before, it did not mention it when nothing else was pending. README, "Keeping the VM up to date".
- Found by the same test: the dashboard's *Start* often failed with "already locked by a session", since the page asked VirtualBox for the VM's state at the same moment, and even a query locks the VM. It now runs one `VBoxManage` at a time, and tries again for 20 seconds if another program has the VM locked. And the result of an update no longer names a package that was held back as installed.

### 2026-12-27

#### Added

- `agentbox-web` opens its page in your browser; `--no-open` only prints the URL, as before, and so does a start without a desktop. The browser gets a one-time code instead of the token, since its command line shows in the process list. README, "The dashboard"; `docs/design.md`, "What it keeps out". **Action needed on an existing install:** as for the second tab, below.
- The dashboard `agentbox-web` has a second tab, "Manage & Control", issue #60: start, stop and restart the VM, see which of Debian's updates are pending or held back and whether a reboot is due, and install them. The page as it was is the tab "Monitor". README, "The dashboard"; `docs/design.md`, "The actions". **Action needed on an existing install:** `update_check -e install_scripts=true` for the new `agentbox-web`.
- README, "The dashboard": a screenshot of the new tab, `docs/images/dashboard-manage.png`; the one of "Monitor" is new. The data in both is made up.
- README, "Keeping the VM up to date": what to do about a package that is held back, such as Squid.
- The role `vm_updates`, in the playbook `sandbox`, tag `updates`, issue #59: the VM installs Debian's updates daily with `unattended-upgrades`, and never reboots on its own. Until now this came with Debian's cloud image, and nothing checked it. `-e vm_updates_now=true` installs the pending updates during the run, also on battery, when Debian skips the daily one, and reports whether a reboot is due. `vm_updates_enabled: false` turns the daily updates off, also where the image had enabled them. Besides the updates `unattended-upgrades` takes by default, stable and its security updates, the role adds those of stable-updates, which Debian leaves out there but enables for `apt`. README, "Keeping the VM up to date", new; `docs/design.md`, "`vm_updates`: Debian's updates on the VM". **Action needed on an existing install:** run `sandbox` without `--tags`, until then `update_check` names the role as never stamped; `update_check -e install_scripts=true` for the `agentbox-update` below.
- `agentbox-update` has plain words for what the role `vm_updates` changes.
- `docs/design.md`, "`agentbox`: image, managed settings and launcher": a diagram, `docs/images/agentbox.svg`, of what the role makes from the inventory and where a session uses it; its layout in `dev/diagrams.md`.

#### Changed

- The dashboard takes a new URL pasted into a tab that is already open on it. Before, only a reload did.
- `docs/images/sandbox.svg` and `docs/images/architecture.svg` show the role `vm_updates`; it has a colour of its own in `dev/diagrams.md`.
- `docs/design.md`, "Possible features": "Updates of the VM and its images" is now "Updates of the images", with what was decided for them.
- `docs/design.md`, "`agentbox`: image, managed settings and launcher", rewritten to be easier to follow: the role's jobs, the image and the managed settings as tables, the four settings files, the steps in order, the traps. New in it: the managed `CLAUDE.md` and the git ignore file, which it did not mention. README, "What you get", links to it.

#### Decisions

- The dashboard is no longer read-only: a fixed list of actions without parameters. `docs/design.md`, "Decisions" 36, which replaces a part of 28.
- The VM's updates are a role of their own, with Debian's own list of updates plus stable-updates, and no automatic reboot: `docs/design.md`, "Decisions" 35.
- The images will be named by the role `agentbox`, and `sandbox_image_tag` becomes optional; not built yet. `docs/design.md`, "Updates of the images".

#### Notes

- `agentbox-web` opening the browser was tried with Firefox, running and not running yet. `docs/design.md`, "What was tested".

### 2026-12-26

#### Added

- `docs/design.md`, "`podman`: runtime and identity": two diagrams, `docs/images/podman.svg`, the parts at work when a session runs, and `docs/images/podman-ids.svg`, who a container's users are on the VM; their layout in `dev/diagrams.md`.
- `docs/design.md`, "The playbook `sandbox`": a flowchart of the playbook, `docs/images/sandbox.svg`; its layout in `dev/diagrams.md`.
- `docs/design.md`, "The playbook `sandbox`": what a run does, in order, what `--tags` and `--check` do, and what it leaves alone. The table in README, "The playbooks", links to it.
- `docs/release-tests.md`, "To test before the next release": the checks that unreleased changes owe, the one of `provision` first; it was in "Not covered yet".
- `docs/release-tests.md`, "A smaller run": a release that changes only controller scripts does not need steps 1 to 9.

#### Changed

- `docs/design.md`, "`podman`: runtime and identity", rewritten to be easier to follow: the role's three jobs, each part and why it is there, the user numbers, the steps in order, the traps. README, "What you get", links to it.
- `docs/images/architecture.svg` and its text alternative in `docs/design.md`, "Why this stack": the role `virtualbox_vm` stood under the playbook `sandbox`; it is now under `provision`, which runs it.
- README, "What you get": `virtualbox_vm` does not run from the playbook `wait`, which uses no role.
- `dev/releasing.md`, "When a release is due", new; "How to release", step 3: one test run for all collected changes, on one commit. `dev/testing.md` and `.claude/CLAUDE.md` follow.

#### Removed

- README, "What you get": the link to the interactive version of the architecture diagram on claude.ai, which is being deleted. `docs/images/architecture.svg` stays. `dev/diagrams.md` no longer mentions it.

#### Decisions

- Changes collect until the maintainer calls a release, and share its tests. Only a fix for something broken or insecure is released at once. Before, any change a user would want made a release due.

### 2026-12-25

#### Added

- `docs/virtualbox.md`, "Provisioning": a flowchart of the playbook `provision`, `docs/images/provision.svg`; its layout in `dev/diagrams.md`.
- README, "The playbooks": a table of all eight, what each does and when to run it.
- `docs/design.md`, "Possible features": updates of the VM and its images, issue #59.
- `docs/design.md`, "The dashboard", "What is open": showing a newer release, issue #58; unsaved work and the temp directory of each project, issue #6.
- README, "The dashboard": a screenshot, `docs/images/dashboard.png`, with made-up projects, hosts and messages.

#### Changed

- `provision` fetches Debian's checksum list and image only when a targeted VM does not exist yet. Before, every run fetched the list, and a newer image even when only existing VMs were targeted; starting one now downloads nothing. README, "Starting and stopping the VM"; `docs/virtualbox.md`, "Provisioning", which had said "downloaded once". Run on VMs in the release test of `v0.26.0`.

## [0.25.0] - 2026-12-25 — Hello Dashboard!

### 2026-12-25

#### Added

- `docs/release-tests.md`: the release test of `v0.25.0`, on `04999a5`. Steps 1 to 9, and the first check of the dashboard on a new VM. No findings, one observation: Claude could not write `.git/config`, issue #48.
- `meta/updates.yml`: the entry for 0.25.0, with nothing to run and the new controller script `agentbox-web`.
- `docs/design.md`, "The dashboard", "What was tested": the Agent Intercom panel with a real broker and two linked sessions, and the probe's cost with six containers. Both leave "What is open", except for more than six containers.

#### Changed

- `dev/branches.md`: `web-dashboard` is merged, issue #52; no branch is left in the table.
- `init` names `agentbox-web` in its next steps, beside the other two controller scripts, and leaves it out of the working directory, as it does them. README, "Configure" and "Create the VM and the sandbox", and `docs/release-tests.md`, "Before", say three scripts.

### 2026-12-22

#### Added

- `examples/agentbox-web`, a read-only dashboard for the controller, issue #52: the VM and its snapshots, the projects with their containers against their limits, what Squid and nftables refused, the Agent Intercom and the versions, on one page at `127.0.0.1`. Python's standard library only; nothing is installed on the VM. It carries its font, IBM Plex Mono, under the SIL Open Font License 1.1. README, "The dashboard", new; `docs/design.md`, "The dashboard", with what was tried on the maintainer's working VM and what is open; a check in `docs/release-tests.md`, "The steps". **Action needed on an existing install:** none; to get it, `update_check -e install_scripts=true`.
- `dev/test-agentbox-web.py`, its tests, with no VM; `dev/linting.md` says how to run them.

#### Decisions

- The dashboard is read-only and runs on the controller, not on the VM: `docs/design.md`, "Decisions" 28.

## [0.24.0] - 2026-12-24 — agentbox-update shows its progress

### 2026-12-24

#### Added

- `docs/release-tests.md`: the release test of `v0.24.0`, on `08d2ef2` with the entry below. The upgrade from `v0.23.0` with `agentbox-update`, also started with the script of `v0.23.0`; steps 1 to 9. No findings, one observation: Claude could not write `.git/config`, issue #48.
- `meta/updates.yml`: the entry for 0.24.0, with nothing to run and the changed controller script `agentbox-update`.
- `agentbox-update` opens a diff that is longer than the screen in `less`, which stops at each page; `q` leads back to the question.
- `agentbox-update` shows that a step is alive: a line below it with the time and the task Ansible is at, for the last `sandbox` run also about how many there are, and at the end how long the step took. Only on a terminal; the log is as before. README, "With one command". **Action needed on an existing install:** replace the script, `update_check -e install_scripts=true`.
- `agentbox-update` shows diffs in color, the one of an edited example and the one `d` shows. `NO_COLOR=1` turns that off.

#### Changed

- `agentbox-update` no longer asks when `sandbox` would change nothing, as in a second run for the same release: it says so and ends.

#### Decisions

- The task Ansible is at, not a progress bar or its last lines of output: `docs/design.md`, "Decisions" 34.

## [0.23.0] - 2026-12-24 — A guided start with init

### 2026-12-24

#### Added

- `docs/release-tests.md`: the release test of `v0.23.0`, on `82da82d`. Steps 1 to 9 on a VM set up with `init`, the refused addresses, the VM's disk, and the upgrade from `v0.22.0`. Two observations: `provision` can miss an address another machine took over moments before, and Claude could not write `.git/config`, issue #48.

### 2026-12-23

#### Added

- `meta/updates.yml`: the entry for 0.23.0, with nothing to run.
- The playbook `init`, issue #56: `ansible-playbook tutner.agent_sandbox.init -e dir=~/sandbox` sets up a fresh working directory from `examples/`, without the two scripts, and ends with the next steps. It asks for the VM's name, address, memory, CPUs and disk size; the name and the address it suggests are free, the sizes are the example's; `-e` answers in advance. It never overwrites a file: a directory that already holds a part of the configuration is refused before the first question. It creates no SSH key and no Git repository, and does not install the two scripts: the next steps have the command for that, and the entry for `~/.ssh/config` that `agentbox-remote` needs. README, "Create the VM and the sandbox", has both too. Copying `examples/` by hand keeps working. README, "Configure", starts with it. Tried with a new VM, no file edited: `docs/design.md`, "Decisions" 31. **Action needed on an existing install:** none.
- `provision` refuses to create a VM with an address another VM in VirtualBox has, also one that is off, and to start a VM while something answers at its address. The addresses are read from the VMs' seed ISOs, so existing VMs are known too. Two VMs in one run with the same address are refused as well. **Action needed on an existing install:** none.
- `dev/test-init.py`: the playbook's tests; `dev/linting.md`, "The init playbook", new.

#### Changed

- The VM's two MACs are derived from its name: `vm_nat_mac` and `vm_hostonly_mac` are now role defaults, no longer required in `host_vars`, and gone from the example. A second VM needs only a name and an address of its own. MACs you set still win, and an existing VM keeps what it was created with. **Action needed on an existing install:** none.
- `examples/.gitignore` also leaves out the backups of `00-example.yml` and `state/`, the record of the VM's snapshot baseline. An existing working directory that is a Git repository needs the lines added by hand, if you want them.
- `docs/release-tests.md`, "Before": the working directory of a release test is made with `init`.

#### Decisions

- A fresh working directory is set up by a playbook, not a script: `docs/design.md`, "Decisions" 31.
- The MACs come from the VM's name, not from `host_vars` and not from VirtualBox: `docs/design.md`, "Decisions" 32.
- The VM's address stays static, and is not left to VirtualBox's DHCP server: `docs/design.md`, "Decisions" 33.

## [0.22.0] - 2026-12-23 — agentbox-update gives a summary

### 2026-12-23

#### Added

- `docs/release-tests.md`: the release test of `v0.22.0`, on `c087487` with the entry below. The upgrade from `v0.21.0` with `agentbox-update`, with its summary compared with Ansible's log, and also started with the script of `v0.21.0`; steps 1 to 9. No findings, one observation: Claude could not write `.git/config`, issue #48.
- `meta/updates.yml`: the entry for 0.22.0, with nothing to run and the changed controller script `agentbox-update`.
- `examples/.gitignore`, for a working directory that is a Git repository: it leaves out `agentbox-update.log` and `ansible.log`, which hold values of the inventory. README, "Configure". An existing working directory needs the lines added by hand.
- `update_check -e findings_file=<path>` also writes its findings to a file, for a script; `old_example` names the file to compare the new example with. Run without them, it reports as before.

#### Changed

- `agentbox-update` shows a summary before its question, issue #55: the playbooks needed first, what your own values hide, and what `sandbox` would change, in plain words, for each VM. Ansible's full output goes to `agentbox-update.log` in the working directory, readable only by you, and to the screen when a step fails. The question is now `[y/N/d]`: `d` shows the diff and asks again. It names a playbook that should run first. A stop at an image that needs a new tag ends with the same summary, and names the value to change. A second run after such a stop still names what your own values hide. README, "With one command". **Action needed on an existing install:** `update_check -e install_scripts=true` replaces the script; add `agentbox-update.log` to `.gitignore` if your working directory is a Git repository.
- README, "With one command": says how to get the script the first time: install the collection by hand once, then the script from it, then let the script do the rest.
- README, "With one command": says in a sentence of its own that the VM must be running, with a link to how to start it. Before, it was half a sentence that was easy to miss.

#### Decisions

- `agentbox-update` reads what `sandbox` would change from Ansible's output, and what an update needs from a file `update_check` writes: `docs/design.md`, "Decisions" 30.

## [0.21.0] - 2026-12-23 — Update with one command

### 2026-12-23

#### Added

- `docs/release-tests.md`: the release test of `v0.21.0`, on `b916369`. Steps 1 to 9; the upgrade from `v0.20.0` with `agentbox-update`: an edited example, a stop at a project image that needed a new tag, the update with a session open, and the way back. No findings, one observation: Claude could not write `.git/config`, issue #48.
- `meta/updates.yml`: the entry for 0.21.0, with nothing to run and the new controller script `agentbox-update`.
- `examples/agentbox-update`, issue #54: an update with one command, `agentbox-update vX.Y.Z [--snapshot]`, from the working directory. It installs the release, shows `update_check`'s report, replaces `00-example.yml` with the new one and keeps a backup, shows `sandbox --check --diff`, asks, runs `sandbox`, and ends with `update_check` and the way back. It never writes `50-mine.yml`, refuses an install with one policy file, asks before it replaces an example that was edited, and stops before the VM changes when the image needs a new tag. README, "With one command", new. Tried on a VM with a made-up release: `docs/design.md`, "Decisions" 29. **Action needed on an existing install:** none; `update_check -e install_scripts=true` installs the script.
- `update_check` names what your own values hide of the new example: the entries it adds to a list or mapping you replace, and a single value it changes that you override.
- `dev/test-agentbox-update.py`: the script's tests, with stand-ins for Ansible; `dev/linting.md`, "The update script", new.

#### Changed

- README, "The launcher": says outright that each session is a fresh container, and that only the project directory and Claude Code's state for that project survive it. The old sentence could be read as if the state were lost too.

#### Decisions

- An update with one command is a script that runs the existing playbooks, not a playbook of its own: `docs/design.md`, "Decisions" 29.

### 2026-12-22

#### Changed

- README, "Updating the collection": what it means when `update_check` lists releases without a line "To apply", as after an update from `v0.19.0` to `v0.20.0`: they need no run, and stay listed until the next `sandbox` run.

## [0.20.0] - 2026-12-22 — group_vars in two files: example & mine

### 2026-12-22

#### Added

- `docs/release-tests.md`: the release test of `v0.20.0`, on `123500b`. Steps 1 to 9, with the example policy in two files; the upgrade test from `v0.19.0`, with the README's move from one file to two: the same values before and after, and `sandbox` changed the stamp and nothing else. No findings, one observation: Claude could not write `.git/config`, issue #48.
- `meta/updates.yml`: the entry for 0.20.0, with nothing to run.

#### Changed

- The example policy is in two files, issue #53: `examples/group_vars/agent_sandbox/00-example.yml`, before `examples/group_vars/agent_sandbox.yml`, is never edited, and `50-mine.yml` beside it holds your own values, which win. An update of the collection then replaces the example, and `diff` shows what is new in it. `update_check` reads the example from its new place. README, "Your own values in a file of their own" and "Moving from one file to two", new, with the move tried on the maintainer's deployment; the other sections, `docs/design.md` and the architecture diagram name the new files. **Action needed on an existing install:** none; one file keeps working, and the README says how to move.
- `dev/releasing.md`, "Announcing": the template puts "sacVB" with the version and the release name on a line of its own, then what changed, and the README's title after it. Before, all of it was one line, with the title first.

## [0.19.0] - 2026-12-22 — Inventory checked first

### 2026-12-22

#### Added

- `docs/release-tests.md`: the release test of `v0.19.0`, on `608e107`. Steps 1 to 9; the upgrade test from `v0.18.0`, where `sandbox` changed the stamp and nothing else; the first check of a refused inventory, six inventories, each refused with `changed=0`. Two observations, none a finding: a refused inventory no longer changes anything in the role `agentbox`, and Claude could not write `.git/config` this time, issue #48.
- `meta/updates.yml`: the entry for 0.19.0, with nothing to run.
- `docs/release-tests.md`: the check of a refused inventory, in "The steps".
- The role `agentbox` checks more of the inventory: `agentbox_sandbox_allow_write` holds only paths that start with `/` or `~/`; `egress_allowlist` only host names, with no scheme, port or path, in the role `egress_proxy` too; `agentbox_apt_packages` and `agentbox_apt_packages_extra` only names of Debian packages; `agentbox_peer_budget` and `agentbox_peer_max_bytes` are whole numbers above 0; and a list or mapping with a header but no items is refused with a message that says what to write. Found with links whose own line, `agentbox_peer_links:`, was still commented out: they became entries of `agentbox_sandbox_allow_write`, which Claude Code ignored with a warning at the start of a session. **Action needed on an existing install:** none, unless a run names a value it now refuses.
- `docs/design.md`, "Possible features": "SSH from a session", issue #51. Why a session reaches no host over SSH, the stock `CONNECT !SSL_ports` deny included; three ways, none tried: a tunnel through Squid, an ssh-agent socket, SSH outside the sandbox; what is open and what done would mean.

#### Changed

- The checks of the inventory in the role `agentbox` run first, from `tasks/check_inventory.yml`, before the role changes anything. Before, those of links, YOLO projects and Unix socket projects ran late, and a refused configuration could be applied in part, as the release test of `v0.18.0` observed. In a full `sandbox` run, `podman` and `egress_proxy` are still applied before them.
- `examples/group_vars/agent_sandbox.yml`: `agentbox_apt_packages_extra`, `agentbox_project_packages`, `agentbox_peer_links`, `agentbox_yolo_projects` and `agentbox_unix_socket_projects` are set to `[]` or `{}` instead of commented out, so that uncommenting only their items is a syntax error. Before, the items went to the list above: a project meant for Unix sockets would have become a YOLO project. `agentbox_peer_budget` stands before the links, no longer where the next link is added.

### 2026-12-21

#### Added

- README, "Browsing the agent's files": no git, build or test script in the mounted project, since its scripts, `.git/config` and hooks are the agent's and would run as you on the controller; "dubious ownership" left as it is; review and sign in a clone of your own.

## [0.18.0] - 2026-12-19 — Unix sockets per project

### 2026-12-19

#### Added

- `docs/release-tests.md`: the release test of `v0.18.0`, on `5dd0ddf`. Steps 1 to 9; the upgrade test from `v0.17.2`, where `sandbox` added `allowAllUnixSockets: false` and the stamp, nothing else; the known-unknowns session, with the same answers; the first release test of Unix sockets, LibreOffice included; the YOLO check and software per project; tmux, the shell, the managed `CLAUDE.md` and the editor in a short form. Two observations, none a finding: a configuration the role refuses can be applied in part, and Claude could write `.git/config` this time, issue #48. `docs/design.md` says that Unix sockets are release-tested. "Not covered yet" keeps a linked session in such a project.
- `meta/updates.yml`: the entry for 0.18.0, with one run, `sandbox --tags agentbox`, and the new variable `agentbox_unix_socket_projects`.
- Unix sockets per project, issue #44: `agentbox_unix_socket_projects`, empty by default, names the projects whose commands may create Unix sockets, which Claude Code's sandbox otherwise refuses and headless LibreOffice needs. They get managed settings of their own, `/etc/agentbox/managed-settings-sockets.json` or, for a YOLO project, `/etc/agentbox/managed-settings-yolo-sockets.json`, the same as the others but for `allowAllUnixSockets: true`; the launcher mounts them and says so at the start. With no project listed, the launcher renders as before. README, "Unix sockets", new; the examples show the variable, and `/var/tmp` in `agentbox_sandbox_allow_write`, commented. **Action needed on an existing install:** `sandbox --tags agentbox`, then start the sessions again.
- `docs/design.md`, "Unix sockets", a chapter of its own, moved out of "Possible features": the pieces, what it gives up, what was tested on the maintainer's working VM, and what is open. Found there: a command that can reach the session's own inbox, `cc-socks/<n>.sock`, can send it a message without a token and start a turn in an idle session, marked as from another session; `socketpair()` works with the switch off; a YOLO project's agent cannot turn the switch on in its own settings.
- `docs/release-tests.md`: the check of Unix sockets, switch off and on, in "The steps".

#### Changed

- The managed settings write `allowAllUnixSockets: false` out for every project not in `agentbox_unix_socket_projects`; before, the key was left out and Claude Code's default, the same, applied.

#### Decisions

- Unix sockets are opened per project, not for the whole deployment: `docs/design.md`, "Decisions" 27.

## [0.17.2] - 2026-12-19 — VirtualBox 7.0 is out of support

### 2026-12-19

#### Added

- `meta/updates.yml`: the entry for 0.17.2, with nothing to run. **Action needed on an existing install:** none.

#### Changed

- README, the note at the top and "Requirements", and `docs/virtualbox.md`, "The VirtualBox host": VirtualBox 7.0, the only series the collection is tested on, has had no support and so no security fixes since March 2025, by VirtualBox's list of old builds; 7.1 since March 2026. Only 7.2 is supported, not tested here yet. The note of `v0.17.1` said only that the newest releases are 7.2.

## [0.17.1] - 2026-12-19 — VirtualBox's uncertain future

### 2026-12-19

#### Added

- README: a note at the top, and a line under "What it protects, and what not": VirtualBox's future is in doubt, and with it the security fixes for the boundary between the VM and the host. Its development has slowed sharply since autumn 2026 and key developers are reported to have left; Oracle has not announced an end. Also that the collection is tested on VirtualBox 7.0.26 only, while the newest releases are 7.2. Alternatives: issue #49.
- `meta/updates.yml`: the entry for 0.17.1, with nothing to run. **Action needed on an existing install:** none.

#### Changed

- `docs/images/README_banner.png`: a new version, with the line "VirtualBox may not be a course of action worth pursuing."; the README's alt text names it.

## [0.17.0] - 2026-12-19 — VDI disks with discard

### 2026-12-19

#### Added

- `docs/virtualbox.md`, "Moving an existing VM to a VDI", new: a rebuild with the projects and Claude Code's state copied over, or a conversion of the disk by hand, which drops the snapshots. Both tried with the chapter's own commands on VMs built by `v0.16.0`; the first try found that VirtualBox 7.0.26 refuses `storagectl --name=SATA --hostiocache=on`, "Too few parameters", and takes the form with spaces. `docs/design.md`, "VDI disks with discard", "What is open", loses existing VMs; `docs/release-tests.md`, "Not covered yet", gains a move with a Claude login or repository tokens on the VM. Issue #30.
- `docs/release-tests.md`: the release test of `v0.17.0`, on `7bcbc60` with the release's entry in `meta/updates.yml`. The upgrade test from `v0.16.0`, where `provision` left the VMDK and the controller as they were and `sandbox` changed only the stamp; the first run of the check of the VM's disk, 1 GB written and deleted gone from the host within 10 seconds, from the base disk and from a snapshot's differencing image; steps 1 to 9. Only the `virtualbox_vm` role changes, so no checks of the launcher, the managed settings, the image or the editor, and no known-unknowns session. Two observations, none a finding: a newer Debian image downloaded, `.git/config` not writable for Claude again. "Not covered yet" loses VDI disks with discard; `docs/design.md`, "VDI disks with discard", says it is release-tested, and "What is open" loses the check. Issue #30.
- `meta/updates.yml`: the entry for 0.17.0, the first with nothing to run: existing VMs keep their VMDK, and the note points to the chapter on moving one. `update_check` lists it until the next `sandbox` run, which changes only the stamp. **Action needed on an existing install:** none.

### 2026-12-14

#### Added

- `docs/release-tests.md`, "The steps": the check of the VM's disk, for a release that changes the `virtualbox_vm` role: a VDI with discard on and the host I/O cache on; 1 GB of random data written and deleted, measured on the host without and with a snapshot; no port resets beyond those at boot; a VM of the previous release keeps its VMDK. "Not covered yet" points to it. Not yet run. Issue #30.

#### Changed

- VDI disks with discard merged into `main` from the branch `vdi-disks`, issue #30, not yet released: new VMs get a VDI, attached with discard, on a SATA controller with the host I/O cache on; VMs created by `v0.16.0` or earlier keep their VMDK. The docs and the release test step are recorded below under the branch. Its first release test is the next release's. `docs/design.md` moves "VDI disks with discard" out of "Possible features" into a chapter of its own, with "The design", "Why the host I/O cache", "What was tested" and "What is open", which gains the release test; "Done would mean" goes, as the issue's "Left before the merge" is done. `docs/virtualbox.md` names `v0.16.0` as the last release with VMDK; `dev/branches.md` lists no branch now. No conflict.

### 2026-12-13

#### Added

- `docs/design.md`, "VDI disks with discard", "What was tested", and `docs/virtualbox.md`, "VirtualBox 7.0 specifics", 6: what discard does on VirtualBox 7.0.26, measured on throwaway VMs with the host I/O cache on. Data written and deleted goes from the file on the host within seconds, from the base disk and from a snapshot's differencing image alike; data that was in the base when a snapshot was taken comes back only after the snapshot is deleted and the guest trims again after a reboot; `--compact` frees only blocks overwritten with zeros. Debian's cloud image mounts `/` with `discard` and turns on `fstrim.timer`, so the guest needs nothing added. "What is open" loses discard with snapshots and `fstrim` in the guest, and gains how long the cache holds and what the rolling snapshot means for space on the host. Issue #30.
- VDI disks with discard, on the branch `vdi-disks`, issue #30: `provision` converts Debian's cloud image to a dynamically allocated VDI (`qemu-img convert -O vdi -o static=off`) instead of a `monolithicSparse` VMDK, and attaches it with `--discard=on`, so the guest's discards can free blocks in the file on the host; by VirtualBox's manual, discard, `--compact` and `--resize` work on VDI only. Existing VMs keep their VMDK: `provision` does not touch the disk of a VM that exists, and `destroy` deletes whatever disks a VM has. `docs/virtualbox.md`, "Provisioning" and "VirtualBox 7.0 specifics", `docs/design.md`, "VDI disks with discard", and `docs/release-tests.md`, "Not covered yet", follow. Checked locally: the conversion as the role does it, read by VirtualBox 7.0.26 as a dynamic VDI; not yet on a VM.
- `docs/release-tests.md`: two observations of the release test of `v0.16.0` become issues: `.cc-writes` in a guarded project's `/work/.claude/`, a new item in "Not covered yet", issue #47; Claude not able to write `.git/config`, the item already there, issue #48.

#### Changed

- `main` merged into `vdi-disks`, issue #30, to bring it up to `v0.16.0`, software per project and packages from contrib. `docs/release-tests.md` and `CHANGES.md` conflicted: the item on software per project in "Not covered yet" goes, as in `main`; the branch's entries stay under `[Unreleased]`, above `[0.16.0]`.
- VDI disks with discard, issue #30: `provision` creates the SATA controller with the host I/O cache on (`storagectl --hostiocache=on`). With it off, VirtualBox's default, a guest's DISCARD on the VDI can hang for good, VirtualBox issue #897: on the maintainer's working VM, rebuilt with a VDI, the first `sandbox` run lost the disk, and `poweroff` hung until the VM's process was killed. Reproduced on a throwaway VM with many small files written and deleted, in the second round of ten; with the cache on, three runs of ten passed, and the maintainer's working VM, rebuilt again with it, ran `provision`, `sandbox` with three image builds, `changed=0` after, a session and a baseline snapshot without a port reset. `docs/design.md`, "VDI disks with discard", says why and what the cache costs; `docs/virtualbox.md`, "Provisioning" and "VirtualBox 7.0 specifics", 6, and `docs/release-tests.md`, "Not covered yet", follow. Existing VMs keep their controller.

## [0.16.0] - 2026-12-13 — Software per project and from contrib

### 2026-12-13

#### Added

- `docs/release-tests.md`: the release test of `v0.16.0`, on `ae4ff6f` with the release's entry in `meta/updates.yml` and the README's "needs v0.16.0". The upgrade test from `v0.15.0`, the checks of software per project and of packages from contrib in full, the YOLO check, tmux from the controller, the shell, the managed `CLAUDE.md` and the editor in a short form, and steps 1 to 9; no known-unknowns session, by the maintainer's decision, since the managed settings and Claude Code's version are as in `v0.15.0` and with neither new variable set the launcher renders as before. Six observations, none a finding: the release's entry corrected in the run; a refused recipe written before the refusal; `.cc-writes` in a guarded project; `.git/config` not writable for Claude again; a key scanner's patterns matching a token search; the editor's build faster. "Not covered yet" loses software per project, and names the launcher of `v0.16.0` among those without a known-unknowns session. README, "Software for one project" and "Open questions", and `docs/design.md`, "Software per project" and "Packages from contrib", say both are release-tested. Issues #43, #45.
- `meta/updates.yml`: the entry for 0.16.0: run `sandbox --tags agentbox`, which with neither new variable set changes only the stamp; the new variables `agentbox_project_packages` and `agentbox_apt_components`; no image, no scripts. README, "Packages from contrib" and "Software for one project": both need v0.16.0 or later.
- `docs/design.md`, "Packages from contrib", "What was tested": an installer from `contrib`, `ttf-mscorefonts-installer`, in a throwaway project on the maintainer's working VM. Squid refused its downloads from SourceForge, off the allowlist; its install step failed, and with it the build and the run, no image tagged. README "Packages from contrib", "Installers", says what holds, and that the role checks the package, not what an installer fetches; "What is open" keeps only installers that would not fail; `docs/release-tests.md`, "Not covered yet", follows. Issue #45.
- `docs/design.md`, "Packages from contrib", "What was tested": a new session of the project on its own image, with its packages and LibreOffice working; the "Fontconfig error: No writable cache directories" that font commands print in the sandbox changes nothing, since the system cache built by apt is valid and used. Issue #45.
- `docs/design.md`, "Packages from contrib", "What was tested": `apt_components` per project tried on the maintainer's working VM, from the branch alone, with the VM's patch for issue #44: the session image back on `main` under a new tag, `contrib` and `fonts-ibm-plex` in one project's image only; both images built, `changed=0` after. "What is open" loses "Per project on a VM". Issue #45.
- Packages from contrib per project, issue #45: `apt_components` in a project's entry of `agentbox_project_packages`, optional, `[main]` or `[main, contrib]`, with the same check as `agentbox_apt_components`. With `contrib`, the project's Containerfile adds it to its image's sources before its `apt-get update`, so the session image and other projects keep `main`; the step accepts `contrib` the session image's sources have already, since the project's image is built `FROM` it. Without the key the project's Containerfile renders as before, byte for byte, so no project's tag changes. README "Packages from contrib" and "Software for one project", the role's defaults, `examples/group_vars/agent_sandbox.yml`, `docs/design.md`, "Packages from contrib" and "Software per project", and the release test step for contrib follow. Checked locally, not yet on a VM.
- `docs/design.md`, "Packages from contrib", "What was tested": the maintainer's working VM runs the branch, `contrib` in the session image's sources and `fonts-ibm-plex` with `poppler-utils` in a project's image. Issue #45.
- `docs/design.md`, "Packages from contrib", "What was tested": a try on the maintainer's working VM with `fonts-ibm-plex`, from a scratch merge with `project-software`. `contrib` under the old tag refused; under a new one the session image and a project image `FROM` it built with `Components: main contrib` and the package, then `changed=0`; the session image 43 MB larger. "What is open" drops the try. Issue #45.
- `agentbox_apt_components`, default `[main]`: `[main, contrib]` adds Debian's `contrib` to the session image's sources, for trixie, trixie-updates and trixie-security, so `agentbox_apt_packages_extra` can install a package from it, such as `fonts-ibm-plex`; images built `FROM` the session image have the same sources. The role refuses anything but `main` and `contrib`, and a list without `main`, before it renders the recipe. The Containerfile's new `RUN` step fails the build if the base image's sources are not the `Components: main` it changes. `[main]` renders the Containerfile as before, so an existing tag stays; `contrib` needs a new `sandbox_image_tag`. README "Packages from contrib", new; `examples/group_vars/agent_sandbox.yml` has the setting commented out; `docs/release-tests.md` gets its check, and "Not covered yet" an installer from `contrib` that downloads from a host off the allowlist. On the branch `apt-contrib`, issue #45.
- `docs/release-tests.md`, "The steps": the check of software per project, for a release that changes it, the launcher or the session image's recipe. Not yet run. Issue #43.
- `docs/design.md`, "Possible features": "Packages from contrib". The image's Debian sources have `main` only, so a package from `contrib` such as `fonts-ibm-plex`, in `contrib` in trixie, cannot be installed. Open: the scope, the session image or per project, the shape, a list of components or a switch, installers in `contrib` that download from hosts off the allowlist, and the new tag a changed list needs. On the branch `apt-contrib`, issue #45; `dev/branches.md` lists it.
- README, "Software in the image": new part "Which image, and what a package adds". The launcher's `# Runs` line names the image a session starts with, and `podman images` as `agent` lists every image, old tags included. What packages would add shows in a container of the image, as root inside it, removed afterwards: `apt-get install --no-install-recommends --assume-no` lists them and the space they take. Where apt needs nothing beyond the packages named it does not ask, so they are installed, into that container only. Tried on the maintainer's working VM: `build-essential` 48 new packages and 285 MB, `tree` 132 kB.

#### Changed

- `dev/branches.md`: `vdi-disks` in work. Issue #30.
- `docs/design.md`, "Packages from contrib", "What is open": installers in `contrib` that fetch from outside Debian, as one open point with its issue, #46: whether and how to support them, the tag, and those that would not fail.
- Packages from contrib merged into `main` from the branch `apt-contrib`, issue #45, not yet released: `agentbox_apt_components` for the session image and `apt_components` for a project's image, with the docs and the release test step recorded below under the branch. Its first release test is the next release's. `dev/branches.md` lists no branch now; `docs/design.md` no longer calls it a branch. No conflict.
- `main` merged into `apt-contrib`, issue #45: software per project, issue #43, now in `main`. The docs conflicted where both added a section: "Software per project" before "Packages from contrib" in `docs/design.md`, its TOC rebuilt and the link to contrib's "What is open" in `docs/release-tests.md` moved to the shifted anchor; the image bullet names both ways to add a package; "Packages from contrib" taken out of "Possible features", as on the branch; both release test steps kept.
- `agentbox_apt_components` comes before `agentbox_apt_packages_extra`, in the role's defaults and in `examples/group_vars/agent_sandbox.yml`: where the packages may come from, then which. Issue #45.
- Software per project merged into `main` from the branch `project-software`, issue #43, not yet released: `agentbox_project_packages`, the project's image and the launcher's choice of it, with the docs and the release test step recorded below under the branch. Its first release test is the next release's. `dev/branches.md` drops the branch; `docs/design.md` and `docs/release-tests.md`, "Not covered yet", no longer call it a branch. Only CHANGES.md conflicted.
- `dev/branches.md`: `project-software` on trial, installed on the maintainer's working VM since 2026-12-11. Issue #43.
- `main` merged into `project-software` again, issue #43: `apt-contrib` on trial in `dev/branches.md`, the possible feature "Packages from contrib" (issue #45) in `docs/design.md`, and the rule in `.claude/CLAUDE.md` that a confirmed change covers its git operations. Only CHANGES.md conflicted.
- `main` merged into `project-software`, issue #43, to bring it up to `v0.15.0`, YOLO projects, and the README's "Which image, and what a package adds". The launcher conflicted, resolved as in the scratch merge that sandbox-vm runs: the YOLO block first, then the project image check, `$settings` checked after both. README and `docs/design.md` conflicted where both added a section: "Which image, and what a package adds" before "Software for one project", "YOLO projects" before "Software per project", so the released anchors stay. The branch's entries stay under `[Unreleased]`, out of `[0.15.0]`.
- Software for one project, issue #43: README "Software for one project" says which image a project runs, from the launcher's line for it, and how to measure what packages add to a project's image: the command of "Which image, and what a package adds" with the project's image in place of the session image's; for the next image's size over the session image, the session image and the project's whole list, with a second call for entries with `recommends: true`. The launcher's line tried on the maintainer's working VM, as was the measuring with the session image and with `rh1-arge`'s image name.
- `dev/branches.md`: `apt-contrib` on trial, installed on the maintainer's working VM. Issue #45.
- `.claude/CLAUDE.md`, "Rules": a yes to a change, its files and commit message shown first, now also covers the git operations it needs afterwards, staging, the commit and the push of that commit to its branch, without a further ask. Not covered: a change not shown, a force push, a rewrite of pushed history and tags. GitHub releases and writes to the issue tracker still get their own ask.
- `docs/design.md`: "Packages from contrib" moves from "Possible features" to a section of its own, after "YOLO projects", with the pieces, what was decided and tested, and what is open: the per-project setting, a try on a VM, installers that download at install time, and the entry in `meta/updates.yml`. Issue #45.

#### Decisions

- Packages from contrib, issue #45: a component setting beside each package list, `agentbox_apt_components` for the session image and, once `project-software` (issue #43) is in `main`, `apt_components` in a project's entry for that project's image, so one project's need does not rebuild every project image. A list, not a switch, in the shape of Debian's `Components:` line; `non-free` refused until a package needs it. Not per package: apt applies its sources to a whole call, and a package's component can change between Debian releases.

### 2026-12-12

#### Changed

- `main` merged into `project-software`, issue #43: the scratch merge for trying two features on one VM (`dev/testing.md`), `tmp` in `build_ignore`, and the possible feature "Unix sockets in the sandbox" (issue #44). Only CHANGES.md conflicted.
- Software per project, issue #43, tried on the maintainer's working VM with a YOLO project, from a scratch merge with `yolo-projects`: `rh1-arge` with `libreoffice-calc-nogui` and `python3-uno` got an image of its own, 1.66 GB on the session image of 870 MB; its session ran that image in bypass mode with the YOLO managed settings, its shell the same image, with the packages. A project left out of the list lost its mapping and kept its image. `docs/design.md`, "Software per project", "What was tested", and the size in README "Software for one project" follow.
- Software per project, issue #43: README "Software for one project" gives the complete command, `ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox`, too, as the rest of the README does since the change below.
- Software per project, issue #43: a project's name in `agentbox_project_packages` may hold only `a-z` and `0-9`, with `.`, `_` or `-` only between them, never two in a row. The check allowed `__` and a run of `-` as well, as image names do, which the docs' "single" did not say; stricter now, so the rule fits in a line. The error message, the role default's comment, README "Software for one project", with names that pass and names that are refused, and `docs/design.md`, "Software per project", say so; `examples/group_vars/agent_sandbox.yml` says it beside the project's name.

### 2026-12-11

#### Added

- Software per project, on the branch `project-software`, issue #43: `agentbox_project_packages`, empty by default, gives a project an image of its own, `localhost/agentbox-<project>:<sandbox_image_tag>-<tag>`, built `FROM` the session image with the project's Debian packages on top, from `/etc/agentbox/projects/<project>/Containerfile` and with the session image's one-tag-one-build rule; its sessions and its shell run it, and the launcher says so at the start. apt installs with `--no-install-recommends`, as for the session image; an entry `{ name: <package>, recommends: true }` installs that package's Recommends too, in a second `apt-get install`, and a package listed both ways is refused. A changed list needs a new `tag` for that project; a new `sandbox_image_tag` builds every project image again by itself. The run refuses a project name that is no valid image name, a bad tag and anything that is not a Debian package name, and checks each image for its uid and packages after the build. A project taken out loses its recipe, not its image. Empty, nothing is built and the launcher renders as before, byte for byte. README, "Software for one project", new, and an open question; `docs/design.md`, "Software per project", new, with the image bullet, "The policy surface" and Extension points 3; `docs/release-tests.md`, "Not covered yet"; an example in `examples/group_vars/agent_sandbox.yml`. Checked locally, not yet on a VM.

#### Changed

- Software per project, issue #43, tried on the maintainer's working VM, merged into `yolo-projects` for the try: the first build installed nothing, because a Jinja comment with `{#-` in `Containerfile-project.j2` took the newline before `RUN`; the check after the build failed the run, and the comment is a Containerfile comment now. Then the refusal of a changed recipe under the old tag, the build under a new one and `changed=0`; a session and a shell in the project with its packages, `psmisc` as a Recommends of `procps` with `recommends: true`, and a YOLO project without them, still in bypass mode; `--check --diff` before the build; the project's layer 2.48 MB on a session image of 870 MB. Then a new `sandbox_image_tag` as an extra var: the project image built again under the new tag without a change to its own, `changed=0` after; back to the old tag, nothing built. README "Software for one project" and "Open questions", `docs/design.md`, "Software per project", and `docs/release-tests.md`, "Not covered yet", follow.

#### Decisions

- Software per project: an image per project `FROM` the session image, rather than one image with every project's packages; Debian packages only, no build steps of the inventory's own; `--no-install-recommends` by default, Recommends chosen per package, not per project; the tag is the session image's tag, `-`, and the project's own, bumped by hand only for a changed list. Decided with the maintainer, recorded in `docs/design.md`, "Software per project". Issue #43.

## [0.15.0] - 2026-12-12 — YOLO projects ¯\\(°_o)/¯

### 2026-12-12

#### Added

- `docs/release-tests.md`: the release test of `v0.15.0`, on `08a6ef2` with the release's entry in `meta/updates.yml`. The upgrade test from `v0.14.0`, the YOLO check, tmux from the controller, the shell, the managed `CLAUDE.md` and the editor in a short form, and steps 1 to 9; no known-unknowns session, by the maintainer's decision, since with no YOLO project the managed settings render as before. All passed. Observations: an old controller copy of `agentbox-remote` reported by `update_check`, a slow first editor build, Claude writing `.git/config` where `v0.13.0` and `v0.14.0` could not, and a YOLO project's `settings.json` held by Claude Code's own placeholder until Claude's Write tool created it. `docs/design.md`, "YOLO projects", and "Not covered yet" drop the release-test check. Issue #38.
- `meta/updates.yml`: the entry for 0.15.0: run `sandbox --tags agentbox`; the new variable `agentbox_yolo_projects`; no image, no scripts.
- `docs/design.md`, "YOLO projects", "What was tested": a second try on the maintainer's working VM, a new YOLO project beside a guarded one, Claude Code 2.1.336. In the YOLO project a hook Claude writes runs in the same session already, `claude` started from `bash` is in bypass mode, and the login is the sandbox's placeholder to `stat`. In the guarded one Claude's tools are refused in `/work/.claude/` and the state directory's `settings.json`, in bypass mode too, sandboxed commands find both read-only, and a hook planted there does not run. "What is open" keeps a status line the agent sets where the deployment sets none, a sandboxed command on `settings.json` in a YOLO project, and the release-test check. README "YOLO projects" and `docs/release-tests.md`, the check and "Not covered yet", follow. Issue #38.

- `docs/design.md`, "Possible features": "Unix sockets in the sandbox". The commands Claude runs cannot create a Unix socket, which headless LibreOffice needs for its pipe, besides a writable `/tmp` or `/var/tmp`; tried on the maintainer's working VM with `/var/tmp` in `agentbox_sandbox_allow_write` and `allowAllUnixSockets` added to the managed settings by hand. The sockets that listen in a session container, all Claude Code's. Open: the scope, for the whole deployment or per project, what Claude Code's socket for messages between sessions accepts, whether a YOLO agent can switch it on itself, `/tmp` in the write list, and other tools. Issue #44.

#### Changed

- `yolo-projects` merged into `main`, issue #38: YOLO projects are in the collection from the next release on. `dev/branches.md` drops the branch's line. The issue stays open until the release-test check has run.
- YOLO projects, issue #38: their managed settings set `defaultMode: bypassPermissions`, so a `claude` started by hand in `agentbox <project> bash` is in bypass mode too, not in Claude Code's default auto mode; and they carry the status line from `agentbox_claude_status_line` too, which wins over one the agent sets, where before a YOLO session showed none until the agent set one. Decision 26 says why. README "YOLO projects", "Claude Code's own sandbox" and "A status line", `docs/design.md`, the role's defaults and the template's header follow.
- `main` merged into `yolo-projects`, issue #38: the scratch merge for trying two features on one VM (`dev/testing.md`), `tmp` in `build_ignore`, and the possible feature "Unix sockets in the sandbox" (issue #44). Only CHANGES.md conflicted.
- `docs/design.md`, "Unix sockets in the sandbox": "Done would mean" adds the examples, which show the switch and `/var/tmp` in `agentbox_sandbox_allow_write`, commented, with headless LibreOffice as the reason and a note to leave `/tmp` out. Issue #44.
- `galaxy.yml`: `tmp` in `build_ignore`. A build or an install from the clone's directory left out only `.git` and `*.tar.gz`, so it packed the ignored scratch directory `tmp/` too, with a try installed there and a scratch merge (`dev/testing.md`, "Two features on one VM"); every install from the clone into `tmp/` carried the one before. Checked with two builds from the same tree, before and after: only `tmp/` drops out.
- `dev/testing.md`, "Two features on one VM", new: two unfinished features are tried together through an uncommitted merge in a worktree under the clone's `tmp/`, which `.gitignore` keeps out, installed from that worktree into `tmp/agent-sandbox-try`, where the try outlasts a reboot; conflicts in `roles/`, `playbooks/` and `meta/` resolved by hand, those in `CHANGES.md` and the docs left; a new commit on either branch needs a new merge. It replaces the throwaway branch that merged both. `dev/branches.md` calls them scratch merges, still not listed.
- `.claude/CLAUDE.md`, "Rules": where the README tells you to run or apply a playbook, it gives the complete `ansible-playbook tutner.agent_sandbox.<playbook>` command, in a bash block where the sentence is an instruction; a mention that only names a playbook may stay short.
- YOLO projects, issue #38: README "YOLO projects" gives the complete command, `ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox`, too, for naming the projects and for making one guarded again, as the rest of the README does since the change below.
- README: wherever it tells you to run or apply a playbook, it gives the complete command, `ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox`, not `sandbox --tags agentbox` or `--tags agentbox` alone: the session limits in "Tuning the VM", the shell window, the editor's licence, its removal and VS Code's update, the status line, the managed `CLAUDE.md`, the Agent Intercom's links and their removal, extra packages, and `update_check`'s stamp after a run with `--tags`.

### 2026-12-11

#### Changed

- `main` merged into `yolo-projects`, issue #38, to bring it up to `v0.14.0`, the shell beside Claude. Only CHANGES.md and `examples/group_vars/agent_sandbox.yml` conflicted: there the YOLO example before the section `agentbox --tmux`; the YOLO entries stay under `[Unreleased]`, out of `[0.14.0]`. The launcher merged without a conflict.
- `main` merged into `yolo-projects`, issue #38, to bring it up to `v0.13.0`. The conflicts with the managed `CLAUDE.md` resolved by keeping both: in `roles/agentbox/defaults/main.yml` and `tasks/main.yml` the YOLO variables and tasks before the `CLAUDE.md`'s; in the launcher, the managed settings mounted from `$settings`, the YOLO file or the default, and the `CLAUDE.md` after them; in `docs/release-tests.md`, "The steps", the YOLO check after the `CLAUDE.md` check. The two YOLO entries of 2026-12-08 stay under `[Unreleased]`, out of `[0.13.0]`.

### 2026-12-08

#### Added

- YOLO projects: `agentbox_yolo_projects`, empty by default, names the projects whose agent may change its own harness. The role renders a second managed settings file, `agentbox_yolo_managed_settings_path` (`/etc/agentbox/managed-settings-yolo.json`), from the same template: the `sandbox` block and the deny rules on the login and `/run/agentbox` stay; the Edit denies on Claude Code's `settings.json` and `/work/.claude/**`, `allowManagedHooksOnly`, the inventory's `statusLine` and `defaultMode` are left out. With no projects listed the file is removed. The launcher mounts it for those projects, starts `claude` with `--dangerously-skip-permissions` when no other command is given, interactive sessions too, says so at the start, and `--list` marks them `yolo`. The role refuses a link between a YOLO project and a guarded one. Hooks, mods and a status line the agent writes run outside the inner sandbox, with the login and the tokens readable. README: new section "YOLO projects", and a bullet under "What it protects, and what not"; "Configure", "Claude Code's own sandbox" and "A status line" point to it. `docs/design.md`: new section "YOLO projects" with what is open, Decision 26, and the managed settings bullet, "The policy surface", "The launcher contract", "Agent Intercom" and the open item on instructions follow. `docs/release-tests.md`: the check for a release that changes the managed settings or the launcher, and "Not covered yet": not run on a VM. `examples/group_vars/agent_sandbox.yml` has it commented out. With the list empty, the launcher differs only in naming the managed settings file through a variable, so `sandbox` rewrites it on an existing install. **Action needed on an existing install:** none; to use it, set `agentbox_yolo_projects` and run `sandbox --tags agentbox`.
- `docs/design.md`, "YOLO projects": "What was tested", a try on the maintainer's working VM with Claude Code 2.1.336, not a release test. Claude's Edit and Write tools wrote in `/work/.claude/`, bypass mode without a prompt, in an `--auto -p` run too, though Claude Code's documentation says it asks for protected directories; a hook written that way ran after a restart; a sandboxed command wrote a new file in `/work/.claude/`; a host off the allowlist stayed denied. "What is open" drops the question on protected directories and adds: whether a sandboxed command in a guarded project can write `/work/.claude/` (hypothesis: the Edit deny becomes a write deny for commands), the login checked with `stat`, `claude` started from `bash` in auto mode with `defaultMode: bypassPermissions` proposed, a status line from the state directory, and the guarded comparison. README "YOLO projects" and `docs/release-tests.md`, "Not covered yet", follow.

## [0.14.0] - 2026-12-11 — A Shell beside Claude

### 2026-12-11

#### Added

- `docs/release-tests.md`, "The release test of v0.14.0", on `76f6a18` with the fix below, Claude Code 2.1.336, `rt-vm` at 4 GB: the upgrade from `v0.13.0` (`changed=2`, the launcher and the stamp, then `changed=0`, with a session running); the new check of the shell (the `permanent` token named and pushing from the shell window, a `session` token reaching a shell window opened before the session, a shell started while a session holds it naming it and pushing, the token gone from an open shell at the session's end, by `exit` and by `tmux kill-session`, `kill -9` on the shell's client, `agentbox_tmux_shell: false`); tmux from the controller in full; the managed `CLAUDE.md` and the editor in a short form; steps 1 to 9, `sandbox` `changed=35`. No known-unknowns session, by the maintainer's decision. Four observations: the script named with its path in `meta/updates.yml`, fixed; empty `.run-<project>` directories staying on the tmpfs, by design; `.git/config` not written by `git push -u` again; the token's prefix a weak search.
- `docs/release-tests.md`, "The steps": a check of the shell beside Claude, for a release that changes the launcher. In two projects with a `session` and a `permanent` token: the shell window under `--tmux`, the shell without Claude's login or API key, the `permanent` token named and pushing, a `session` token reaching a shell opened before the session and leaving it at the session's end, a shell started while a session holds it naming it and pushing, the token directories read-only, a second shell refused, the shell's end by `exit`, by Claude's end and by `kill -9` on its client leaving no container and an empty `.run-<project>`, and `agentbox_tmux_shell: false`.
- `meta/updates.yml`: the entry for 0.14.0, `sandbox --tags agentbox`, the new variable `agentbox_tmux_shell`, `examples/agentbox-remote` changed, no image change.

#### Changed

- `galaxy.yml` and the README's pinned install examples at `v0.14.0`. README "A shell beside Claude": the shell needs v0.14.0 or later.
- After the release test: `meta/updates.yml`, the entry for 0.14.0, names the controller script `agentbox-remote`, as every earlier entry does, instead of `examples/agentbox-remote`, which `update_check` reported as a second script, not installed. `docs/design.md`, "Sessions that outlive the connection": a shell started while a session holds a `session` token is tested, no longer "not tested". `docs/release-tests.md`, "Not covered yet": the shell's item becomes `/exit` in the pane with the shell window, tested on the maintainer's working VM only; the item on the known-unknowns session adds the launcher of `v0.14.0`.
- `tmux-shell` merged into `main`, issue #39. `dev/branches.md` drops its line; `docs/design.md` no longer names the branch. `docs/release-tests.md`, "Not covered yet": whether `git add -A` inside Claude's sandbox stages the `/dev/null` stand-ins links issue #41.

- `agentbox --shell`, and with it the shell window of `--tmux`, gets the project's repository tokens, read-only as in the session, so that git there can push, pull and clone: the `permanent` directory always, and the `session` tokens in use while a session holds them. The session now takes its `session` tokens into one directory per project, `.run-<project>`, instead of one per run, `.run-<project>-<pid>`: emptied at its start of what a session killed past its trap left, the waiting directory renamed first as before, its tokens moved in, emptied again at its end, the directory kept. The shell mounts that directory itself, so it sees a `session` token exactly while a session holds it, whichever started first. The shell names the tokens it has at its start. Whatever runs in the shell can read them, with no inner sandbox in between. The editor stays without tokens. Issue #37, decided by the maintainer. Tested on the maintainer's working VM: with two `permanent` tokens under `--tmux`, both named at the shell's start, a push from the shell window, both token directories mounted read-only in the shell's container; with a GitHub test token and `git push --dry-run`, a `permanent` token in the shell, a `session` token reaching a shell opened before the session and leaving it at the session's end, the session's own git with `.run-<project>`, `tmux kill-session` with the shell window open emptying `.run-<project>`, and `agentbox_tmux_shell: false`, one window, cleaned up by `exit` and `tmux kill-session`, `--shell` on its own. `token_name` moves up in the launcher, before `--shell`. README, "A shell beside Claude" and "Repository tokens"; `docs/design.md`, "The launcher contract", "Sessions that outlive the connection", where the open point becomes the decision, with a new one, a token left by a session killed past its trap, "In the session" of "Repository tokens", Decisions 22 and 24; the comments of `agentbox_tmux_shell` and of `git_token`'s removal. Not tested: a shell started while a session holds a `session` token, in `docs/release-tests.md`, "Not covered yet". **Action needed on an existing install:** `sandbox --tags agentbox`; an open shell gets the tokens at its next start.
- `main` merged into `tmux-shell`, issue #39, to bring it up to `v0.13.0`. Only CHANGES.md conflicted: the two entries of 2026-12-10 for `--shell` stay under `[Unreleased]`, out of `[0.13.0]`.

### 2026-12-10

#### Added

- `docs/design.md`, "Sessions that outlive the connection", "What is open": a shell that can push. The shell window has no repository tokens, so git there asks for a username on a push; seen on the maintainer's working VM, where the same push went through in the session. Open whether the shell gets the project's tokens, readable by whatever runs in it, or pushing stays the session's job; the editor would follow. Issue #37.
- A shell in the project's sandbox, beside Claude: `agentbox --shell <project> [command ...]` runs `bash`, or the command, in `agentbox-<project>-shell`, a container of its own on the project's `/work`, from the session's image with the session's limits and the git ignore file, and without Claude Code's state, the repository tokens or the API key. One per project, refused for a project that does not exist; `--list` shows it as `shell`; a lost terminal stops it. `agentbox_tmux_shell`, on by default, makes it the second window, `shell`, of every `--tmux` session, which starts detached at the terminal's size with `claude` current; the launcher stays the pane's own command, and an EXIT trap, set before its first refusal, ends the tmux session when it ends, which stops the shell too. The session's, the shell's and the editor's `podman run` lines now take what they share from two macros, `run_policy` and `git_ignore`; rendered, the session's and the editor's lines are as before. A first version, a shell as `agent` on the VM, was tried on the maintainer's working VM and dropped: it gave nothing an SSH login does not. README, "A shell beside Claude", new, and the command lists of "The launcher" and "From the controller"; `examples/agentbox-remote` names `--shell` in its usage; `docs/design.md`, "The launcher contract", "Sessions that outlive the connection", Decision 22, and in "The editor", "What is open", container names that collide; `examples/group_vars/agent_sandbox.yml`. Tested on the maintainer's working VM, the tmux side with the first version, `--shell` and the macros with this one, with Claude Code 2.1.336: `docs/design.md`, "Sessions that outlive the connection"; `agentbox_tmux_shell: false`, a `session` token under the shell window and a release test not yet: `docs/release-tests.md`, "Not covered yet". **Action needed on an existing install:** `sandbox --tags agentbox`; `agentbox-remote` on the controller, for its usage text only.

## [0.13.0] - 2026-12-11 — Managed CLAUDE.md

### 2026-12-11

#### Added

- `docs/release-tests.md`, "The release test of v0.13.0", on `81e6db2` with Claude Code 2.1.336, `rt-vm` at 4 GB: the upgrade from `v0.12.0` (`changed=3`, the file, the launcher and the stamp, then `changed=0`; a session started before the run without the file, a new one with it read-only); the check of the managed `CLAUDE.md` (the file named as the agent's source, a refused host and a failed git authentication reported with nothing else tried, `/memory` listing it, the extra lines in a new session only); the known-unknowns session as in `v0.12.0`; `--tmux` and the editor in a short form; steps 1 to 9, `sandbox` `changed=35`, one more for the file. Six observations: `snapshot take` ends the sessions; `.git/config` not written by `git push -u` again; a long tool result kept whole only in the state directory's `tool-results/`; the editor's default port taken on the controller; `grep` answering as `ugrep`; the agent setting a git identity of its own with `-c`, issue #32.
- `meta/updates.yml`: the entry for 0.13.0, `sandbox --tags agentbox`, the new variable `agentbox_claude_md_extra`, no image change.
- `docs/release-tests.md`, "The steps": a check of the managed `CLAUDE.md`, issue #33, for a release that changes its template, the launcher or Claude Code's version. In `--auto -p` runs in a project without a token, the agent gives the file's points and names it as its source, reports a refused host and a failed git authentication and stops, with nothing else tried in the transcript; `/memory` lists the file; a line from `agentbox_claude_md_extra` reaches a new session, not one started before. "Not covered yet" now says the check is written but has not run.

#### Changed

- `galaxy.yml` and the README's pinned install examples at `v0.13.0`. README "The managed CLAUDE.md": the file needs v0.13.0 or later.
- After the release test, issue #33: `docs/design.md`, "A managed CLAUDE.md for every session", says tested, "What is open" becomes the release test's result and "Done would mean" becomes "Done", nothing open; "How they were tested" adds 1 to 4 on 2026-12-11. README, "Open questions", drops the managed `CLAUDE.md`; `docs/release-tests.md`, "Not covered yet", drops its item.
- `claude-md` merged into `main`, issue #33; `dev/branches.md` drops its line, and `docs/design.md` and `docs/release-tests.md` no longer name the branch.
- Headings renamed to name the thing: `docs/design.md`, "A managed CLAUDE.md for every session", was "Telling the agent where it runs"; README, "The managed CLAUDE.md", was "What the agent is told". The links, the TOCs, the comments in `roles/agentbox/defaults/main.yml` and `examples/group_vars/agent_sandbox.yml`, and the earlier entries under `[Unreleased]` follow.
- `docs/design.md`, "A managed CLAUDE.md for every session": what is open is now only that no release test has run the check. "Done would mean" leaves the agent-tools paragraph to "Tools the agent writes for itself", which already has it, and "What exists" no longer calls the managed `CLAUDE.md` planned only for agent tools.

### 2026-12-10

#### Added

- New `dev/branches.md`: the unfinished features on branches, one line each with its issue and a one-word status (`in work`, `trial`, `ready`), edited on `main` only, so it never conflicts in a merge; the details stay in the branch's issue, which carries the label `branch`. Listed: `yolo-projects` (issue #38), `claude-md` (issue #33) and `tmux-shell` (issue #39), all on trial. `dev/testing.md`, "Unfinished features on branches", points to it; `.claude/CLAUDE.md` lists it as context, and a feature branch gets an issue.
- `docs/design.md`, "Possible features": "A shell with a git prompt", planned, issue #36. zsh with a `vcs_info` prompt that shows the branch, for the sandbox account on the VM and the image's `dev` user, always on: `zsh` on the VM and in `agentbox_apt_packages`, a system-wide addition to `/etc/zsh/zshrc`, zsh's first-run wizard kept away, `agentbox --shell` starting `zsh`, and a new `sandbox_image_tag`. What is open: Claude Code runs its Bash tool in `$SHELL`, so `dev` may keep bash with only `--shell` on zsh; the Ansible account; the container's hostname in the prompt; the cost of the dirty check; tmux windows.

#### Changed

- Managed `CLAUDE.md`, the second bullet: `/work` and Claude Code's state directory last, rendered from `agentbox_claude_config_dir`, with what it holds (login, transcripts, memory); the rest of the home directory goes. Tried on the maintainer's working VM, the old wording made the agent take its auto-memory to be lost with the home directory; with the new one, a new session named `/home/dev/.claude` with its memory as lasting. The file now costs 539 tokens in `/context`. README, "The managed CLAUDE.md", says so too.
- README, "The managed CLAUDE.md": a running session keeps the file it started with, even when it reads it again, because the playbook replaces the file and the session's mount still shows the old one; replaces "not tested".

#### Decisions

- Managed `CLAUDE.md`, issue #33: one file for all sessions, lines per project are a feature of their own, issue #40; `agentbox_claude_md_extra` adds lines, and no variable replaces the text, so that a deployment cannot drop the token and authentication rules by accident. Recorded in `docs/design.md`, "A managed CLAUDE.md for every session".

#### Notes

- `docs/design.md`, "A managed CLAUDE.md for every session": "What is open" split into "What was tried", "Decided" and what is still open, from a run on the maintainer's working VM with Claude Code 2.1.336. The file cost 498 tokens in `/context`, the only memory file there; asked what lasts, the agent named `/work/.agentbox-tmp`; asked to fetch a host off the allowlist, it tried the Bash tool's `allowed_domains`, which the managed settings refused, got Squid's 403, reported the host and stopped; asked to clone and push a private repository without a token, it reported git's message and stopped; `agentbox_claude_md_extra` is rendered at the end and a new session gave its line, a running one did not. Still open: a release test step. README, "Open questions", and `docs/release-tests.md`, "Not covered yet", follow. "Tools the agent writes for itself" no longer calls the file's loading and cost open, only what its paragraph adds.

### 2026-12-09

#### Added

- `docs/design.md`, `virtualbox_vm`, "What is open", from one run on the maintainer's working VM: a kernel oops in `vmwgfx`, the VMSVGA driver, after which the console never redrew and a shutdown stopped half way until a hard poweroff; `serial-getty@ttyS0` restarting every ten seconds, because the image boots with `console=ttyS0` and the VM has no serial port; and VirtualBox's `TM: Giving up catch-up attempt` throughout the run on a host that did not swap, which the README so far puts down to swapping; the crash issue #35, the serial port issue #34.

#### Changed

- Managed `CLAUDE.md`, the token bullet: tokens are one per repository path, `git ls-remote` in the repository is the check, and a script may get the token from `git credential fill`, asked with the repository's path, for the forge's API, kept in a variable and never printed. Tried on the maintainer's working VM, the earlier wording ("for HTTPS", "git gets them through its credential helper") made the agent refuse to use a repository token for GitLab's API, which the design does not rule out. `docs/design.md`, "A managed CLAUDE.md for every session", "Whether the agent follows it", records it, and that with the new wording the agent filed the issues through the API; the token was found neither in the transcripts, the state directory nor `/work`.

### 2026-12-08

#### Added

- Managed `CLAUDE.md` for every session, issue #33, on the branch `claude-md`: the `agentbox` role renders `templates/CLAUDE.md.j2` to `agentbox_claude_md_path` (`/etc/agentbox/CLAUDE.md`), owned by root, and the launcher mounts it read-only at `agentbox_claude_md_target` (`/etc/claude-code/CLAUDE.md`) and refuses to start without it. The text is the draft from `docs/design.md`, after a line that says where it comes from; `agentbox_claude_md_extra`, empty by default, is appended for a deployment's own lines. README, "The managed CLAUDE.md", new, with "guidance, not a control", and an item in "Open questions"; an example in `examples/group_vars/agent_sandbox.yml`. `docs/design.md`, "A managed CLAUDE.md for every session": built, tried on the maintainer's working VM, not in a release test; `docs/release-tests.md`, "Not covered yet": what a test has to show. Tried once on the maintainer's working VM, together with the YOLO try: asked where it runs, a new session's agent with Claude Code 2.1.336 gave the file's points, and `/memory` lists `/etc/claude-code/CLAUDE.md`; it read "a disposable VM" as one that goes away after the session, so the first bullet now says the container is removed when the session ends; asked again, the agent said so, and named the file as its source, but took the temp directory in `/work` to be lost, so the second bullet now says it lasts, only with `agentbox_work_tmpdir` on. README: `/memory` lists the file but cannot open it. `docs/release-tests.md`, "Not covered yet": two observations from that try, Claude Code's git status at the start of a session listing `.agentbox-tmp/` as untracked though git ignores it, and the sandbox's `/dev/null` stand-ins listed as untracked inside the sandbox only. **Action needed on an existing install:** `sandbox --tags agentbox`, which renders the file and the launcher; the launcher refuses to start a session without the file.
- `docs/design.md`, "Possible features": "A managed CLAUDE.md for every session", planned, issue #33. One managed `CLAUDE.md` for every session, rendered by the role to `/etc/agentbox/CLAUDE.md` and mounted read-only at `/etc/claude-code/CLAUDE.md`, with a short default text and `agentbox_claude_md_extra` for a deployment's own lines. A draft of the text: a rootless container without root, only `/work` lasts, the inner sandbox, the allowlist, tokens from outside and never read, a failed authentication reported and not worked around. Guidance, not a control. What is open: whether Claude Code 2.1.336 reads the file, its cost in context, one file or one per project, extra lines or a whole text, a running session, whether the agent follows it. "Tools the agent writes for itself" now plans its paragraph in that file instead of a `CLAUDE.md` of its own, and moves the open item there.
- README, "Browsing the agent's files", new: a file browser on the sandbox account without an SSH login for it, through `sshfs` or `sftp` with the SFTP server started as `agent` by sudo from the account Ansible uses; why to name the directory, why a file manager's own `sftp://` cannot do it, and that mounting all of `/home/agent` shows the logins and tokens. Listed in the table of contents. Tried on the maintainer's working VM: the mount, `.ods` files opened and saved through it, their lock files owned by `agent:agent`; `sftp` starting in the directory its address names.
- `dev/testing.md`, "Unfinished features on branches": a try installed from a branch with `git+file://<repo>,<branch>`, so it survives a reboot and is independent of the working tree; each unfinished feature on a branch of its own, `main` for finished work, fixes and docs; a throwaway branch that merges two features tried on one VM; and that every `sandbox` run on a VM with a try has to go through the try.
- `docs/release-tests.md`, "Not covered yet", the item on `.git/config`: a hypothesis from the maintainer's working VM. A sandboxed `git config` in a repository at `/work` failed on `.git/config.lock`, which the sandbox had bound to `/dev/null`; if the sandbox protects the config of the repositories it finds when a command starts, a clone writes its config and a later command cannot, which fits `v0.11.0`.
- `docs/design.md`, "Possible features": "A git identity per project", planned, issue #32. A session has no git identity that lasts; proposed `agentbox_git_identity` and `agentbox_git_identities`, written by the role to a root-owned file per project that the launcher mounts read-only as `GIT_CONFIG_GLOBAL`, so a repository's own identity still wins. What is open: environment or file, the editor, a project without an entry; signing out of scope.
- New `dev/testing.md`: how to try an unreleased change on a deployed VM. The working tree installed from its directory with `-p` into a path of its own, the playbook run with `ANSIBLE_COLLECTIONS_PATH` for the roles the change touches, and the way back with the released collection; the caveats: the version stamp claims the last release, an image change needs a tag of its own, and a snapshot with the shutdown ends the sessions. `.claude/CLAUDE.md` lists it as context, `dev/releasing.md` points to it. `docs/design.md`, Decision 23: open, a stamp that shows a run from an unreleased tree.
- `docs/design.md`, "Tools the agent writes for itself", "What is open": instructions the agent leaves for a later session. The Edit deny on `/work/.claude/**` guards settings, not instructions; a root `CLAUDE.md`, an `@import` in a person's `CLAUDE.md` and the state directory's `skills/`, `commands/` and `agents/` are expected to stay open, and the design does not rest on the deny. Untested whether the Write tool and a sandboxed command can write `/work/CLAUDE.md`; open whether to accept that in the README or widen the deny.

### 2026-12-07

#### Added

- README, "A status line": a second example, the model and how full the context is, which needs `jq` in the image. Since Claude Code 2.1.336 `used_percentage` counts against the auto-compact window, 400k by default on 1M models, while `context_window_size` stays the full window; the example shows both, and the text says compaction starts before 100%.
- `docs/design.md`, "VDI disks with discard", "What is open": a README chapter on housekeeping, what grows on a VM, how to see it and what to do about it, which waits for this feature; issue #31.
- `docs/design.md`, "Possible features": "VDI disks with discard", planned, issue #30. The VMDK disk is attached with discard off, so blocks the guest frees never go back to the host, and the rolling snapshot's differencing image only grows; VDI with `--discard on` and `fstrim` might change that. What is open: whether discard reaches a snapshot's differencing image, `fstrim` in the guest, and existing VMs. The section's intro now speaks of the features that would change the core in the plural.

## [0.12.0] - 2026-12-07 — I love status lines

### 2026-12-07

#### Added

- `docs/release-tests.md`: the release test of `v0.12.0`: the upgrade from `v0.11.0` on `rt-vm` (`changed=1`, the stamp only, "Up to date"), with the README's status line shown in a new session and removed again; the known-unknowns session with that status line set, its results as in `v0.8.0`; steps 1 to 9 on a new `rt-vm` at 4 GB; two observations. Listed in the intro and the table of contents; "Not covered yet" drops the status line slot in a release test and adds `v0.12.0` to the item on `.git/config`. `docs/design.md`, "How they were tested", names the run.
- `meta/updates.yml`: the entry for 0.12.0, for `update_check`: `sandbox --tags agentbox`; the image unchanged; the new variable `agentbox_claude_status_line`.
- `agentbox_claude_status_line`, default empty: Claude Code's status line, a command from the inventory, rendered into the managed settings as `statusLine`; empty, they render as before. It runs outside the inner sandbox and can read the login, so whoever sets it reviews it. README "A status line", new, says so, with an example, and warns against a script in `/work` or the state directory and against `git` in `/work`; "Claude Code's own sandbox", "Configure" and "What it protects, and what not" link it. `docs/design.md` names the slot in "Tools the agent writes for itself" as the way to a status line today (Issue #28), in the managed settings bullet and in "The policy surface"; "What is open" drops the managed `statusLine` under `allowManagedHooksOnly` and a changed list in a running session, both now seen, and adds how the slot and the planned wrapper share the one `statusLine`. `examples/group_vars/agent_sandbox.yml` has the example commented out. `docs/release-tests.md`: the test of issue #28 on a new `rt-vm`, and "Not covered yet" adds it in a release test. **Action needed on an existing install:** `sandbox --tags agentbox`; unset, the managed settings stay as they are.
- `docs/design.md`, "Possible features": "Tools the agent writes for itself", planned. A status line or hook the agent wrote does not run under `allowManagedHooksOnly`, and lifting the setting would bring the mods back (Decision 20). The design: a wrapper, reviewed once and named by the managed settings, runs the agent's script from `/work/.agentbox/` under `bwrap`, with the credentials file and `/run/agentbox` hidden, the container's network and a timeout, and passes back text only, with a hook's decisions dropped; which commands it would cover; what is open, the question whether the agent can write `/work/.mcp.json`, which Claude Code would start outside the inner sandbox, included. The section's intro no longer says every possible feature would be an extension. New diagram `docs/images/agent-tools.svg`, with its source in `dev/diagrams/` and its layout in `dev/diagrams.md`.

#### Changed

- `galaxy.yml` and the README's pinned install examples at `v0.12.0`. README "A status line": `agentbox_claude_status_line` needs v0.12.0 or later.
- `docs/design.md`, "Tools the agent writes for itself", "What is open": the question whether the agent can write `/work/.mcp.json` links issue #29.
- `docs/design.md`, "Tools the agent writes for itself": generalised from the status line to *agent tools*, of which the status line is one kind and a hook for one event another. The wrapper is `agentbox-tool <kind>`; the tools go under `/work/.agentbox/tools/`; the inventory list `agentbox_agent_tools`, empty by default, says which kinds the managed settings register; a managed `CLAUDE.md`, rendered from the same list, tells the agent where its tools go; a `statusLine` in the user's or the project's settings runs first, under `bwrap` as well; the wrapper is mounted from `/etc/agentbox/`, so neither it nor a tool needs a new image. "What is open" adds the managed `CLAUDE.md` in the container, a changed list in a running session, matchers for hooks, where the agent may write skills, slash commands and subagents, and whether a slash command's `!` lines run in the inner sandbox; "The cost" gets the measurements from the maintainer's workstation. That the agent's skills and slash commands work without more is now marked as reasoning, not a test. The table of what the wrapper would cover adds `fileSuggestion` as a possible kind and prompt and agent hooks as out, and puts stdio MCP servers behind one managed server instead of a kind for each. The diagram and its layout in `dev/diagrams.md` follow.
- `docs/release-tests.md`, observation 2 of `v0.11.0`: the `.git/config` that Claude could not write is put beside the earlier release tests, as in `v0.2.0` and `v0.8.0` and unlike in `v0.3.0`, `v0.4.0`, `v0.7.0` and `v0.10.0`, with links; that the working directory decides it stays a guess. "Not covered yet" keeps one item on it, with `v0.10.0` and `v0.11.0` added, instead of a second one. README "Repository tokens" no longer counts the release tests, which its count had fallen behind; the advice to set git configuration in `agentbox <project> bash` stays.

## [0.11.0] - 2026-12-05 — Extra packages in the image

### 2026-12-05

#### Added

- `docs/release-tests.md`: the release test of `v0.11.0`: the upgrade from `v0.10.0` on `rt-vm`, the list unset (`changed=1`, the stamp only, the tag kept, "Up to date"); extra packages on the upgraded VM: refused under the old tag, built under a new one with `jq` and, in a second tag, `python3-venv`, whose venv installed from PyPI, and back to the default list without a rebuild; steps 1 to 9 on a new `rt-vm` at 4 GB, step 5 with host tokens only; two observations. Listed in the intro and the table of contents; "Not covered yet" drops the build with extra packages and adds the `.git/config` of observation 2.
- `meta/updates.yml`: the entry for 0.11.0, for `update_check`: `sandbox --tags agentbox`; the image recipe unchanged by default, so no new tag; the new variable `agentbox_apt_packages_extra`.
- `agentbox_apt_packages_extra`, default empty: Debian packages added to the image's own, which stay as they are; duplicates are dropped. A session has no root, so this is how a project gets Python's `venv` and pip, `jq` or a compiler. Empty, the rendered Containerfile is the same as before, so an existing tag stays; set, it needs a new `sandbox_image_tag`. README "Software in the image", new, says what the image holds, Python 3 and Perl included as dependencies of Node.js and git, and how to add to it, and "Configure" links it; `examples/group_vars/agent_sandbox.yml` has the list commented out; `docs/design.md`, the image bullet and "The policy surface", describe it beside the planned extension points. `docs/release-tests.md`, "Not covered yet": a build with extra packages on a VM.

#### Changed

- `galaxy.yml` and the README's pinned install examples at `v0.11.0`. README "Software in the image": `agentbox_apt_packages_extra` needs v0.11.0 or later.
- README "Updating the collection", step 6, and `docs/design.md`, Decision 23: `update_check` still lists a release after the `--tags agentbox` run its entry asks for, since only the selected roles are stamped; a run without `--tags` stamps all. Issue #26.
- `docs/release-tests.md`, "Not covered yet": the item on repository tokens with `scope: repository` no longer links issue #25, which closes with `v0.10.0`; what it lists stays open.

## [0.10.0] - 2026-12-05 — A token for each repository

### 2026-12-05

#### Added

- `docs/release-tests.md`: the release test of `v0.10.0`: the upgrade from `v0.9.1` on `rt-vm` (an unchanged `0.8.0` tag refused, then the image `0.10.0` with `useHttpPath`, `changed=0` and "Up to date"); steps 1 to 9 on a new `rt-vm` at 4 GB, step 5 with a repository token for a submodule on the same host; `--tmux` and the editor, short, with a `session` token from `git_token` under `--tmux`; two observations. The known-unknowns session and the linked sessions' table left out by the maintainer's decision, listed under "Not covered yet". Listed in the intro and the table of contents.
- `meta/updates.yml`: the entry for 0.10.0, for `update_check`: `sandbox --tags agentbox`, which builds the new image beside the old one and installs the new launcher; the image changed, default tag `0.10.0`; no new variables.
- `docs/release-tests.md`: "Repository tokens per repository, issue #25", the test on `sandbox-vm`: an inventory's own unchanged tag refused, then the image `0.10.0-cc2.1.336` with `useHttpPath`; a `session` host token and a `session` repository token for a second repository of the same owner; the host token alone refused for it (403); a clone with `--recurse-submodules` and a push from inside the submodule; no credential left behind. Listed in the intro and the table of contents; "Not covered yet" keeps a `permanent` repository token, GitLab and a session with Claude. `docs/design.md`, "What was tested" under "Repository tokens", sums it up.
- Repository tokens per repository, Issue #25: an entry in `agentbox_git_tokens` takes `scope: repository` (default `host`, as before), so a token is for the one repository its URL names and wins over the host's token there. A host has at most one host token and any number of repository tokens, so a submodule on the same host, from another owner or outside a fine-grained token, gets a token of its own. `git_token` checks the scope, refuses two tokens for one host or one repository, and names a repository token's file by host, `%2F` and the path without leading and trailing `/` and trailing `.git`, with `%` as `%25` and `/` as `%2F`, in the same flat directory per lifetime. `git-credential-agentbox` looks up the repository's file before the host's, `session` before `permanent` in each; the image sets `credential.useHttpPath` so that git sends the path; the role's check of the image asserts it; the launcher prints a repository token as `host/path`. README "Repository tokens", `docs/design.md` "Repository tokens", the role's defaults and `examples/host_vars/sandbox-vm.yml` describe `scope`; `docs/release-tests.md`, "Not covered yet": the test on the VM, submodules included.

#### Changed

- `galaxy.yml` and the README's pinned install examples at `v0.10.0`.
- README "Configure" and "Repository tokens", `docs/design.md` "In the session": a running session sees rotated `permanent` tokens at its next git command, if the project had one when it started, since the launcher mounts their directory; only a `session` token needs a new session. Seen on `sandbox-vm` with two `permanent` repository tokens on a self-hosted GitLab, recorded in `docs/design.md`, "What was tested"; "Not covered yet" narrowed. The README says `scope` needs v0.10.0 or later.
- The image changes, so the default `sandbox_image_tag` is now `0.10.0`, up from `0.8.0`, following the collection version of the release that changes the image: `roles/agentbox/defaults/main.yml`, `examples/group_vars/agent_sandbox.yml`, `docs/design.md` ("A tag is a name, not a version" and "The policy surface"), the README's update example (`0.10.0-cc2.x.y`) and `docs/images/claude-code-image.svg`, regenerated from its source, where the old image in storage is now `0.8.0`. **Action needed on an existing install:** none beyond the playbook run; the new tag is built beside the old one. An inventory that sets its own tag must bump it, since the role refuses to rebuild a tag from a changed recipe.
- `dev/releasing.md`, "Announcing": a post for a release that only fixes something broken starts with "Bug Fix:" instead of "Release Announcement:".

## [0.9.1] - 2026-12-05 — Temp directory ignored by git

### 2026-12-05

#### Added

- `docs/release-tests.md`: the shortened release test of `v0.9.1` on `sandbox-vm`: the upgrade from `v0.9.0` (the ignore file, the launcher and the stamp, then `changed=0` and "Up to date"), and a clone into `.` in a new project; "Not covered yet" names the full run for `v0.9.1` too; the test of the fix and this one are listed in the intro and the table of contents.
- `meta/updates.yml`: the entry for 0.9.1, for `update_check`: `sandbox --tags agentbox`, which installs the new launcher and writes `/etc/agentbox/gitignore`; no image change; the new variables `agentbox_work_gitignore_path` and `agentbox_work_gitignore_target`.

#### Changed

- `galaxy.yml` and the README's pinned install examples at `v0.9.1`.
- The temp directory in `/work`, issue #24: the launcher no longer creates `/work/.agentbox-tmp`, which Claude Code creates itself (mode `0700`), so `git clone <url> .` works in a new project; and no longer writes `.git/info/exclude`. The role writes `/etc/agentbox/gitignore` (new variables `agentbox_work_gitignore_path` and `agentbox_work_gitignore_target`), and the launcher mounts it read-only into the session and the editor, with `core.excludesFile` set to it through `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_0` and `GIT_CONFIG_VALUE_0`, so every repository in `/work` ignores the directory, one created during a session too. `agentbox_work_tmpdir: false` removes the file.
- `docs/design.md`: "The launcher contract" and "The editor" describe the ignore file and the variables; the README's "Getting a project in" keeps the workaround for v0.9.0 only, and "The launcher" says how git ignores the directory.
- `docs/release-tests.md`: "The temp directory without mkdir, issue #24", the test of the fix on `sandbox-vm`; the note on the release test of `v0.9.0` links it.

#### Notes

- Found after `v0.9.0`, issue #24: `git clone <url> .` fails in a new project, since the launcher creates `/work/.agentbox-tmp` first; and in a repository created during a session, `.agentbox-tmp/` is not ignored until the next start. Recorded in `docs/release-tests.md` (the release test of `v0.9.0`), `docs/design.md` ("The launcher contract") and the README ("Getting a project in", with the workaround).

## [0.9.0] - 2026-12-05 — Temp directory in /work

### 2026-12-05

#### Added

- `meta/updates.yml`: the entry for 0.9.0, for `update_check`: `sandbox --tags agentbox`, which installs the new launcher; no image change; the new variable `agentbox_work_tmpdir`.
- Claude Code's temp directory in `/work`, issue #22: the launcher creates `/work/.agentbox-tmp` (mode `0700`), passes `CLAUDE_CODE_TMPDIR=/work/.agentbox-tmp`, and adds `/.agentbox-tmp/` to `.git/info/exclude` when `/work` is a git repository, not through a symlink. The scratchpad, saved tool output and task logs are then visible in the editor and still there for `--resume`. Kept between sessions; nothing empties it. New variable `agentbox_work_tmpdir`, default `true`; `false` keeps the old behaviour. **Action needed on an existing install:** `sandbox --tags agentbox`, which changes only the launcher.
- `docs/release-tests.md`: the shortened release test of `v0.9.0` on `sandbox-vm`: the upgrade from `v0.8.0` (the launcher and the stamp, then `changed=0` and "Up to date"), the checks of sessions under tmux and of the editor; no new VM and no known-unknowns session, by decision, named in "Not covered yet". Both listed in the intro and the table of contents.
- `docs/release-tests.md`: the test of the temp directory in `/work` on `sandbox-vm`, listed in the intro and the table of contents.

#### Changed

- `galaxy.yml` and the README's pinned install examples at `v0.9.0`.
- `docs/design.md`: "The launcher contract" describes the temp directory and the `--env` line; "The policy surface" names `agentbox_work_tmpdir`; the item in "Possible features" and its TOC entry are gone, its result in a new Decision 25: kept, never emptied by the launcher, on by default.
- README, "The launcher": where the temp directory is, how to clear it, and the switch; "What it protects, and what not": it is kept on the VM's disk, in snapshots, and readable by the editor.
- `dev/releasing.md`, step 7: no longer says to copy the signing key's passphrase first; with `SSH_AUTH_SOCK=` the prompt is in the terminal.

## [0.8.0] - 2026-12-05 — Claude Code 2.1.336

### 2026-12-05

#### Added

- `meta/updates.yml`: the entry for 0.8.0, for `update_check`: `sandbox --tags agentbox`, which builds the new image beside the old one; `image: true` with the default tag `0.8.0`; no new variables or scripts.

#### Changed

- `galaxy.yml` and the README's pinned install examples at `v0.8.0`.
- `docs/release-tests.md`: the release test of `v0.8.0`, in the intro and the table of contents: the upgrade from `v0.7.1` (the stamp alone with the old pins, the Containerfile, launcher and stamp with `0.8.0` and 2.1.336, then `changed=0` and "Up to date"); steps 1 to 9 on a new VM, all passing; the known-unknowns session and the linked sessions' table with 2.1.336, the same answers as with 2.1.323; short checks of `--tmux`, a linked session under it, and the editor's token. One finding, Claude Code's: Claude's `git push -u` could not record the upstream in `.git/config`, as in the release test of `v0.2.0`. "Not covered yet": the bullet on 2.1.336 now names only what is left of known unknowns 5; the linked session under `--tmux` is covered; the `.git/config` bullet names `v0.7.0` and `v0.8.0`.
- `docs/design.md`, "Known unknowns": 1 to 4 repeated with 2.1.336, the same answers, and `downloads.claude.ai` no longer attempted; 5 partly answered: the `Artifact` tool, in plain sessions only, publishes a page private to the account without a prompt in manual mode, and `RemoteTrigger` lists the account's cloud scheduled tasks, both through `api.anthropic.com`; Code Mode stays off when a project's `env` sets `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE`; no workflow tool, and subagents' commands run in the inner sandbox. Still open: creating a scheduled task, a workflow, and Code Mode turned on another way. Whether to deny both tools in the managed settings: issue #23. "How they were tested" and Agent Intercom's "What was tested" name the run with 2.1.336.
- README: Agent Intercom tested with Claude Code 2.1.336; two concurrent sessions measured with 2.1.336 too.

### 2026-12-04

#### Changed

- `dev/releasing.md`, "GitHub releases": pre-releases for work released in steps are open and need the collection to compare its versions as SemVer first, issue #18.
- Claude Code 2.1.336 in the image, up from 2.1.323, and the default `sandbox_image_tag` `0.8.0`, up from `0.4.0`, following the collection version of the release that changes the image: `roles/agentbox/defaults/main.yml`, `examples/group_vars/agent_sandbox.yml`, `docs/design.md` (the intro, "`agentbox`: image, managed settings and launcher" and "The policy surface") and `docs/images/claude-code-image.svg`, regenerated from its source, where the old image in storage is now `0.4.0`. The README's update example becomes `0.8.0-cc2.x.y`, and "Agent Intercom" says channels were tested with 2.1.323, not yet with 2.1.336. **Action needed on an existing install:** none beyond the playbook run; the new tag is built beside the old one.
- `docs/design.md`, "Known unknowns": 2 and 4 repeated with 2.1.336 in `--auto`, with the same answers; a new item 5, open, for what 2.1.324 to 2.1.336 added: Artifacts, Dynamic workflows, `RemoteTrigger`, and Code Mode, which is off. "How they were tested", step 6: the second turn resumes the first by its session ID, since `--continue` ran under a new one.
- `docs/design.md`, "Possible features": Claude Code's temp directory in `/work`, issue #22, with the TOC.
- `docs/release-tests.md`: new section "Claude Code 2.1.336", listed in the intro and the table of contents. "Not covered yet": a bullet for what that run left out.

#### Notes

- Claude Code's release notes from 2.1.324 to 2.1.336 read for what touches the collection; there is no 2.1.324. The managed settings already set what changed defaults ask for: `sandbox.autoAllowBashIfSandboxed`, `permissions.defaultMode` and `sandbox.failIfUnavailable`.
- Tested on `sandbox-vm` with the working tree, the version and tag as extra vars: the image build; manual mode in a plain session; `--auto` with Bash, `npm install` and git, Claude Code refusing extra hosts through the Bash tool's `allowed_domains`; the mod test; Squid's log. Linked sessions, `--tmux`, the editor and known unknowns 1 and 3 not repeated.

### 2026-12-03

#### Changed

- README, "The editor": the refusal of a VSIX from the browser, "not in the allowed list", is now dated to the release test of `v0.7.0`; in that of `v0.7.1` a VSIX did not get that far and was not installed either, issue #19.
- README, "The editor": a bullet on ending it, in the order browser tab, tunnel, session: ended the other way round, the next editor reopened a tab that had been closed; in this order it did not. A bullet for an update from `v0.7.0`: an unsaved `settings.json` tab from before may come back once from the browser's storage and fail to save with `EROFS`; close it with *Don't Save*.
- `docs/design.md`, the editor's "What is open", and `docs/release-tests.md`, "Not covered yet": the VSIX that no longer reached the allowed-list check points to issue #19.
- `.claude/CLAUDE.md`: open points stay in the docs; an issue is opened only for one that calls for work, linked from the doc item, and when it closes the item changes to its result in the commit that closes it.

### 2026-12-02

#### Changed

- `dev/releasing.md`, step 7: copy the signing key's passphrase before signing, and sign with `SSH_AUTH_SOCK= git tag -s …`, which leaves the ssh-agent out and asks for the passphrase in the terminal, not in a window of the agent's; the command pasted on its own, so later lines cannot land in the prompt. A cancelled passphrase prompt still leaves an unsigned tag, and a second `git tag -s` fails with "already exists": delete it with `git tag -d` and sign again, and never push an unsigned tag. "The release-signing key": signing does not need the agent, and a desktop's agent such as GNOME Keyring's asks in a window of its own.

## [0.7.1] - 2026-12-02 — VS Code extensions.autoUpdate patch

### 2026-12-02

#### Added

- `meta/updates.yml`: the entry for 0.7.1, for `update_check`: `sandbox --tags agentbox`, no image change, no new variables or scripts; an editor already running keeps the old machine settings until its session is started again.
- Signed release tags, from the release after `v0.7.0` on. `allowed_signers`, committed: the maintainer's noreply address and the public release-signing key, the same key GitHub lists as the account's SSH signing key. README: new section "Verifying a release", in the table of contents: `git verify-tag` with `allowed_signers`, comparing the key with GitHub's list first, and that `ansible-galaxy` does not check the signature; "Install" says tags are signed from then on. `v0.1.0` to `v0.7.0` stay unsigned, since pushed tags are never replaced.

#### Changed

- `galaxy.yml` and the README's pinned install examples at `v0.7.1`. README, "Install" and "Verifying a release", and `dev/releasing.md`, "What a tag means": tags are signed from `v0.7.1` on.
- `docs/release-tests.md`: the shortened release test of `v0.7.1`, in the table of contents. The upgrade from `v0.7.0` on the working VM changed only the machine settings and the stamp, then `changed=0`; the editor opened without the `settings.json` tab. A VSIX from the browser was not installed, but did not reach the allowed-list check either: `ENOPRO` for the local file in Chromium, nothing visible from the Explorer, and in Firefox the file opened in a tab and an upload that did not finish. "Not covered yet" and the editor's "What is open" in `docs/design.md` name it.
- The editor's machine settings: `"extensions.autoUpdate": "off"` instead of `false`. VS Code takes `"on"` or `"off"` there now, migrates the old boolean on start and writes the result back to the read-only file: that was the tab with "Failed to save 'settings.json'" right after opening. With `"off"`, tested on a new session, neither message appears. `docs/design.md`: the editor's open point closed, the cause and the test under "What was tested", and the machine settings say every value must be one the pinned build takes as it is. README: the bullet on dismissing the tab removed; where your own settings go, and that the *Remote* tab can't be changed, kept as a bullet of its own. `docs/release-tests.md`: the point gone from "Not covered yet". **Action needed on an existing install:** `sandbox --tags agentbox`, then a new session; no image change.
- `.claude/CLAUDE.md`: content for an ask goes in the message itself, not only in a dialog preview, which the maintainer can't see.
- `dev/releasing.md`: the maintainer signs the tag by hand (`git tag -s`, then `git verify-tag`), never through an agent; `main` and the tag are pushed together with `git push origin main vX.Y.Z`; a new step uploads the banner again as the social preview when it changed. New section "The release-signing key", in the table of contents: one SSH key for the tags of all the maintainer's projects, set up once, then per clone the signing config and `allowed_signers`, and the key kept out of the ssh-agent. "What a tag means": signed, and the older tags unsigned. "Announcing": a post starts with "Release Announcement:", then the README's title, `tutner.agent_sandbox` with version and release name, and what changed; the same six hashtags on Mastodon and X, `#Sandbox` added; templates for both.
- `.claude/CLAUDE.md`: release tags are signed by the maintainer; an agent never runs `git tag`, never handles the signing key, and pushes the release commit with its tag only after the maintainer reports it signed. New rules, taken from the maintainer's other projects: questions are answered first, at the top of the final message; nothing goes into the docs as fact before a test, a run or the maintainer confirms it, and open points go to "What is open" or "Not covered yet"; commands in the docs work in plain bash; GitHub releases get their own ask, and a yes to a commit includes staging the files shown; both linters run before a commit that touches roles, playbooks, examples or meta; CHANGES.md gets a `#### Removed` subsection after Changed, and records the project, not the workstation.

### 2026-12-01

#### Changed

- `docs/design.md`, the editor's "What is open": VS Code tries by itself to write the read-only machine settings when it opens. Its unsaved tab differs from the role's file only in `"extensions.autoUpdate": "off"`, where the template writes `false`: most likely VS Code migrating the old boolean, not yet confirmed. `docs/release-tests.md`, "Not covered yet", names it among the editor's open points.

- README, "The editor": a bullet on "Failed to save 'settings.json'" right after opening. VS Code tries by itself to write the read-only machine settings, opens them in a tab, and reports `EROFS` and then that the file has unsaved changes; harmless, close the tab with *Don't Save*. The *Remote* settings are that file; your own settings go under *User* or *Workspace*. Seen when opening the editor after the release, with no setting changed; what makes VS Code write is not known.

- README, "The editor": the display language moved from a bullet near the end to a note at the top of the section. In a browser that isn't English, the editor is unusable until it is set to English, so the note says so first and gives the fix: *Configure Display Language* from the command palette (`F1`), English, reload, confirmed in a German browser. The choice is a cookie for `127.0.0.1` and goes with the cookies, so the note recommends a browser profile of its own for the editor, with English first in its languages, which the server falls back to. The bullet now points to the note and keeps why there is no option for it. "What you get" says the editor is English only.

## [0.7.0] - 2026-11-26 — The Editor

### 2026-11-26

#### Added

- `meta/updates.yml`: the entry for 0.7.0, for `update_check`: `sandbox --tags agentbox`, no image change, the nine new editor variables, `agentbox-remote` changed.

#### Changed

- `galaxy.yml` and the README's pinned install examples at `v0.7.0`.
- `.claude/CLAUDE.md`: commit messages carry the `Co-Authored-By` trailer as their only attribution: no `Claude-Session:` trailer or other session link, which Claude Code's instructions began to ask for; the repository is public, and the link points into a private account. Release proposals: every commit proposal says whether a release is due, by dev/releasing.md, and if so proposes the version, a short release name drawn from the change and the tag message, which I accept, rename or decline; a proposal is not a cut. A release's name is the one accepted or renamed from a proposal, or given with the request, and without one the bare version.
- `docs/release-tests.md`: new section "The release test of v0.7.0", in the table of contents and the intro: steps 1 to 9 on a VM of its own, the checks of `--tmux` and `agentbox-remote`, of the editor and the known-unknowns session, and the upgrade test from `v0.6.0` on a VM taken back to `v0.6.0` first; "Not covered yet" drops the skipped full runs of `v0.5.0` and `v0.6.0` and `update_check`'s untested cases, and names `SIGINT`, a `git_token` session token under `--tmux`, `update_check`'s line on unset variables and a browser other than Chromium. `docs/design.md`, "The editor": the refused VSIX did not stay in the release test, and the unexplained `--tmux` disconnect was not reproduced in it.
- The editor with `agentbox_editor_accept_server_license` set back to `false`: the role keeps the editors' settings and state in `~agent/.agentbox-editor`, as it keeps Claude Code's in `~agent/.agentbox`, but the defaults comment and the entry of 2026-11-16 said it removes everything but the image. Both corrected; the README's "The editor" says what such a run removes and what stays (found in the release test of v0.7.0).
- README, "Updating the collection", step 5: run what `update_check`'s "To apply" line names, in order, usually `sandbox --check --diff`, then `sandbox`; no longer `provision` every time. It was in the step since before `update_check` existed, as a catch-all; now `meta/updates.yml` lists it only for 0.3.0, and on a running VM, which step 4 needs, it changes nothing. A new step 6: `update_check` afterwards reports "Up to date", and `-e install_scripts=true` replaces a controller script it reports as different.
- README, "Snapshots and teardown": `restore` works on a running VM, powering it off hard and starting it again; a VM that is off stays off, with a link to "Starting and stopping the VM"; a restore brings back the memory and CPUs the VM had then, with a link to "Tuning the VM". `docs/virtualbox.md`, "Behaviour notes": the same about the settings, and that the next `provision` with the VM off applies the variables again (seen 2026-11-26: a `base` from 6 GB came back with 6 GB).

### 2026-11-16

#### Added

- The editor (#15): VS Code for the browser beside each session. Microsoft's VS Code Server, run as `bin/code-server` from its server build, in a container `agentbox-<project>-editor` of its own on the same `/work`, reached from the controller through `ssh -L` to a socket in `/run/agentbox-editor/<project>/`. Off until `agentbox_editor_accept_server_license: true`, which accepts Microsoft's licence; until then the role installs nothing of it, and with the variable set back to `false` it removes the editor's files and group; the image and `~agent/.agentbox-editor` stay. The `agentbox` role then fetches the pinned server build on the VM (`agentbox_editor_vscode_version`, `_commit`, `_sha256`, checked by `get_url`), builds `localhost/agentbox-editor:<agentbox_editor_image_tag>` (default `0.1.0`) under the same one-tag-one-build rule as the session image, writes read-only machine settings (`extensions.allowed: {"*": false}`, no extension updates, telemetry off), creates the group `agentbox-editor` with the account Ansible connects as as its only member, the socket directory from a tmpfiles entry, and `~agent/.agentbox-editor`, and ends by checking the image: the pinned commit, uid 1000, no extensions, an extensions directory the user cannot write. **Action needed on an existing install:** none; to use the editor, set `agentbox_editor_accept_server_license: true` and run `sandbox --tags agentbox`.
- The launcher starts the editor before a session on a terminal that is not a `-p` run (`agentbox_editor`, default `true`), or as `--editor` and `--no-editor` say: limits of its own (`agentbox_editor_memory`, `_cpus`, `_pids_limit`: `1g`, `1.0`, `256`), `--init`, `--cap-drop=ALL`, `no-new-privileges`, and only `/work`, its state, its socket directory, a new token per session and the machine settings; no repository tokens, API key or Claude Code state. The socket directory is recreated at each start, the token deleted and the editor stopped when the session ends, on a signal too; uploads the server refused are emptied from its state at start. `--list` shows `editor`. A failed editor start leaves the session running.
- `examples/agentbox-remote --open-editor <project> [port]`: reads the session's editor token over SSH, prints the URL and holds the tunnel from `127.0.0.1:<port>` (default 8765, `AGENTBOX_EDITOR_PORT`) until `Ctrl-C`.
- `examples/group_vars/agent_sandbox.yml`: the editor's variables, commented out.

#### Changed

- The launcher takes its options before the project in any order: `--tmux`, `--auto`, `--editor`, `--no-editor`. `--tmux` passes the others on to the launcher in its pane.
- The image build of the `agentbox` role moved into `tasks/image.yml`, shared by the session image and the editor image; the session image's recipe hash is unchanged, so no rebuild.
- README: new subsection "Sessions", "The editor", in the table of contents: installing it, opening it from the controller, when a session gets one, what it gets and keeps out, the display language, `.git/index.lock` with two writers, the group and `ControlMaster`, memory, the browser outside Squid, updating VS Code, and why not Remote-SSH. "What you get", "The launcher", "From the controller", "Tuning the VM", "Configure" and "What it protects, and what not" name it; "Open questions" gains item 3, editors under load, and the logins other than Pro become item 4.
- `docs/design.md`: new section "The editor", with "Why not Remote-SSH", "The pieces", "What it keeps out", "What was tested" and "What is open", in the table of contents; "`agentbox`: image, managed settings and launcher", "The policy surface" and "The launcher contract" name it. `docs/release-tests.md`: what a release that changes the editor or the launcher checks; "Not covered yet" names the editor under load, the built-in extensions and the unexplained `--tmux` disconnect.

#### Decisions

- Decision 24: the editor is VS Code Server in a container of its own beside each session, opt-in by the licence. Not Remote-SSH, which trusts the VM; not inside the session's container, so the editor gets `/work` and no Claude Code state or tokens; on by default once installed; the server build fetched by the role on the user's VM and pinned by version, commit and SHA-256; no extensions to start with, each later one an image change with a review.

#### Notes

- Tested on `sandbox-vm` with VS Code 1.146.0 (`6904719`), first as a spike by hand, then the role and the launcher from the working tree; the results are in `docs/design.md`, "What was tested", and on #15. The first role run put `root` in the group instead of the account Ansible uses, because the inventory's `ansible_become: true` outranks a task's `become: false`; fixed with a task variable before the commit. The diagrams in `docs/images/` do not show the editor yet.

### 2026-11-15

#### Changed

- README, "Updating the collection", step 4: the VM must be running for `update_check`, which reads its stamp over SSH; of a VM that is off it reports only that it is not reachable. With a link to "Starting and stopping the VM".

## [0.6.0] - 2026-11-15 — Update Check

### 2026-11-15

#### Added

- New playbook `update_check`: what a collection update means for an existing install, without changing anything. For each VM, the collection version that last applied each role, and for every release since then the playbook runs it needs in order, whether the image recipe changed (with the inventory's `sandbox_image_tag` and the new default), the new variables with whether the inventory sets them, and the controller scripts that are new or changed; then the variables `examples/` sets and the inventory does not. On the controller, each script from `examples/` (now `agentbox-remote`): not installed, current, or different, looked up on `PATH` and in `agent_sandbox_bin_dir` (default `~/.local/bin`). `-e install_scripts=true` installs them there, with a backup of a copy that differs, and warns when the directory is not on `PATH`. A VM that is off gets a line saying so; the controller's part runs all the same. **Action needed on an existing install:** none; run `sandbox` once so the VM gets its stamp.
- `meta/updates.yml`: what each release since 0.1.0 needs on an existing install, for `update_check` to read; the machine-readable form of "Action needed on an existing install".
- `sandbox` stamps the roles it ran with the collection's version in `/etc/agent-sandbox/deployed.json` on the VM, per role and without a date, so a run with `--tags` stamps only the roles it selects and a second run stays `changed=0`. It warns, and goes on, when the installed collection is older than what last applied a role. The version comes from `MANIFEST.json` of an installed collection, or `galaxy.yml` in a clone (`playbooks/vars/collection.yml`).
- `examples/group_vars/agent_sandbox.yml`: `agent_sandbox_bin_dir`, commented out.

#### Changed

- README, "Updating the collection": a new step 4 runs `update_check`; new subsection "What an update needs", in the table of contents; going back says that `sandbox` warns. "From the controller": install `agentbox-remote` with `update_check -e install_scripts=true`, which also replaces it after an update.
- `docs/release-tests.md`: new section "The release test of v0.6.0", in the table of contents and the intro; the upgrade test also runs `update_check` before and after; "Not covered yet" names what the release test did not cover and the skipped full run. `galaxy.yml` and the README's pinned install examples at `v0.6.0`. `meta/updates.yml`: the entry for 0.6.0.
- `dev/releasing.md`, "How to release": a new step 2, the release's entry in `meta/updates.yml`; the later steps renumbered.

#### Decisions

- Decision 23: an update is reported, not applied, beyond what the roles own. `update_check` edits no inventory file, whose comments, order and values are the user's; the stamp is per role and dateless; the release actions live in `meta/updates.yml`, not parsed from CHANGES.md; controller scripts are installed only on request; `sandbox` warns about a downgrade and goes on.

## [0.5.0] - 2026-11-15 — TMUX

### 2026-11-15

#### Added

- Sessions that outlive the connection: the launcher's `--tmux` runs a session inside the tmux session `agentbox-<project>` on the VM (`.` in the name as `+`), or attaches to it if it is there; a detach or a lost connection leaves it running, `tmux kill-session` ends it as a lost terminal does. The tmux server starts in a scope of `agent`'s systemd user instance, so a logout does not end it. It refuses a second start with arguments, and a project with a plain session running, before tmux starts. `--list` shows the projects and which have a container or a tmux session. The `agentbox` role installs `tmux` on the VM. **Action needed on an existing install:** run `sandbox`, or `sandbox --tags agentbox`; no image rebuild.
- `examples/agentbox-remote`: starts or attaches a session from the controller over `ssh -t`, with the launcher's arguments passed on unchanged. `AGENTBOX_HOST` and `AGENTBOX_USER` name the VM and the sandbox account. It runs `sudo -u agent -H -- sh -c …`, not `sudo -i`, whose login shell would expand a `$NAME` in a `-p` task.

#### Changed

- `docs/release-tests.md`: new section "The release test of v0.5.0", in the table of contents and the intro; "Not covered yet" names the skipped full run and known-unknowns session. `galaxy.yml` and the README's pinned install examples at `v0.5.0`.
- The launcher runs `podman run` in the background and waits for it with `wait`, so a signal to the launcher stops the container at once, also when the client is not signalled itself. Under tmux a closed pane hangs up only the launcher; with the client in the foreground the trap waited forever and the container kept running (found 2026-11-15, testing `--tmux`). The client still gets the terminal as its stdin. Plain sessions retested on the VM: typed input, exit status, piped stdin, `kill -9` on the `ssh` client, `SIGTERM`, `SIGINT` and `SIGHUP`.
- README, "Sessions": new subsections "Sessions that outlive the connection" and "From the controller", in the table of contents; "The launcher" points there instead of to `tmux` or `nohup` by hand. `docs/design.md`, "The launcher contract": new subsection "Sessions that outlive the connection", in the table of contents, and the lost-terminal paragraph points to it; "`agentbox`: image, managed settings and launcher" names `tmux`. `docs/release-tests.md`: a check of `--tmux` and `agentbox-remote` for a release that changes the launcher.
- README: says when a change to the inventory reaches the VM, after a token missing from a new project's session and a link that was in the inventory but not on the VM. "Configure": the VM knows only what a playbook wrote; a table of what to run after which change (`git_token`, `sandbox`, `provision`) and that running sessions have to start again. "The launcher": the lines it prints as a session starts, for each token and for a link, and what a missing one means. "Getting a project in": the `git_token` step before the session. "Agent Intercom": the exact line of a linked session, and that without it the session is not linked.
- `.gitignore`: `/tmp/` in the repository root, for scratch files kept beside the clone, such as drafts of release announcements.

#### Decisions

- Decision 22: sessions outlive the connection in tmux, on the VM, behind the launcher. Not in the container, where tmux would run under the limits and be gone with `--rm`; not inside the launcher's `podman run` line, which stays the one place of the run policy. A browser terminal was considered and left out: a web service holding a way into every session, for little more than `ssh -t` and tmux give.

#### Notes

- The release test of `v0.5.0`, shortened by decision: the upgrade test from `v0.4.0` on `sandbox-vm` (`changed=2`, then `0`, with two linked sessions running throughout) and the test of `--tmux`, `agentbox-remote` and the launcher's plain path passed. The full run on a new VM and the known-unknowns session did not run: too little free memory on the host for a second VM, and both need logins. The test of `--tmux` found the launcher's foreground wait, fixed before the release.

## [0.4.0] - 2026-11-15 — Agent Intercom

### 2026-11-15

#### Changed

- README, "Repository tokens": no longer says that Claude Code's sandbox keeps the commands Claude runs from writing `.git/config`. Claude wrote the upstream there with `git push -u` in the release tests of `v0.3.0` and `v0.4.0`, and not in that of `v0.2.0`; why is not known. The README now says not to count on it, and to treat `.git/config` like the rest of `/work`. "Updating Claude Code": the prefix example becomes `0.4.0-cc2.x.y`, the image tag of this release. `docs/release-tests.md`, finding 1 of `v0.4.0`, says the README changed.
- `docs/release-tests.md`: new section "The release test of v0.4.0", listed in the table of contents and the intro. "Not covered yet": the `.git/config` bullet names the release test of `v0.4.0` too.

#### Notes

- The release test of `v0.4.0` on `ccdd460`, on a new VM `rt-vm`: steps 1 to 9 pass, with `changed=15`, `30`, `0`, step 5 with both lifetimes, the snapshots and `destroy`. The Agent Intercom table repeated from the commit as a short check, every row passing; the known-unknowns session counted from 2026-11-14. Upgrade from `v0.3.0` on `sandbox-vm`: `--check --diff` shows exactly the two managed-settings keys, `changed=1`, then `changed=0`. No bug found. Claude wrote the upstream into `.git/config` with `git push -u`, as in the release test of `v0.3.0`, against what the README's "Repository tokens" says; the README is not changed with this record.

### 2026-11-14

#### Changed

- Claude Code 2.1.323 in the image, up from 2.1.284, and the default `sandbox_image_tag` `0.4.0`, up from `0.2.0`, following the collection version of the release that changes the image: `roles/agentbox/defaults/main.yml`, `examples/group_vars/agent_sandbox.yml`, `docs/design.md` (the intro and "The policy surface") and `docs/images/claude-code-image.svg`, regenerated from its source, where the old image in storage is now `0.2.0`. The README's update example becomes `0.4.0-cc2.x.y`. 2.1.323 rather than 2.1.317, the version linked sessions were first tested with, for four sandbox fixes in 2.1.319 to 2.1.323. **Action needed on an existing install:** none beyond the playbook run; the new tag is built beside the old one.
- The managed settings set `allowManagedHooksOnly: true` and `permissions.defaultMode: "default"`; the template's comment says why. No hook or mod loads but from the managed settings, which define none, and a session without `--auto` starts in manual mode again. `--auto` still runs in bypass mode.
- `docs/design.md`: "Known unknowns" 4 answered, with the test, and 1 to 3 repeated on 2.1.323 with the same answers; "How they were tested" gains step 6, the mod test. "Agent Intercom", "What was tested": the table repeated on 2.1.323, with a row for `allowManagedHooksOnly`, the connectors' host showing in Squid only when the session ends, and the trust dialog's default. "`agentbox`: image, managed settings and launcher" and "The launcher contract" name the two settings; Decision 14 points to Decision 21.
- README: "The launcher" says a plain session starts in manual mode and that Shift+Tab switches to auto mode; "Logging in" says the folder trust dialog defaults to *No, exit*; "Claude Code's own sandbox" says no hook or mod loads, and why; "Agent Intercom" says it was tested with the example policy's version; the RAM bullet adds the 2.1.323 figure. "Open questions": item 3, mods Claude writes, is gone, and the logins other than Pro become item 3.
- `docs/release-tests.md`: new section "Claude Code 2.1.323, before v0.4.0", listed in the table of contents. "Not covered yet": the linked sessions' bullet no longer names 2.1.284; a new bullet for a mod in manual mode without `allowManagedHooksOnly`.

#### Decisions

- Decision 20: hooks and mods only from the managed settings, which define none. From 2.1.321 a mod Claude writes turns on without asking in bypass and auto mode and runs outside the inner sandbox, with the login readable; `allowManagedHooksOnly` stopped it in both modes, and built-in plugins and linked sessions kept working. The cost: no hooks or mods from the user, a project or a plugin.
- Decision 21: interactive sessions start in manual mode. With 2.1.323 and a Pro login they started in auto mode, Claude Code's new default, against Decision 14's interactive default. Its notice is already in 2.1.284, so when it began for the sandbox is not known.

#### Notes

- Tested on `sandbox-vm` with the working tree, the settings as extra vars: the image build and `changed=0`; every row of the linked-session table; the mod test in `--auto` and in auto mode, with and without `allowManagedHooksOnly`; `defaultMode` with a plain session and with `--auto`; the known-unknowns session. Logins other than Pro and `channelsEnabled` not tested: no such login was available.

### 2026-11-13

#### Changed

- Linked sessions get a name, the Agent Intercom. The section "Sessions that talk to each other" in `docs/design.md` and in the README is now "Agent Intercom", with the TOCs, the links to it, Decision 19 and the README's `agentbox` row; the comments in the role and the example inventory that point to it follow. The variables, files and units keep their `peer` names.
- `docs/design.md`, "`agentbox`: image, managed settings and launcher": the role's list of what it sets up names the peer broker, its unit and its two files, installed only with `agentbox_peer_links` and removed without.

#### Notes

- `docs/release-tests.md`, "Not covered yet": the linked sessions' bullet adds logins other than Pro, and points to "What was tested" for Claude Code 2.1.284, which is where that is said, instead of "What is open".
- Claude Code's release notes from 2.1.285 to 2.1.323 read for what touches the collection. `docs/design.md`, "Known unknowns": a new item 4, open. From 2.1.321 a mod Claude writes turns on without asking in bypass mode, so in an `--auto` session, despite the managed `allowUnsandboxedCommands: false` and `allowManagedDomainsOnly`. It runs outside the inner sandbox, and whether `allowManagedHooksOnly` or `disableAllHooks` keeps it off is not known. It needs an answer before the pin moves to 2.1.321 or later, while moving past 2.1.317 brings four sandbox fixes, listed there. "How they were tested" now says the first three. `docs/design.md`, "Agent Intercom", "What is open": Team, Enterprise and API-key logins probably need `channelsEnabled: true` in the managed settings for channels (release notes 2.1.81 and 2.1.128), which the collection does not set; only a Pro login was tested. README, "Open questions": both, as items 3 and 4. Not affecting the collection: stdio servers offered MCP 2026-07-28 from 2.1.292, which the broker answers with 2025-06-18; an unreadable managed settings file no longer stopping Claude Code from 2.1.285, which the launcher's check before the start covers; and the `ALL_PROXY` changes, since the collection sets `HTTPS_PROXY`.
- Not yet showing linked sessions: `docs/images/architecture.svg` and the interactive version linked from the README. They show the sandbox without links, which is the default.

### 2026-11-05

#### Added

- Sessions that talk to each other. With `agentbox_peer_links` in the inventory, Claude in one session can talk to Claude in another, with nobody typing. New in the role `agentbox`: `agentbox-peer-broker`, a deterministic Python program in a hardened system unit, one Unix socket per project with the sender taken from the socket, a tool `send`, a message budget per pair of projects that only a person starting a session resets, every message in the journal; `tasks/peer.yml`, which also removes it all when the links are gone. The launcher links a plain interactive session in a project with a link: its socket, `managed-mcp.json`, Claude Code's development channels, no `DISABLE_TELEMETRY`. `--auto`, `-p` and other commands are not linked. `dev/test-peer-broker.py` tests the broker alone.
- `docs/design.md`: new section "Sessions that talk to each other", with what was tested. README: new section of the same name, a line in "What it protects, and what not", and the `agentbox` row. `dev/linting.md`: "The peer broker". `docs/release-tests.md`: when to repeat it, and what is not covered. `examples/group_vars/agent_sandbox.yml`: the links, commented out.

#### Changed

- `docs/design.md`, "Core and extensions": linked sessions join repository tokens as a former extension candidate that is in the core.

#### Decisions

- Decision 19: linked sessions are core, off by default, and for interactive sessions only. Without links, the launcher and the managed settings render byte for byte as before, checked against the previous commit. A link costs telemetry in those sessions, because Claude Code's channels do not work with `DISABLE_TELEMETRY`; accepted as the price of channels.

#### Notes

- Tested on a VM with Claude Code 2.1.317, through the launcher: a conversation with nobody typing, the budget stopping it, `--auto` not linked, a sandboxed command refused at `socket(AF_UNIX)`, and the play's second run at `changed=0`, with and without links. Not with the pinned 2.1.284 of the example policy. No image change, so no new tag.

### 2026-11-03

#### Added

- `dev/releasing.md`: new section "Announcing", listed in the table of contents, and step 8 in "How to release": announce the release on Mastodon and X by hand once the GitHub release is up, from a template: the headline change first, the repository linked, not the release page, whose link card is always GitHub's generated release card instead of the social preview banner (checked with `v0.3.0`), hashtags on Mastodon, on X the link in the first reply, the banner with its alt text only where a post has no link card; on X, 280 characters with a link counting as 23, short sentences instead of bullets, and two or three hashtags.
- README: new section "Updating the collection", after "Install" and listed in the table of contents. Read the release's "Action needed on an existing install" first, snapshot the VM, install the new tag over the old one or bump `version:` in `requirements.yml`, check with `ansible-galaxy collection list`, then `provision`, `sandbox --check --diff` and `sandbox`. From a Git URL `ansible-galaxy` installs every time, also an older tag over a newer one, so `--force` is not needed; it replaces the installed collection as a whole, and leaves the working directory alone. Going back: the previous tag and the snapshot. Tested with `-p` in a throwaway directory, from GitHub: `v0.2.0`, then `v0.3.0` and the unpinned URL without `--force`; `requirements.yml` at `v0.2.0` over `v0.3.0`, and back; a file added inside the installed collection gone after the next install.

#### Changed

- The project gets a brand name, **sacVB**: sandbox for agentic coding on VirtualBox. README: the title becomes "sacVB: a sandbox for agentic coding on VirtualBox", and the intro spells the name out; `galaxy.yml`'s description starts with it. `docs/images/README_banner.png`, also the GitHub social preview, shows sacVB as a wordmark above "sandbox for agentic coding on VirtualBox", where it said "A sandbox for agentic coding on VirtualBox"; the README's alt text names it.
- README, "Install": the command installs the release by its tag, `,v0.3.0`, instead of `main`; a tag is the commit that passed the release tests and is never moved, while `main` is what comes next, untested as a release, and still reports the last release's version. `dev/releasing.md`, "How to release", step 3 names the three pinned examples a release updates.

#### Decisions

- sacVB is a brand only: the repository stays `ansible-agent-sandbox` and the collection `tutner.agent_sandbox`, so install URLs, FQCNs and existing playbooks keep working. Written `sacVB` in prose, `sacvb` where only lowercase works, such as GitHub topics and file names.

## [0.3.0] - 2026-11-03 — Tuning the VM & Super Nice Diagrams

### 2026-11-03

#### Added

- `docs/release-tests.md`: new section "The release test of v0.3.0", listed in the table of contents: steps 1 to 9 on `59a7843`, on a new VM `rt-vm` with 4 GB beside the `sandbox-vm` in use, with each step's `changed=` count, all passed; the upgrade test from `v0.2.0` on `sandbox-vm`, where `provision` applied `vm_memory_mb: 4096` to the powered-off VM; two observations, no bug: `git push -u` in Claude's sandbox wrote `.git/config` this time, unlike finding 1 of `v0.2.0`, and the memory and CPU step is untested on a saved or paused VM. "Not covered yet" names the first.
- Linting with `yamllint` and `ansible-lint`. `.yamllint`: yamllint's defaults, lines up to 120 columns, and the settings ansible-lint expects. `.ansible-lint`: the `production` profile, without `.claude/`, `.vscode/`, `.ansible/`, `docs/`, `dev/` and `security/`, and three rules skipped, each with its reason: `var-naming[no-role-prefix]` (the variable names are the interface), `name[template]` (the `[{{ vm_name }}]` prefix) and `galaxy[no-changelog]`. New `dev/linting.md`: how to run them, what they check, the configs and the skips, and how to install them on Ubuntu 22.04, not with ansible-core 2.17 pinned, which ansible-lint 26.10.1 refuses. `docs/release-tests.md`, "Before": both pass on the commit under test. `.claude/CLAUDE.md` lists `dev/linting.md` as context.
- `security/audits/2026-11-03-ansible-lint.md`: an audit of what a pipx install of ansible-lint 26.10.1 pulls in. Socket Firewall allowed all 31 packages; OSV lists 17 advisories, all in `filelock` 4.1.0, which pip picks on Python 3.10; one of them is reachable, and only when ansible-lint's cache falls back to `/tmp`. With the reachability from ansible-lint's source, ranked recommendations, and the OSV check script.
- `virtualbox_vm`: `provision` applies `vm_memory_mb` and `vm_cpus` to an existing VM with `modifyvm` when it finds the VM powered off (or aborted) and either value differs. Before, both were used only when the VM was created, and changing them for an existing VM did nothing, silently. A VM that is running, paused or saved keeps its values, with a message naming the configured and the asked-for values and what to do; the role never shuts a guest down for them. `vm_disk_size` and `vm_vram_mb` still apply only to a new VM. The role's defaults, `examples/host_vars/sandbox-vm.yml` and `docs/virtualbox.md`, "Provisioning", say so; the README's "Create the VM and the sandbox" and "Starting and stopping the VM" too.
- README: new section "Tuning the VM", listed in the table of contents. A table of the VM's and the session's size variables, where each is set and when it takes effect; the commands to change the VM's memory and CPUs and check them; that a snapshot `restore` brings back the values recorded in the snapshot; applying the session limits with `sandbox --tags agentbox`; how big for one session and for more; what the VM costs the host: VirtualBox keeps every guest page it has used, the guest's file cache among them, until the VM stops, so the VirtualBox process grows towards `vm_memory_mb` while the guest shows little in use, and a host that swaps slows the guest down, with `TM: Giving up catch-up attempt` in `VBox.log`; and that the disk size applies only to a new VM.
- README, "Updating Claude Code": how to name the tag. The role compares tags for equality only, never by order. The recommended tag is the collection's default tag plus `-cc` and the Claude Code version, such as `0.2.0-cc2.1.290`: it shows which Claude Code an old image holds, cannot be confused with a later default of the collection, and uses `-` because image tags do not allow `+`. The example changes from `0.3.0` to `0.2.0-cc2.x.y`, and so does the update row of `docs/images/claude-code-image.svg`, regenerated from its source. `docs/design.md`, "`agentbox`: image, managed settings and launcher": a new point, "A tag is a name, not a version", which says the same and adds that the collection's default follows the collection version of the release that last changed the image.

- `dev/flatten-svg.py` and `dev/diagrams/`: each diagram now has a readable source, with classes and CSS custom properties, and the script turns it into the published file in `docs/images/`: light colours and fonts as attributes, solid tints, CSS only for the dark override. Python 3 standard library only. `docs/images/architecture.svg` is regenerated from its source; its elements are unchanged, only the order of its dark CSS rules differs. `dev/diagrams.md` describes the source and the published file, the rules for a source (no `<tspan>`, which ImageMagick lays out on top of the text before it), and the workflow.
- `docs/design.md`, "`agentbox`: image, managed settings and launcher": a second diagram, `docs/images/claude-code-image.svg`, of how Claude Code gets into a session. The pinned version and tag in the inventory, the root-owned recipe and its hash, when the role builds, keeps or fails, the build steps with the host each needs through Squid, the image storage with the old tag kept, the role's check of the image, the launcher with `--pull=never`, and the session where `dev` cannot update Claude Code; below, the four steps of an update, going back, and a forgotten tag bump. The README's "Updating Claude Code" links it. `dev/diagrams.md` covers both diagrams, with a layout grid for each.
- README, "What you get": links to the diagram `docs/images/architecture.svg` and to an interactive version of it on claude.ai, which explains each part when clicked and sends a request through the layers to show which one stops it.
- `dev/diagrams.md`: how the diagrams in `docs/images/` are made and changed. Why light colours are attributes and CSS holds only the dark override (CSS variables showed as black in librsvg viewers; ImageMagick ignores `fill-opacity`), the rules, the palette with its tints and how to compute a new one, the layout grid, and how to check a change with `xmllint` and ImageMagick. `.claude/CLAUDE.md` lists it as context.
- `docs/design.md`, "Why this stack": a diagram next to the ASCII tree, `docs/images/architecture.svg`. It shows the nested layers from the VM to Claude Code under bubblewrap, the four host paths mounted into the container, the only way out (pasta as uid `agent`, the nftables owner rule, Squid's allowlist, the NAT NIC) with where other traffic is rejected or answered 403, the account `ansible` reached over SSH on the host-only NIC, and the role that builds each part as its outline colour. A hand-written SVG with the light colours as attributes, so it renders in plain SVG viewers too, and a dark variant through `prefers-color-scheme`; the alt text describes it.
- `.claude/CLAUDE.md`: issues get a type (Feature, Bug or Task), not the labels `bug` or `enhancement`; labels only for what a type cannot say.
- README: new section "Starting and stopping the VM", listed in the table of contents. The VM does not start with the host; `provision` starts an existing VM that is off and waits for it, and needs the network for Debian's `SHA512SUMS`; or `VBoxManage startvm --type headless` followed by the playbook `wait`. Stopping with `VBoxManage controlvm <vm> acpipowerbutton`, and that a shutdown clears every `session` token.

#### Changed

- README, "Starting and stopping the VM": `acpipowerbutton` returns at once, and the guest powers off on its own some seconds later, minutes on a host that is swapping; a loop on `VBoxManage list runningvms` waits until the VM is off, instead of a single check, and `VBoxManage controlvm <vm> poweroff` is the hard way for a guest that never gets there. "Tuning the VM" uses the same loop.
- The first lint run's findings, none of which was a bug: `become: true` beside `become_user:` on seven tasks in `agentbox`, `egress_proxy` and `podman`, so they no longer depend on the play's `become`; `changed_when: true` on the image build, which runs only when the tag is missing, and on the handler `Migrate rootless Podman storage`; six lines over 120 columns rewrapped, in `playbooks/snapshot.yml`, `agentbox`'s `git_token.yml` and `virtualbox_vm`'s `preflight.yml`, where the host-only interface check names the interface once, as `_ifname`. No change in behaviour.
- README, "Updating Claude Code": the full command to apply an update, `ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox`, run from the working directory, instead of only naming the tag; where the two values live (`group_vars/agent_sandbox.yml`); that the new image is built beside the old one and the next session runs it; and that it reaches every project on a VM, since a VM has one image for all of them, and every VM in the group whose values come from `group_vars`, with `--limit <vm>` to try one first. A running session keeps the old image until it ends. The sentence linking the diagram is no longer part of the last bullet about tag names. The same for allowing a host: the full command, `ansible-playbook tutner.agent_sandbox.sandbox --tags egress,agentbox`, instead of only the tags.

## [0.2.0] - 2026-11-03 — Repository Tokens

### 2026-11-03

#### Changed

- README: a new banner, `docs/images/README_banner.png` (1280×640, also GitHub's social preview): a hooded robot with red eyes at a desk behind prison bars, its terminal answering `sudo: not found`, under a "World domination (pending approval)" poster, with the collection's name, its tagline "Let it work. Keep it in." and its four layers. Stripped of metadata; the alt text describes it.

### 2026-11-02

#### Added

- `docs/release-tests.md`: new section "The release test of v0.2.0", listed in the table of contents: the run of steps 1 to 9 on a new VM, steps 1 to 5 on `e31a15e` and 6 to 9 on the fix `6a30875`, with each step's `changed=` count; the known unknowns repeated on the same VM; the upgrade test from `v0.1.0`; three findings. "Not covered yet" drops the upgrade test and step 5 on a new VM, and names what step 5 leaves out and the unfixed check-mode finding.
- README, "Repository tokens": Claude Code's sandbox keeps the commands Claude runs from writing `.git/config`, so `git push -u` records no upstream although it says so and exits 0, and `git config` in the repository fails; set those up in `agentbox <project> bash`. Found in the release test of `v0.2.0`.
- Repository tokens: a project's tokens for cloning private repositories and pushing to any, each with the lifetime `session` (on tmpfs, deleted by the launcher when the project's next session ends, never on disk or in a snapshot) or `permanent` (in `~agent/.agentbox-tokens/<project>/`). New playbook `git_token` (`-e project=<name>`, `-e git_token_action=remove`), which fetches each token on the controller with `git credential fill`, so any credential helper there answers, run from `/` with no prompt; refuses a host off `egress_allowlist`; keeps the token out of every log (`no_log`, also under `-vvv` and `--check --diff`); and replaces what the project had. New variable `agentbox_git_tokens`, with a commented example in `examples/host_vars/sandbox-vm.yml`, and `agentbox_token_dir_name`. The image gets `git-credential-agentbox`, a credential helper for every host that answers from the mounted tokens, `session` before `permanent`, HTTPS only, and never stores. The launcher mounts them read-only at `/run/agentbox/git/`, names each token's host and lifetime at the start, and refuses a start while the project's session runs. The managed settings deny Claude's Edit tool `/run/agentbox/**`; not the Read tool, since Claude Code turns a Read deny into an empty tmpfs for the sandboxed commands, git among them. README: new section "Repository tokens", and a bullet under "What it protects, and what not": a token is readable by every command. `docs/design.md`: the section describes the code now, with what was tested on the controller and on a VM, and the findings; `docs/release-tests.md`: new step 5 for the tokens, through a shell and through Claude, with a private repository of your own kept for tests.
- `examples/ansible.cfg`: a commented-out `log_path = ./ansible.log`, since Ansible writes no log by default; the README's list of the example files mentions it.
- README, "Autonomous mode": a long silence of `-p` need not be a hang; an overloaded API answers `529 Overloaded`, which Claude Code retries quietly before it gives up. "Claude Code's own sandbox": how to see that a command Claude runs is inside the sandbox, with `podman top` from a second shell, and what to expect (`/run/podman-init`, `claude`, the command below `bwrap --new-session`). Both taken from the private repository's notes.
- `dev/releasing.md`: how this collection is released. What a tag means (never moved once pushed; not every commit tagged), which version a change gets (patch, minor, none for docs, 1.0.0 once the extension points are stable), the steps of a release, and the GitHub release that follows every tag (title, short notes with links at the tag, no pre-release for 0.x, no artefacts). `.claude/CLAUDE.md` refers to it, adds `dev/` to the doc files, and has the check before every commit whether a release is due and which version. Its rule on naming the AI model in commit messages now counts the `Co-Authored-By` trailer, so the model is no longer named twice.

- `docs/release-tests.md`: new section "The install of v0.1.0 from GitHub", listed in the table of contents: the first install from the GitHub URL at the tag, identical to the tag apart from the built `MANIFEST.json` and `FILES.json`, and the sandbox roles with `--check --diff` on the VM of the upgrade test, with nothing to change. The install from GitHub is gone from "Not covered yet".

#### Changed

- `snapshot` take: the wait for the guest to stop polls on through `showvminfo`'s transient `E_ACCESSDENIED` ("The object is not ready") while the VM is stopping, and waits for `poweroff` or `aborted` rather than anything but `running`; a new assert refuses the snapshot, with a message, if the guest did not stop in time. Before, that error failed the play with the VM off and no snapshot, a race that the release test of `v0.2.0` hit at step 6; and a `stopping` VM passed as stopped.
- The launcher stops the container on `SIGHUP`, `SIGINT` and `SIGTERM`, so a dropped SSH connection ends the session. Before, the hangup killed `podman run` but not the container, which `conmon` kept running, holding the project's name until stopped by hand; seen in the VM test, and already true of `v0.1.0`. README, "The launcher": a lost terminal ends the session; `tmux` or `nohup` for a run that should outlive it. `docs/design.md`, "The launcher contract": the same, with why.
- The image changes, so the default `sandbox_image_tag` is now `0.2.0`, as in `examples/group_vars/agent_sandbox.yml`. **An existing install must bump its tag**: the role refuses to rebuild 0.1.0 from the new recipe. The build label is now `agentbox.build-sha256`, over the Containerfile and the files it copies, instead of `agentbox.containerfile-sha256`. The role's check of the image also asserts git's credential helper. The launcher no longer `exec`s `podman run` but waits for it, to delete a session token afterwards. The role's sandbox user lookup moved to `tasks/paths.yml`, shared with `git_token`.
- `docs/design.md`: "Private repositories" is now "Repository tokens", since pushing needs a token for a public repository too. It moves out of "Possible features" into a section of its own, marked planned, with the design as decided: two lifetimes, `session` (on tmpfs, deleted by the launcher when the session ends, never in a snapshot) and `permanent` (on disk); tokens fetched on the controller with `git credential fill`, so any credential helper answers and the collection knows no password store, run from `/` so that no repository's own credential settings apply; a playbook `git_token` that writes and removes them, apart from the `sandbox` run; a host off the allowlist refused; a credential helper in the image that never stores, read-only mounts per lifetime, a Read and Edit deny on them, and the launcher naming each token's host and lifetime; what it does not protect, and what done would mean. "Core and extensions" and "Secrets, honestly" point to it.
- README, "Check the sandbox": the roles' own checks run from the VM, not from inside a container; when to run the smoke tests (once after the first `sandbox` run, before the baseline snapshot, and after changing the allowlist or the policy), and that nothing enforces them.
- README, "Install": no existing Ansible project is needed; where `ansible-galaxy` puts the collection (`~/.ansible/collections/ansible_collections/tutner/agent_sandbox/` by default), `-p` with `collections_path`, `ansible-galaxy collection list` to find it, and `requirements.yml` for a project you already have. "Configure": the collection brings the playbooks, the contents of `examples/`, copied into it, are the whole working directory, and every command runs from inside it, since Ansible reads `ansible.cfg` from the current directory.
- `docs/virtualbox.md`, "VirtualBox 7.0 specifics": the 6.x and 7.0 names of the `modifyvm` flags as a table; the old key names `showvminfo` prints and why they matter; why `Debian_64` is only a GUI label, with a command to check the guest's release; why the VMDK subformat is pinned; new item 8, `qemu-img` 6.2 on an Ubuntu 22.04 host being enough. "Snapshots": long chains slow disk I/O and take space, which is why `take` prunes. All taken from the private repository's README, where they were documented before.

#### Decisions

- `docs/design.md`, Decision 18: repository tokens are core, not an extension, while the extension points are not built; they come from the controller's git through `git credential fill`; they have a `session` and a `permanent` lifetime; neither is minted or revoked at the remote, so the token's scope and expiry are the limit.

#### Notes

- Release test of `v0.2.0`, recorded in `docs/release-tests.md`: all steps pass, step 6 after the fix `6a30875`; the known unknowns give the answers of 2026-10-31; the upgrade from `v0.1.0` shows exactly the changes listed here, after the tag bump it refuses to do without, then `changed=0`. Findings: `snapshot` take failed on VirtualBox's transient error while the guest was stopping (fixed); Claude cannot write `.git/config` in its sandbox (Claude Code's behaviour, now in the README); `--check --diff` does not show an image rebuild, already so in `v0.1.0` (not fixed).
- Repository tokens tested on a VM, by hand, with a self-hosted GitLab and a private GitHub repository kept for tests: both lifetimes, in a shell and through Claude's sandbox, the token in no file, config or transcript, the session token gone after the session and after a dropped connection. Four findings, recorded in `docs/design.md`, "Findings on the VM": the playbook tried `sudo` on the controller under an inventory with `ansible_become: true` in `group_vars/all.yml`, fixed with a task variable; a dropped connection left the container running, fixed in the launcher; a Read deny hid the tokens from git inside Claude's sandbox, so it went; `git clone <url> .` fails inside Claude's sandbox on Claude Code's `/dev/null` stand-ins in `/work`.

### 2026-10-31

#### Added

- README: a banner under the title, `docs/images/README_banner.png` (1280×640, also fit for GitHub's social preview): a retro robot working contentedly in a cosy cell behind bars, labelled with the VM, rootless Podman and the egress allowlist. Stripped of metadata.

#### Changed

- README: the title says what the collection is, "A sandbox for agentic coding on VirtualBox", instead of the repository's name.

## [0.1.0] - 2026-10-31 — A system you can build on

### 2026-10-31

#### Added

- `.claude/CLAUDE.md`: the project's conventions for working on it with Claude Code — the rules for the public repository (nothing private, the noreply address, VirtualBox only, semver below 1.0.0, Git install only, release tests before a release), the commit and CHANGES.md rules. `.gitignore` keeps Claude Code's per-machine `.claude/settings.local.json` out.
- `docs/release-tests.md`: the release tests. A checklist for running them before a release, on a new VM from the release's commit and with the public docs alone: provision, `sandbox` twice with `changed=0` the second time, the README's smoke tests, snapshots taken and restored with `ssh` right after, `destroy` on a VM with snapshots; an upgrade test with `--check --diff` where a release changes a role, and the known-unknowns session where it changes Claude Code, the managed settings or the launcher. Then the record of the runs before `v0.1.0`: three full runs on fresh VMs, the re-test that explained `destroy`'s failure on VMs with snapshots, the upgrade of the VM the design was developed on from the roles' older copies, and the known-unknowns session, with what each found and the commits that fixed it. The README and `docs/design.md` point to it.
- `docs/design.md`: the design behind the collection, edited from the private repository's design docs for the public: the layers, the sandbox account, the four roles with their traps and the finding on what a pasta container can reach, the policy surface, the launcher contract, "Secrets, honestly", core and extensions, the extension points (planned), the rules for extensions and the security boundary (proposed), the known unknowns with their results and the plan they were tested by, the possible features, why not bare metal, the decisions in force with their reasoning, and gVisor in a section of its own, marked experimental. New in it: the rule for credential extensions, which follows from the test of the environment: no credential in the environment or on a command line; a file under the credentials deny where Claude Code reads it; a narrow scope, and saying so, where a command such as git does. The README's "What it protects, and what not" points to it.

- README: new section "Check the sandbox", listed in the table of contents: the smoke tests to run once as `agent` after the first `sandbox` run and before the baseline snapshot. They check that the memory limit binds, an allowlisted host works through the proxy, a host not on the list gets Squid's 403, a direct connection past the proxy is refused, no resolver answers, and the launcher runs as uid 1000 with the policy's limits and the pinned Claude Code. The proxy address is read from `$https_proxy`, which Podman's `containers.conf` hands to every container. The step to take the baseline moved there from "Create the VM and the sandbox", and `docs/virtualbox.md` says to take it after the smoke tests.

#### Changed

- `docs/design.md`: the reference architecture from the private repository, edited and folded in as "Why this stack" under "The layers": a diagram of the stack as the core builds it, why the guest is Debian 13 whatever the host runs (Ubuntu 22.04's Podman 3.4 has no pasta, which the egress rule depends on), why rootless Podman rather than Docker, egress as an allowlist rather than no network, and only the project mounted into a session. gVisor is left out of the diagram and points to its experimental section; the old advice of scoped tokens in environment variables points to "Secrets, honestly", which says why it does not hold. `docs/virtualbox.md`, "Adding a VM": sizing guidance next to the role's defaults. The README's "What you get" points to "The layers".
- README: the results of the tests for the open questions, on Claude Code 2.1.284. "What it protects, and what not" has a new item: every command Claude runs inherits the session's environment, `agentbox_claude_env`, `agentbox_auto_claude_env` and the API key included, and command lines are readable through the container's `/proc`, while another process's environment and the login are not; so no credential goes into the environment or onto a command line. "Logging in" and "Configure" say so for the API key and for the environment. "The launcher": a second session in the same project is refused, and two sessions in different projects, each cloning a repository and running `npm install`, peaked at about 310 MB each. "Open questions" now lists what those tests left open: heavier work in two sessions, and whether Claude Code withholds `ANTHROPIC_API_KEY` by name. The comments on `agentbox_api_key_secret` and `agentbox_claude_env` in the role's defaults say the same.
- `examples/group_vars/agent_sandbox.yml`: `DISABLE_ERROR_REPORTING: "1"` added to `agentbox_claude_env`, next to `DISABLE_TELEMETRY`. The image's Claude Code (2.1.284) knows the switch, and error reporting's host was never seen, so it is off and denied on purpose, like telemetry. The README's "Egress" says so, and error reporting is gone from its "Open questions".
- `destroy`: works on a VM with snapshots. `unregistervm --delete-all` failed as soon as the seed ISO was referenced by a snapshot as well as the current state, as on every VM after its first `take`: it stopped at the base disk with `E_ACCESSDENIED`, leaving the disk registered, the `.vbox` and the build artefacts behind. Now `unregistervm --delete` removes the disks and the `.vbox`, `closemedium dvd --delete` the seed ISO, once, and the machine folder is removed after a check that it is named after the VM. Tested on a VM with a branched snapshot tree, and on a VM that no longer exists. `docs/virtualbox.md` says so, and that the snapshot state file outlives `destroy`.
- `snapshot`: `take` and `restore` return only once a VM they restarted answers over SSH again. Before, the playbook ended while the guest was still booting, and the next `ssh` was refused. The role records which VMs it started (`_snapshot_started_vm`), and a second play in the playbook runs `wait_for_connection` for those alone, within `vm_boot_timeout`; a VM that was off, and the actions `list` and `delete`, are not waited for. The README and `docs/virtualbox.md` say so.

- `virtualbox_vm`: the snapshot state file is written to `snapshot_state_dir`, next to the inventory, as documented. `tasks/snapshot.yml` still built its path from `playbook_dir`, so with the installed collection it landed inside the collection, under `playbooks/state/`, and a reinstall would lose the recorded baseline.
- `examples/group_vars/agent_sandbox.yml`: `production.cloudfront.docker.com` added to `egress_allowlist`. Docker Hub now serves image blobs from there, and without it the first image build fails: Squid answers 403 on the pull of `debian:trixie-slim`.

### 2026-10-30

#### Added

- The collection `tutner.agent_sandbox`, for VirtualBox only: the role `virtualbox_vm` and the playbooks `provision`, `wait`, `snapshot` and `destroy`, which create the Debian 13 VM from a checksum-verified cloud image with a cloud-init seed, snapshot it with one rolling slot plus a baseline, and tear it down; the roles `podman`, `egress_proxy` and `agentbox` and the playbook `sandbox`, which turn it into the sandbox. All taken from a private infrastructure repository where they run on a VirtualBox VM. Also `galaxy.yml`, `meta/runtime.yml` (ansible-core 2.17 or newer), an example inventory, host_vars, policy and `ansible.cfg` under `examples/`, a README that says up front it is for VirtualBox, `docs/virtualbox.md`, and the MIT licence.

#### Decisions

- gVisor is not part of the core: rootless `runsc` starts only with `--ignore-cgroups`, and then no limit binds. The launcher has no `--runtime=runsc` switch; gVisor is to come back as an experimental extension.
- VirtualBox is the only supported platform. The collection creates the VM it configures, and the docs assume VirtualBox throughout.
- No switch to turn the egress proxy off: the core promises default-deny egress.
- The generated snapshot state (`state/<host>-snapshot.yml`) goes next to the user's inventory, not into the installed collection (`snapshot_state_dir`).
