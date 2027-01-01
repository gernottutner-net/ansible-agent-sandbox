# sacVB: a sandbox for agentic coding on VirtualBox

![sacVB, sandbox for agentic coding on VirtualBox: a hooded robot with red eyes sits at a desk behind prison bars, its terminal answering `sudo: not found`, under a "World domination (pending approval)" poster, beside the line "VirtualBox may not be a course of action worth pursuing.": a disposable VM, rootless Podman and an egress allowlist](docs/images/README_banner.png)

**sacVB** — sandbox for agentic coding on VirtualBox —
is an Ansible collection, `tutner.agent_sandbox`, for a sandbox for agentic
coding with Claude Code **on VirtualBox**, end to end: it creates the
Debian 13 VM on your VirtualBox host, snapshots and destroys it, and turns
it into the sandbox: rootless Podman under a sudo-less account, default-deny
egress through Squid with nftables behind it, and Claude Code in a pinned
image with its strict inner sandbox switched on by managed settings no
session can loosen.

VirtualBox is the only platform it supports, and the only one it is tested
on: a Debian 13 guest under VirtualBox 7.0, on an Ubuntu 22.04 host.

> **The sandbox belongs in the disposable VM this collection creates, never
> on bare metal or on a machine you care about.** Against a kernel exploit
> from inside the container, the VM is the boundary: nothing in this
> collection replaces it. Snapshot the VM before a session you do not trust,
> and roll it back after.

> **VirtualBox's future is in doubt.** Its development has slowed sharply
> since autumn 2026, and key developers are reported to have left; Oracle
> has not announced an end (as of December 2026). The VM is the boundary
> here, so if security fixes for VirtualBox stop, that boundary weakens
> over time. Alternatives are collected in
> [issue #49](https://github.com/gernottutner-net/ansible-agent-sandbox/issues/49).
>
> **For VirtualBox 7.0 they have stopped already.** This collection is
> tested on 7.0.26 only, the last release of a series that VirtualBox
> [no longer supports](https://www.virtualbox.org/wiki/Download_Old_Builds)
> since March 2025; 7.1 followed in March 2026. Only 7.2 is still
> supported, and it is not tested here yet: `provision` warns on it and
> goes on.

---

## Contents

- [What you get](#what-you-get)
  - [The playbooks](#the-playbooks)
- [Requirements](#requirements)
- [Install](#install)
- [Updating the collection](#updating-the-collection)
  - [With one command](#with-one-command)
  - [Update Check](#update-check)
- [Configure](#configure)
  - [Your own values in a file of their own](#your-own-values-in-a-file-of-their-own)
  - [Moving from one file to two](#moving-from-one-file-to-two)
- [Create the VM and the sandbox](#create-the-vm-and-the-sandbox)
- [Check the sandbox](#check-the-sandbox)
- [Snapshots and teardown](#snapshots-and-teardown)
- [Starting and stopping the VM](#starting-and-stopping-the-vm)
- [Tuning the VM](#tuning-the-vm)
- [Keeping the VM up to date](#keeping-the-vm-up-to-date)
- [Sessions](#sessions)
  - [The launcher](#the-launcher)
  - [Sessions that outlive the connection](#sessions-that-outlive-the-connection)
  - [A shell beside Claude](#a-shell-beside-claude)
  - [From the controller](#from-the-controller)
  - [The editor](#the-editor)
  - [The dashboard](#the-dashboard)
  - [Autonomous mode](#autonomous-mode)
  - [YOLO projects](#yolo-projects)
  - [Unix sockets](#unix-sockets)
  - [Logging in](#logging-in)
  - [Getting a project in](#getting-a-project-in)
  - [Browsing the agent's files](#browsing-the-agents-files)
  - [Repository tokens](#repository-tokens)
  - [Claude Code's own sandbox](#claude-codes-own-sandbox)
  - [A status line](#a-status-line)
  - [The managed CLAUDE.md](#the-managed-claudemd)
  - [Agent Intercom](#agent-intercom)
- [Egress](#egress)
- [Updating Claude Code](#updating-claude-code)
- [Software in the image](#software-in-the-image)
  - [Packages from contrib](#packages-from-contrib)
  - [Which image, and what a package adds](#which-image-and-what-a-package-adds)
  - [Software for one project](#software-for-one-project)
- [What it protects, and what not](#what-it-protects-and-what-not)
- [Open questions](#open-questions)
- [Verifying a release](#verifying-a-release)
- [Licence](#licence)

---

## What you get

Five roles. `virtualbox_vm` runs on the VirtualBox host, from the playbooks
`provision`, `snapshot` and `destroy`. The other four configure the guest
over SSH, in this order, from the playbook `sandbox`.

| Role | What it does |
|---|---|
| `virtualbox_vm` | The VM from Debian's checksum-verified cloud image: a NAT and a host-only NIC with pinned MACs, a cloud-init seed with an `ansible` account and your key, headless start; snapshots with one rolling slot plus a baseline; teardown. Details in [docs/virtualbox.md](docs/virtualbox.md). |
| `vm_updates` | Debian's updates on the VM, installed daily by `unattended-upgrades`, never with a reboot, or turned off ([Keeping the VM up to date](#keeping-the-vm-up-to-date)). |
| `podman` | Podman with crun and pasta; a sudo-less user `agent` with a pinned subuid range, lingering, and delegated cgroup v2 limits. Asserts no sudo rights and no overlapping ranges. Its parts, with diagrams, are in [docs/design.md](docs/design.md#podman-runtime-and-identity). |
| `egress_proxy` | Squid with a default-deny allowlist, and an nftables rule on `agent`'s uid that makes Squid the only way out. Probes an allowed host, a denied one and a bypass on every run. |
| `agentbox` | The image (Debian, Node, a pinned Claude Code), Claude Code's managed settings, and the launcher `/usr/local/bin/agentbox`, the only supported way to start a session. With the playbook `git_token`, it also hands a project its [repository tokens](#repository-tokens). With links in the inventory, it also sets up the [Agent Intercom](#agent-intercom), so sessions can talk to each other. Once you accept Microsoft's licence, it adds [the editor](#the-editor): VS Code in your browser, beside each session, in English only. What the role makes, with diagrams, is in [docs/design.md](docs/design.md#agentbox-image-managed-settings-and-launcher). |

Every role checks what it set up before it finishes, so a run that passes
has been observed denying, not only configured to. The layers they build,
and why Debian 13 and rootless Podman rather than the host's own system or
Docker, are in [docs/design.md, "The layers"](docs/design.md#the-layers).
A [diagram](docs/images/architecture.svg) shows how they fit together.

### The playbooks

Run them as `ansible-playbook tutner.agent_sandbox.<playbook>` from your
working directory, which `init` creates; each name links to its details and
options.

| Playbook | What it does | When you run it |
|---|---|---|
| [`init`](#configure) | Sets up a working directory with your configuration. Changes nothing in VirtualBox or on a VM | Once, at the start, or for another VM |
| [`provision`](docs/virtualbox.md#provisioning) | Creates the VM if it does not exist, starts it if it is off, and waits until Ansible can reach it | For the first setup, to start the VM, and for new memory or CPU values, with the VM off |
| [`wait`](docs/virtualbox.md#waiting-for-the-guest) | Waits for SSH and for cloud-init. `provision` runs it at its end | Rarely on its own |
| [`sandbox`](docs/design.md#the-playbook-sandbox) | Applies the roles `vm_updates`, `podman`, `egress_proxy` and `agentbox` to the running VM, and checks the result | After `provision`, after a change to your policy, and for an update |
| [`git_token`](#repository-tokens) | Writes the repository tokens of one project to the VM, or removes them | When a project needs its tokens |
| [`snapshot`](#snapshots-and-teardown) | Lists, takes, restores or deletes snapshots of the VM | Before something risky, and to go back |
| [`update_check`](#update-check) | Reports what a new release needs. Changes nothing, unless you ask it to install the controller scripts | After installing a new release |
| [`destroy`](docs/virtualbox.md#destroying-a-vm) | Deletes the VM with its disks and snapshots | To remove the VM, or before rebuilding it |

## Requirements

On the VirtualBox host, which is also where Ansible runs:

- VirtualBox 7.0 with `vboxdrv` loaded, and a host-only interface
  (`vboxnet0`, `192.168.56.1/24`). 7.0 gets no security fixes any more;
  7.2 does, but is not tested here yet.
- `qemu-img` and `cloud-localds`: `sudo apt install qemu-utils cloud-image-utils`.
- `ansible-core` 2.17 or newer.
- An SSH key pair for the VM.
- Room for the VM: 6 GB RAM, 4 CPUs and a 40 GB disk by default.
- Only for [repository tokens](#repository-tokens): a git credential helper
  on the controller that answers `git credential fill` without a prompt.

The provision playbook checks all of these but the credential helper
before it touches anything, including the KVM conflict of host kernels 6.8
and newer. Setting them up is in
[docs/virtualbox.md](docs/virtualbox.md#the-virtualbox-host).

The VM gets two NICs: NAT for the way out, and host-only for SSH and for
Squid, which cannot listen on the NAT address, because a pasta container
carries a copy of that one as its own.

## Install

You don't need an existing Ansible project. The collection is a package:
installed once, it can be used from any directory. Install a release, by
its tag:

```bash
ansible-galaxy collection install git+https://github.com/gernottutner-net/ansible-agent-sandbox.git,v0.27.0
```

A tag is the commit that passed the release tests, and is never moved;
from `v0.7.1` on, it is signed
([Verifying a release](#verifying-a-release)). Without `,v0.27.0`, you get `main`: what comes next, not tested as a
release, and still reporting the last release's version.

It goes into the first entry of Ansible's collections path, by default
`~/.ansible/collections/ansible_collections/tutner/agent_sandbox/`, for
your user only. `-p <dir>` installs it somewhere else; that directory must
then be on `collections_path` in `ansible.cfg`.
`ansible-galaxy collection list tutner.agent_sandbox` shows where it is and
which version.

Or pin the release in `requirements.yml`, for example in an Ansible project
you already have, and install it with
`ansible-galaxy collection install -r requirements.yml`:

```yaml
collections:
  - name: https://github.com/gernottutner-net/ansible-agent-sandbox.git
    type: git
    version: v0.27.0
```

## Updating the collection

A new release is installed the same way, over the old one. The steps below
do it by hand; [`agentbox-update`](#with-one-command) does steps 2 to 6 with
one command, for a working directory with the policy in two files.

1. Read the release's notes on GitHub, or its entry in
   [CHANGES.md](CHANGES.md): "Action needed on an existing install" says
   what to change in your files first, such as a new image tag.
2. Snapshot the VM, so you can go back:

   ```bash
   ansible-playbook tutner.agent_sandbox.snapshot -e snapshot_action=take -e snapshot_name=pre-update
   ```

3. Install the new version, pinned to its tag, or with the new `version:`
   in your `requirements.yml` and
   `ansible-galaxy collection install -r requirements.yml`:

   ```bash
   ansible-galaxy collection install git+https://github.com/gernottutner-net/ansible-agent-sandbox.git,v0.27.0
   ansible-galaxy collection list tutner.agent_sandbox     # shows the new version
   ```

4. Ask what the update needs, on the VM and on the controller
   ([below](#update-check)), and change your files where it says.
   The VM must be running: `update_check` reads over SSH which release
   last applied it, and of a VM that is off it reports only that it is not
   reachable. Start it as
   [Starting and stopping the VM](#starting-and-stopping-the-vm) says.

   ```bash
   ansible-playbook tutner.agent_sandbox.update_check
   ```

   Then replace the example in your working directory with the new one
   ([Your own values in a file of their
   own](#your-own-values-in-a-file-of-their-own)).

5. Run what the report's line "To apply" names, in that order. Usually that
   is `sandbox`: see what it would change on the VM, then apply it:

   ```bash
   ansible-playbook tutner.agent_sandbox.sandbox --check --diff
   ansible-playbook tutner.agent_sandbox.sandbox
   ```

   `provision` is needed only when a release lists it, as 0.3.0 did to
   apply `vm_memory_mb` and `vm_cpus`, which it does only to a VM it finds
   off; its note in the report says so. On a running VM, `provision`
   changes nothing. "Up to date: nothing to run." means there is nothing to
   apply. Releases listed without a line "To apply" need no run either, but
   stay listed until the next `sandbox` run, which records the new version.

6. Check: `update_check` now reports "Up to date" for the VM. After a run
   with `--tags`, as the report's own lines suggest since 0.9.0, it still
   lists the release, since only the selected roles are stamped (Issue #26):
   run `ansible-playbook tutner.agent_sandbox.sandbox` once without
   `--tags`, which changes nothing but the stamp. A controller
   script it reports as different, such as `agentbox-remote`, stays so
   until `update_check -e install_scripts=true` replaces it, with a backup
   of your copy.

   ```bash
   ansible-playbook tutner.agent_sandbox.update_check -e install_scripts=true
   ```

From a Git URL, `ansible-galaxy` installs every time, also an older tag
over a newer one, so `--force` is not needed. It replaces the installed
collection as a whole: a change made by hand inside it is lost. Your
working directory is not touched: the inventory, `host_vars`,
`group_vars`, `ansible.cfg` and the snapshot state stay as they are.

To go back, install the previous tag the same way, and restore the
snapshot. `sandbox` warns when the installed collection is older than the
one that last applied the VM, and goes on.

### With one command

[`examples/agentbox-update`](examples/agentbox-update) is a script for the
controller. It comes with the collection, from v0.21.0 on. If yours is
older, install v0.21.0 or later by hand first, this one time
([Install](#install)). Then install the script from it:

```bash
ansible-playbook tutner.agent_sandbox.update_check -e install_scripts=true
```

After installing the collection by hand, run `agentbox-update` with that same
release once: it does the rest of the update. From then on, it installs new
releases itself.

Read the release's notes first. **The VM must be running:** start it as
[Starting and stopping the VM](#starting-and-stopping-the-vm) says. Then run
the script from your working directory:

```bash
agentbox-update vX.Y.Z               # the release's tag
agentbox-update vX.Y.Z --snapshot    # the same, with a snapshot first
```

It installs that release, runs `update_check`, replaces your
`00-example.yml` with the new one, and checks what `sandbox` would change on
the VM. Then it shows a summary, for each VM, and asks:

```text
agentbox-update: v0.21.0 -> v0.22.0, checked. Nothing on the VM has changed yet.

  Other playbooks needed first:    none
  Your own values:                 egress_allowlist lacks docs.podman.io,
                                   which the new example adds
                                   -> yours to decide, in
                                   group_vars/agent_sandbox/50-mine.yml
  sandbox would change 2 things:   the launcher
                                   the version stamp

  Example policy:                  already current
  Full output:                     agentbox-update.log

agentbox-update: Apply this to sandbox-vm now? [y/N/d] (d: show the diff)
```

`y` runs `sandbox` and checks the result with `update_check`. `d` shows the
output of `sandbox --check --diff`, then asks again. Anything else ends the
script, with the VM as it was. If `sandbox` would change nothing, because the
VM has this release already, the script says so and ends without the question.

- **While a step runs,** a line below it shows that it is alive: the time, and
  the task Ansible is at, such as `⠹ 1:24  task 41  Install the launcher`. The
  last `sandbox` run also shows about how many tasks there are, counted in the
  check before it. A new image is built in one task: there only the time moves
  on. When the step ends, the line says how long it took.
- **Diffs** on the screen are in color; set `NO_COLOR=1` to turn that off. One
  that is longer than the screen opens in `less`, if you have it: space for the
  next page, `q` back to the question. The log has no colors.
- **The log.** Ansible's full output is in `agentbox-update.log` in your
  working directory, and on the screen when a step fails. To follow it in
  full, run `tail -f agentbox-update.log` in a second terminal. The log holds
  values of your inventory, which `--diff` prints, so only you can read it.
  Each run replaces the log of the one before. If the directory is a Git
  repository, its `.gitignore` needs a line `agentbox-update.log`; the one
  from `examples/` has it, one you made before v0.22.0 may not.

- **Your files.** It writes only `00-example.yml`, and keeps the old one
  beside it, as `00-example.yml.<date>-<time>~`, which Ansible does not
  read. `50-mine.yml` is never written: what the summary says about your
  own values is yours to decide.
- **An example you edited after all:** it shows your edits and asks before
  anything changes. Answer no to move them into `50-mine.yml` first.
- **One policy file,** `group_vars/agent_sandbox.yml`: it refuses, before
  anything changes. [Move to two files](#moving-from-one-file-to-two) first.
- **An image that needs a new tag:** the role refuses to build it under the
  old one, already in the check, so the script stops before it changes the
  VM. The summary names the image and the value to change. Change it in
  `50-mine.yml` and start the same command again.
- **Another playbook a release needs,** such as `provision`: the summary and
  the question name it, and the script does not run it. Answer no, run that
  playbook, and start the script again. The summary still names it then: only
  `sandbox` records the new version. Answer yes.
- **`--snapshot`** takes the snapshot `pre-update`, for which the VM is shut
  down and started again: its sessions end. Without it, none is taken. After
  a stop, start again without it: the VM has not changed since.
- **The way back** is printed when it ends: the command for the release you
  had, the example's backup, and the snapshot if it took one. Take back
  yourself what you changed in `50-mine.yml` for the update, such as a tag.
  A second run, after a stop, points to what the first one printed.

### Update Check

Everything the roles put on the VM reaches it with the next `sandbox` run:
the launcher, the managed settings, new packages. What no playbook run
changes is yours: your inventory, and the scripts from `examples/` you
copied to the controller. `update_check` says what an update means for
both, and changes nothing:

```bash
ansible-playbook tutner.agent_sandbox.update_check                        # report only
ansible-playbook tutner.agent_sandbox.update_check -e install_scripts=true
```

- **On the VM**, which release last applied each role. Every `sandbox`
  run records it in `/etc/agent-sandbox/deployed.json`, for the roles it
  ran: after
  `ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox`, only
  for `agentbox`. A VM that a release before 0.6.0 set up has no such
  record yet; one `sandbox` run writes it.
- **For every release since**: the playbooks to run, in order; whether
  the image recipe changed, so that `sandbox_image_tag` needs a new value,
  with yours and the new default; the new variables, each with whether
  your inventory sets it and what it does; and the controller scripts that
  are new or changed. It reads this from the collection's
  `meta/updates.yml`, which says what CHANGES.md says under "Action needed
  on an existing install".
- **In your inventory**, the variables `examples/` sets and yours does
  not. The roles have a default for each, so a missing one is not an
  error; it may be one you would want to set.
- **What your own values hide.** With the policy in two files, it compares
  your `00-example.yml` with the new one, and names what a value of yours
  keeps from you: the entries the new example adds to a list or mapping you
  replace, such as `egress_allowlist`, and a single value it changes, such
  as `agentbox_claude_code_version`. A file with a `!vault` value in it is
  not compared, and named.
- **On the controller**, each script from `examples/`, such as
  [`agentbox-remote`](#from-the-controller): not installed, current, or
  different from the collection's copy. It looks on your `PATH` first,
  then in `agent_sandbox_bin_dir` (default `~/.local/bin`, settable in
  your inventory). With
  `-e install_scripts=true` it copies them there, keeping a copy that
  differs as a backup next to it, and warns when that directory is not on
  your `PATH`.

A VM that is off gets a line saying so; the controller's part runs all the
same. On `main`, the collection still reports the last release's version,
so `update_check` lists what the releases up to it need, not what `main`
changed since.

## Configure

The collection brings the playbooks and roles; what you supply is
configuration only, in a working directory of your own. Let the collection
set it up, from any directory:

```bash
ansible-playbook tutner.agent_sandbox.init -e dir=~/sandbox
```

Ansible first prints this warning. It is harmless: there is no inventory yet,
and `init` needs none.

```text
[WARNING]: provided hosts list is empty, only localhost is available. Note that
the implicit localhost does not match 'all'
```

`init` asks for the VM's name, its address on the host-only network, its
memory, its CPUs and its disk size; Enter takes the value in brackets. The
name and the address it suggests are free: it leaves out those of the VMs in
VirtualBox, also of VMs that are off, and addresses that answer. Then it
writes the files below into that directory, and ends with the next steps: the
command for the VM's SSH key, what to adapt, the playbooks to run, and how to
get the three scripts for the controller.

- **It never overwrites a file.** A directory that already holds a part of
  the configuration is refused before the first question.
- **It writes nowhere else,** and changes nothing in VirtualBox: it reads the
  list of VMs there, and pings on the host-only network. It does not create
  the SSH key.
- **A VM not made by this collection** has an address `init` cannot know
  while the VM is off. It names such a VM if it is on a host-only network.
- **Without questions:** give the values with `-e`: `vm_name`,
  `vm_hostonly_ip`, `vm_memory_mb`, `vm_cpus`, `vm_disk_size`.
- **A name or an address that is taken** is not refused here, but said:
  `provision` starts an existing VM of that name instead of creating one, and
  refuses to create a VM with an address another one has.

By hand, copy the contents of `examples/` from this repository instead,
without the three scripts, `agentbox-remote`, `agentbox-update` and
`agentbox-web`, which belong [on your `PATH`](#update-check). Either
way, it is the whole working directory, no playbooks of your own needed. What
is in it:

- `inventory.yml`: the VM, in the group `agent_sandbox`.
- `host_vars/sandbox-vm.yml`, named after the VM: its host-only address, its
  SSH key, and optionally its size.
- `group_vars/all.yml`: sudo for the `ansible` account cloud-init creates.
- `group_vars/agent_sandbox/`: the policy, in two files: `00-example.yml`,
  which stays as it is, and `50-mine.yml` for [your own
  values](#your-own-values-in-a-file-of-their-own): the allowlist, the limits
  (memory, CPUs, processes), the image tag and Claude Code's version, the
  image's packages, for every project or for one
  ([Software in the image](#software-in-the-image)),
  environment for Claude Code, which every command Claude runs can read: no
  credentials there, optionally a [status line](#a-status-line),
  [YOLO projects](#yolo-projects), projects with
  [Unix sockets](#unix-sockets), and which
  [snapshots](#snapshots-and-teardown) are kept.
- `ansible.cfg`: pipelining, so Ansible can become the sandbox user, and
  only the VM's own key offered. A commented-out `log_path` turns on a log
  file; Ansible writes none by default.
- `.gitignore`, a hidden file, which `cp examples/*` leaves out: keeps out
  of Git, if you make the directory a repository, the logs, which hold values
  of your inventory, the backups of `00-example.yml`, and `state/`, the
  record of the VM's snapshot baseline.

The VM knows only what a playbook wrote to it. A change to your inventory
does nothing on the VM until the playbook that reads it runs again, and a
session that is running keeps what it started with:

| You changed | Run | Then |
|---|---|---|
| `agentbox_git_tokens`, or a token in your credential helper | `git_token -e project=<project>` | a `session` token: start the project's session again; a `permanent` one reaches a running session at its next git command, if the project had a `permanent` token when the session started |
| anything else in `group_vars/agent_sandbox/` but `vm_updates_enabled` and `snapshot_*`: allowlist, limits, image, `agentbox_*`, `agentbox_peer_links`, `agentbox_yolo_projects`, `agentbox_unix_socket_projects`, `agentbox_editor_*` | `sandbox` | start the sessions again |
| `vm_updates_enabled` | `sandbox` | nothing: it is about the VM, not the sessions |
| `snapshot_*` | nothing | the next `snapshot` run reads them |
| `vm_memory_mb`, `vm_cpus` | `provision`, with the VM off | see [Tuning the VM](#tuning-the-vm) |

A link or a token that is in the inventory but missing from the VM shows as
a line the launcher does not print as the session starts
([The launcher](#the-launcher)).

Run every `ansible-playbook` command below from inside that directory:
Ansible reads `ansible.cfg` from the current directory, and through it
finds the inventory. Started anywhere else, it runs with another
`ansible.cfg` and inventory, or none.

### Your own values in a file of their own

The policy is in two files, which Ansible reads in alphabetical order. A
later one wins:

```text
group_vars/agent_sandbox/
├── 00-example.yml   # the collection's example, never edited
└── 50-mine.yml      # only your own values
```

To set a variable, look it up in `00-example.yml`, where it is explained,
and write it into `50-mine.yml`. **A list or mapping of yours replaces the
example's,** it does not add to it, so copy it whole: an
`egress_allowlist` in `50-mine.yml` needs the example's hosts as well as
your own.

**After an update of the collection**, look at what the new example
changes, then replace yours with it. Your values stay as they are.
[`agentbox-update`](#with-one-command) does this for you; by hand:

```bash
collection=~/.ansible/collections/ansible_collections/tutner/agent_sandbox
diff group_vars/agent_sandbox/00-example.yml "$collection/examples/group_vars/agent_sandbox/00-example.yml"
cp "$collection/examples/group_vars/agent_sandbox/00-example.yml" group_vars/agent_sandbox/00-example.yml
```

- **What the new example adds to a list you have**, such as a host on
  `egress_allowlist`, is not on yours until you put it there; `update_check`
  names it.
- **A new Claude Code version in the example** needs a new
  `sandbox_image_tag`. With a tag of your own in `50-mine.yml`, change it
  there; the role refuses to build another image under the old one. An
  `agentbox_claude_code_version` in `50-mine.yml` wins over a newer one in
  the example: delete it there once the example has caught up.
- **Run `update_check` before you replace the example:** it lists the
  variables the new one adds, and what your own values hide of it.
  Afterwards it reports the variables as set in your inventory, since the
  example's copy is part of it, and has no old example to compare with.

### Moving from one file to two

Up to v0.19.0, the policy was one file, `group_vars/agent_sandbox.yml`, a
copy of the example with your values edited in. That keeps working: read
`group_vars/agent_sandbox.yml` where this README says `50-mine.yml`. With
two files, an update no longer means carrying the example's changes over by
hand.

Work in your working directory, with your changes committed if it is a Git
repository, and with your VM's name in place of `sandbox-vm`. The VM can be
off.

1. Record the values Ansible reads now:

   ```bash
   ansible-inventory --host sandbox-vm > /tmp/before.json
   ```

2. Put the example in place, and your file beside it:

   ```bash
   collection=~/.ansible/collections/ansible_collections/tutner/agent_sandbox
   mkdir group_vars/agent_sandbox
   cp "$collection/examples/group_vars/agent_sandbox/00-example.yml" group_vars/agent_sandbox/00-example.yml
   mv group_vars/agent_sandbox.yml group_vars/agent_sandbox/50-mine.yml
   ```

   Your file must not stay where it was: beside a directory of the same
   name, Ansible ignores it without a warning.

3. Compare with the values from before:

   ```bash
   ansible-inventory --host sandbox-vm > /tmp/after.json
   diff /tmp/before.json /tmp/after.json
   ```

   No output: nothing has changed, and there is nothing to apply. A line
   with `<` is a value of yours that is lost or changed: put it back into
   `50-mine.yml`. A variable only in lines with `>` is one the example sets
   and your file did not; the example's value now applies.

The move is done, and everything works. `50-mine.yml` still holds the whole
old file, though, and its values win: what a new example changes does not
reach you until you delete the old value. You can do that now or bit by
bit:

4. List the variables that are yours, those the example does not set, or
   sets to something else:

   ```bash
   ansible localhost -m ansible.builtin.debug -a "msg={{ (lookup('file', 'group_vars/agent_sandbox/50-mine.yml') | from_yaml | dict2items)
     | difference(lookup('file', 'group_vars/agent_sandbox/00-example.yml') | from_yaml | dict2items) | map(attribute='key') }}"
   ```

5. In `50-mine.yml`, delete every variable that is not on that list, from
   its name to its last item, with the comments that explain it: they are
   in the example. Keep each variable on the list whole, and **keep the
   comments you wrote yourself**, also those at the end of a line.

6. Run step 3 again. It shows a value you deleted by mistake, but not a
   lost comment. Before you commit the move, the old file with all its
   comments is still in your last commit, if you use Git:

   ```bash
   git show HEAD:group_vars/agent_sandbox.yml
   ```

## Create the VM and the sandbox

```bash
ansible-playbook tutner.agent_sandbox.provision    # the VM, until cloud-init is done
ansible-playbook tutner.agent_sandbox.sandbox      # the sandbox inside it
ansible-playbook tutner.agent_sandbox.update_check -e install_scripts=true    # the scripts for the controller
```

`provision` skips the creation of a VM that exists; if it is off, it
applies `vm_memory_mb` and `vm_cpus` and starts it. `sandbox`
takes the tags `podman`, `egress` and `agentbox`; a second run reports
`changed=0`, and `--check --diff` shows what a run would change.

The third command installs [`agentbox-remote`](#from-the-controller), which
starts sessions from the controller, [`agentbox-update`](#with-one-command)
and [`agentbox-web`](#the-dashboard) into `~/.local/bin`, and warns if that
is not on your `PATH`. `agentbox-remote` reaches the VM as `ssh` does, so give
`ssh` its address, account and key, in `~/.ssh/config`; `init` prints this
entry with your values:

```text
Host sandbox-vm
    HostName 192.168.56.20
    User ansible
    IdentityFile ~/.ssh/id_ed25519_sandbox-vm
    IdentitiesOnly yes
```

With another name than `sandbox-vm`, set `AGENTBOX_HOST` to it.

## Check the sandbox

The roles check their own work on every run, but from the VM, not from
inside a container. These smoke tests check it from where a session sits.
Run them once after the first `sandbox` run, before the baseline snapshot,
and again after changing the allowlist or the policy. Nothing enforces
this; it's how you see the sandbox deny before you trust it.

Run them as `agent` on the VM (`ssh` in as `ansible`, then
`sudo -iu agent`). Containers get the proxy from Podman's
`containers.conf`, as `$https_proxy`.

```bash
img=docker.io/library/debian:trixie-slim

# Limits bind: expect 2147483648
podman run --rm --memory=2g $img cat /sys/fs/cgroup/memory.max

# An allowlisted host works through the proxy: expect the package lists
podman run --rm $img apt-get update

# A host not on the list: expect Squid's "HTTP/1.1 403 Forbidden"
podman run --rm $img bash -c '
  p=${https_proxy#http://}; p=${p%/}
  exec 3<>/dev/tcp/${p%:*}/${p##*:}
  printf "CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n" >&3
  head -1 <&3'

# Bypassing the proxy: expect "Connection refused", never OPEN
podman run --rm $img bash -c 'timeout 10 bash -c "exec 3<>/dev/tcp/1.1.1.1/443" && echo OPEN'

# No resolver: expect no output, exit code 2
podman run --rm $img getent hosts deb.debian.org; echo $?

# The launcher: expect uid 1000 (dev), the limits from your policy
# (memory, pids, CPU quota), and the pinned Claude Code version
agentbox smoke bash -c 'id; cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/pids.max /sys/fs/cgroup/cpu.max; claude --version' < /dev/null
rmdir ~/projects/smoke ~/.agentbox/smoke
```

`debian:trixie-slim` has no `curl`, so the raw tests use bash's
`/dev/tcp`. The bypass test is the one that matters: a default-deny that
has never been observed denying anything is not a default-deny. The last
line removes the directories the launcher created for the project `smoke`,
so they do not end up in the baseline.

Then take the baseline snapshot, before the first session:

```bash
ansible-playbook tutner.agent_sandbox.snapshot -e snapshot_action=take -e snapshot_name=base
```

## Snapshots and teardown

```bash
ansible-playbook tutner.agent_sandbox.snapshot                                   # list
ansible-playbook tutner.agent_sandbox.snapshot -e snapshot_action=take -e snapshot_name=pre-session
ansible-playbook tutner.agent_sandbox.snapshot -e snapshot_action=restore -e snapshot_name=pre-session
ansible-playbook tutner.agent_sandbox.destroy                                    # asks first
```

`take` keeps the snapshot it just took and the baseline, the root of the
tree, and merges the rest away; the guest is shut down for it, so no RAM state is
saved. `restore` works on a running VM: it powers the VM off hard, which
costs nothing since the restore discards that state, restores the
snapshot and starts the VM again. A VM that is off stays off; start it as
[Starting and stopping the VM](#starting-and-stopping-the-vm) says. A
restore also brings back the memory and CPUs the VM had when the snapshot
was taken ([Tuning the VM](#tuning-the-vm)).
`take` restarts a VM that was running too; both return once it answers
over SSH again. `destroy` deletes the VM with all its disks and
snapshots. With more than one VM, add `--limit <vm>`.
[The dashboard](#the-dashboard) has a button for `take`. Details in
[docs/virtualbox.md](docs/virtualbox.md#snapshots).

To keep more, copy one of these from `00-example.yml` into
[`50-mine.yml`](#your-own-values-in-a-file-of-their-own):

```yaml
snapshot_keep: 2          # the one just taken, and its parent
snapshot_pinned:          # these for good, whatever take does
  - before-upgrade
```

A pin goes by name, so you can set it before or after you take the snapshot,
but before the next `take`. [The dashboard](#the-dashboard) shows which
snapshots are pinned. What a pin means:

- **It protects from `take` only.** `snapshot_action=delete` deletes a pinned
  snapshot too, and `destroy` all of them.
- **It costs disk space on the host:** what has changed on the VM's disk
  around it cannot be merged.
- **It keeps secrets of its time:** the Claude login and the `permanent`
  repository tokens that were on the VM's disk when it was taken. Revoking a
  token is what ends it, not deleting it on the VM.
- **Taking a name off the list** lets the next `take` merge the snapshot away.

With more than one VM, `50-mine.yml` applies to all of them. Pins for one VM
go into its file in `host_vars/`, which wins, and replaces the list.

## Starting and stopping the VM

The VM does not start with the VirtualBox host: after a reboot of the
host, it is off. Start it with `provision` again:

```bash
ansible-playbook tutner.agent_sandbox.provision
```

For a VM that exists, it skips the creation, applies the memory and CPUs
from your variables if the VM is off (see [Tuning the VM](#tuning-the-vm)),
starts it headless, and returns once the guest answers over SSH and cloud-init reports
done. Its preflight runs too, but nothing is downloaded: only a new VM needs
Debian's image.

Or with VirtualBox directly, then wait for the guest; the VM's name is its
inventory name, unless `vm_name` sets another:

```bash
VBoxManage startvm sandbox-vm --type headless
ansible-playbook tutner.agent_sandbox.wait
```

Or in the browser: [the dashboard](#the-dashboard) has a button for each,
start, stop and restart.

To stop it, shut the guest down cleanly, through its ACPI power button:

```bash
VBoxManage controlvm sandbox-vm acpipowerbutton
while VBoxManage list runningvms | grep -q '"sandbox-vm"'; do sleep 2; done
```

`acpipowerbutton` returns at once: it only presses the button. The guest
then stops its services and powers off on its own, which takes some
seconds, and minutes on a host that is swapping. The loop returns once
the VM is off. Only if the guest never gets there, power it off hard,
like pulling the plug:
`VBoxManage controlvm sandbox-vm poweroff`.

A shutdown or reboot of the guest clears every `session`
[repository token](#repository-tokens), which is kept on tmpfs.

## Tuning the VM

Two sizes matter: the VM's, set per VM in `host_vars/sandbox-vm.yml`, and
each session's, set in `group_vars/agent_sandbox/50-mine.yml`.

| Variable | Default | Where | Takes effect |
|---|---|---|---|
| `vm_memory_mb` | `6144` | `host_vars` | next `provision` that finds the VM off |
| `vm_cpus` | `4` | `host_vars` | next `provision` that finds the VM off |
| `vm_disk_size` | `"40G"` | `host_vars` | only when the VM is created |
| `sandbox_memory` | `2g`, no swap | `group_vars` | next session, after `ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox` |
| `sandbox_cpus` | `1.5` | `group_vars` | next session, after `ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox` |
| `sandbox_pids_limit` | `256` | `group_vars` | next session, after `ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox` |
| `agentbox_editor_memory`, `_cpus`, `_pids_limit` | `1g`, `1.0`, `256` | `group_vars` | next session's [editor](#the-editor), after `ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox` |

**The VM's memory and CPUs.** VirtualBox changes them only while the VM is
off, and `provision` never shuts a guest down for it. Change the value,
then:

```bash
VBoxManage controlvm sandbox-vm acpipowerbutton
while VBoxManage list runningvms | grep -q '"sandbox-vm"'; do sleep 2; done
ansible-playbook tutner.agent_sandbox.provision    # applies the values, starts the VM
VBoxManage showvminfo sandbox-vm --machinereadable | grep -E '^(memory|cpus)='
```

Run against a VM that is running, `provision` changes nothing and says
which values wait for the VM to be off. A snapshot records the memory and
CPUs the VM had when it was taken, and a `restore` brings them back;
`provision` applies the variables again the next time it finds the VM off.

**The session limits** are written into the launcher, not read when it
runs. Apply them with:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

A running session keeps the limits it started with.

**How big.** One session needs `sandbox_memory`, plus Squid and the guest
itself: about 4 GB for one session with the defaults. Each further session
at the same time needs another `sandbox_memory`, and with an
[editor](#the-editor) another `agentbox_editor_memory`. Details in
[docs/virtualbox.md](docs/virtualbox.md#adding-a-vm).

**What it costs the host.** A guest page, once used, stays in the host's
RAM until the VM stops: VirtualBox does not get it back when the guest
frees it. The guest also counts its file cache as free memory, while the
host does not. So the VirtualBox process grows towards `vm_memory_mb`
during a session, even while `free` or `htop` in the guest shows little in
use, and shrinks only when the VM is restarted. Give the VM what the host
can spare beside everything else it runs. If the host runs short, it
swaps, and the guest slows down with it: VirtualBox then logs `TM: Giving
up catch-up attempt` in the VM's `VBox.log`, because the guest's clock
falls behind.

**The disk** is grown once, when the VM is created. Changing
`vm_disk_size` later has no effect on that VM; for a bigger disk, create a
new VM.

## Keeping the VM up to date

The VM installs Debian's updates by itself, once a day, with
`unattended-upgrades`: security updates, those of Debian's point releases,
and those of [stable-updates](https://wiki.debian.org/StableUpdates), which do
not wait for a point release. The kernel, Podman and Squid are among them. A
VM that was off catches up after its start, unless the host runs on battery
(below). The role `vm_updates` sets this up and checks it in every `sandbox`
run.

**To install the pending updates now**, instead of waiting for the daily run:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags updates -e vm_updates_now=true
```

It installs what the daily run would, also when the daily updates are off, and
says at the end what it installed and whether a reboot is due. It does not
reboot. Without the option, `sandbox` installs no updates.
[The dashboard](#the-dashboard) shows what is pending, and has a button that
does the same.

**What does not update itself:**

- **A running kernel.** The VM never reboots on its own, since that ends
  every session; a new kernel runs after the next reboot (below).
- **The images.** Debian's packages and Node in the
  [session image](#software-in-the-image), the project images and the
  [editor](#the-editor)'s are as old as the build. A new image tag alone may
  not renew them, because Podman reuses the layers it has. A deliberate way to
  renew them is planned (issue #59).
- **Claude Code and VS Code Server.** Both are pinned:
  [Updating Claude Code](#updating-claude-code), [The editor](#the-editor).

**A package that is held back.** An update never overwrites a configuration
file that was changed on the VM. If a new version of the package brings
another one, the daily run leaves the whole package out, and says so only in
its log. Squid is such a package, since the role `egress_proxy` changes
`/etc/squid/squid.conf`. The dashboard names packages that are held back, and
why, and a run with `vm_updates_now=true` names them at its end. Update them
by hand, on the VM as the account Ansible uses:

```bash
sudo apt full-upgrade
```

When it asks about a configuration file, keep the installed version, which is
the default. Then run `sandbox`, which checks Squid's again:

```bash
ansible-playbook tutner.agent_sandbox.sandbox
```

**On a laptop**, the VM sees the host's power supply, and Debian skips the
daily run while it is on battery. If yours is often on battery when the run is
due, between 6 and 7 in the morning in the VM's time zone or after the VM's
start, use the command above now and then: it installs them on battery too.

**A new kernel** leaves a note on the VM until the next reboot. This names the
packages that wait for one, or says that there are none, on the VM as the
account Ansible uses:

```bash
cat /var/run/reboot-required.pkgs 2>/dev/null || echo "no reboot needed"
```

End your sessions first, then reboot the VM with `sudo reboot`. That clears
every `session` [repository token](#repository-tokens).

To turn the daily updates off, set this in
`group_vars/agent_sandbox/50-mine.yml` and run `sandbox`:

```yaml
vm_updates_enabled: false
```

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags updates
```

It turns them off even though Debian's cloud image comes with them on. The
package stays installed; without the line, the next run turns them on again.
Which updates are installed is Debian's default, in
`/etc/apt/apt.conf.d/50unattended-upgrades`, which the role does not change.

## Sessions

### The launcher

As `agent` on the VM (`ssh` in as `ansible`, then `sudo -iu agent`):

```bash
agentbox <project>              # Claude Code in /work
agentbox <project> bash         # a shell instead, e.g. to clone first
agentbox --shell <project>      # a shell beside a running session
```

The options go before the project, in any order: `--auto`
([Autonomous mode](#autonomous-mode)), `--tmux`
([Sessions that outlive the connection](#sessions-that-outlive-the-connection)),
and `--editor` or `--no-editor` ([The editor](#the-editor)).

- `<project>` is a plain name: letters, digits, `.`, `_`, `-`, starting
  with a letter or digit. The launcher creates `~/projects/<project>`
  (mounted at `/work`) and `~/.agentbox/<project>` (Claude Code's login and
  state) on first use.
- One session per project at a time: the container is named
  `agentbox-<project>`, and a second one is refused. Sessions in different
  projects run side by side; two at once, each cloning a repository and
  running `npm install`, peaked at about 310 MB each of their 2 GiB, on a
  6 GB VM; about 240 MB each with Claude Code 2.1.323, on a 4 GB VM, and
  about 230 MB each with 2.1.336, on a 6 GB VM.
- Each session is a fresh container, removed when the session ends
  (`--rm`). Only the project directory (`/work`) and Claude Code's state
  for that project survive. A lost terminal ends the session too: on a
  dropped SSH connection the launcher stops the container. For a session
  that should outlive the connection, use `--tmux`: see
  [Sessions that outlive the connection](#sessions-that-outlive-the-connection).
- Claude Code's temp directory is in `/work/.agentbox-tmp`: its
  scratchpad, saved long tool output, background task logs and pasted
  content. The editor shows it, and a resumed session still finds the
  files it names. It is kept between sessions and nothing empties it:
  clear it by hand with `rm -rf ~/projects/<project>/.agentbox-tmp`, as
  `agent`, while no session runs in the project. Git in the session and
  in the editor ignores it in every repository, one created during the
  session too, through `core.excludesFile` set in their environment.
  `agentbox_work_tmpdir: false` leaves it in the container's `/tmp`,
  which `--rm` deletes.
- The run policy is rendered into the launcher, not read from the
  environment or the command line: `--cap-drop=ALL`,
  `no-new-privileges`, the memory, CPU and process limits, no swap, the
  read-only managed settings. No invocation can forget one.
- A session without `--auto` starts in Claude Code's manual mode: Claude
  asks before anything its sandbox does not cover. Claude Code's own
  default is now auto mode, where a classifier decides; the managed
  settings set manual mode instead. Shift+Tab switches a session to auto
  mode.

As it starts, the launcher prints what the session gets beyond the
defaults, one line each:

```text
agentbox: repository token for github.com (permanent)
agentbox: repository token for gitlab.example.org (session, deleted when it ends)
agentbox: linked session: sends to beta, telemetry on, confirm the channel dialog
```

No line, no token or link in this session. When one you expected is
missing:

- **A token:** `git_token -e project=<project>` has not run since the
  token went into `agentbox_git_tokens`, or a `session` token was used up
  by the session before, or cleared by a reboot of the VM. git then asks
  for a username on a clone of a private repository and on a push:
  nothing in the session can answer it.
- **The link:** `sandbox` has not run since the link went into
  `agentbox_peer_links`, so the launcher on the VM has no links; or the
  session is not a plain `agentbox <project>` on a terminal
  ([Agent Intercom](#agent-intercom)).

### Sessions that outlive the connection

```bash
agentbox --tmux <project>                     # start, or attach if it runs
agentbox --tmux --auto <project> -p '<task>'  # the same, for --auto
agentbox --list                               # the projects, and which run
```

`--tmux` starts the session inside a tmux session on the VM, named
`agentbox-<project>` (a `.` in the name becomes `+`), and attaches to it.
Detach with `Ctrl-b d`, or lose the connection: the session goes on. The
same `agentbox --tmux <project>` attaches to it again, from any login on
the VM. Everything else is as with a plain `agentbox <project>`: the same
container, limits, tokens and, for a project in a link, the same linked
session.

- **One session per project, either way.** `--tmux` on a project whose
  tmux session is there attaches, and refuses if you give it a command or
  `--auto`. On a project with a plain session running, it refuses, and so
  does a plain `agentbox <project>` while the tmux one runs.
- **`--list`** prints each project in `~/projects`, with `running` when its
  container is there and `tmux` when its tmux session is.
- **Ending one:** exit Claude, or, from outside,
  `tmux kill-session -t agentbox-<project>`. The launcher then stops the
  container and deletes a `session` token, as for a lost terminal.
- **The output goes with it.** When Claude exits, the tmux session closes,
  and what was on its screen is gone. For an `--auto -p` run, have the task
  write its result into a file in `/work`.
- **A shell window beside Claude:** see
  [A shell beside Claude](#a-shell-beside-claude).
- `--tmux` needs a terminal: over SSH, `ssh -t`.
- The tmux server runs in a scope of `agent`'s own systemd instance, not in
  the SSH login it was started from, so logging out does not end it. A
  reboot of the VM does.

### A shell beside Claude

A shell in the project's sandbox, beside Claude: a container of its own,
`agentbox-<project>-shell`, on the same `/work`, from the session's image,
with its limits and behind the same Squid. It has the project's
[repository tokens](#repository-tokens), read-only as in the session, so
git there can push; none of the session's other credentials: no Claude
login, no API key. There is no inner sandbox in the shell: whatever you
run there, a project's scripts, an `npm install` or a build, can read
those tokens.

Under `--tmux` it is already open, as the tmux session's second window:

```bash
agentbox-remote --tmux <project>   # on the controller
agentbox --tmux <project>          # or on the VM, as agent
```

The session starts in the window `claude`; the status bar at the bottom
shows both, `0:claude* 1:shell-`, with `*` on the one you see.

| Keys | |
|---|---|
| `Ctrl-b 1` | to the shell |
| `Ctrl-b 0` | back to Claude |
| `Ctrl-b n` | to the next window |
| `Ctrl-b d` | detach; Claude and the shell go on |

Beside a plain session, or a second time, start one from another login:

```bash
agentbox-remote --shell <project>  # on the controller
agentbox --shell <project>         # or on the VM, as agent
agentbox --shell <project> make test   # a command instead of bash
```

In the shell, `/work` is the project, as Claude sees it:

```bash
git status              # what Claude has changed
git diff
git log --oneline -10
```

- **One per project.** A second `--shell` in the same project is refused
  while one is open; `--list` shows it as `shell`. It needs the project's
  directory, so start a session there first.
- **Ending it.** `exit` ends the shell and its container. The shell window
  of `--tmux` also ends when Claude does; one started with `--shell`
  from another login does not, and stays until you exit it. A lost
  connection ends it, as it ends a session.
- **Pushes.** git there pushes, pulls and clones with the project's
  tokens. A `permanent` one is always there; a `session` one while a
  session holds it, from the session's start to its end, whether the
  shell opened first or not. The shell names those it has at its start;
  under `--tmux` that is before the session takes its `session` token,
  which the shell then gets without a line. Without a session, git in
  the shell asks for a username where only a `session` token would
  answer: the token waits for the next session.
- **One git at a time.** git in the shell and Claude's git at the same
  moment can collide on `.git/index.lock`, as with the editor: commit in
  one place at a time.
- **What it shares with the session:** `/work` and the image, nothing
  else. Everything outside `/work` is gone when it ends (`--rm`), and its
  memory, CPU and process limits are the session's own values, counted
  apart from the session's.
- **A session started before the window came** has none: `--tmux` on a
  running session only attaches. Exit Claude and start the session again,
  and `/resume` in Claude picks up the conversation; or open the shell
  with `--shell` from another login.
- **Without the window:** `agentbox_tmux_shell: false` leaves it out; the
  next `ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox`
  brings the launcher without it.
  `--shell` works either way.

The shell needs v0.14.0 or later.

### From the controller

[`examples/agentbox-remote`](examples/agentbox-remote) runs the launcher
over SSH, so a session is one command on the controller. Install it into
`~/.local/bin`, or the directory `agent_sandbox_bin_dir` names, with
`ansible-playbook tutner.agent_sandbox.update_check -e install_scripts=true`;
the same command replaces it after an update
([Update Check](#update-check)). Or copy it into a
directory on your `PATH` yourself. Then:

```bash
agentbox-remote <project>                   # agentbox <project>, on the VM
agentbox-remote --tmux <project>            # start or reattach
agentbox-remote --tmux --auto <project> -p '<task>'
agentbox-remote --list
agentbox-remote --shell <project>           # a shell beside the session
agentbox-remote --open-editor <project>     # the session's editor in your browser
```

It takes the same arguments as the launcher and passes them on unchanged,
quotes and `$` included. `AGENTBOX_HOST` names the VM as `ssh` reaches it,
as the account Ansible uses: a `Host` from `~/.ssh/config`, or
`ansible@192.168.56.10`; the default is `sandbox-vm`. `AGENTBOX_USER` is
the sandbox account, `agent` unless `sandbox_user` says otherwise.
`--open-editor` is the one option that is not the launcher's: see
[The editor](#the-editor).

It does not use `sudo -i`, which hands the command to the sandbox account's
login shell: that shell would parse the arguments again and expand any
`$NAME` in a `-p` task. Typed by hand on the VM, `sudo -iu agent agentbox …`
does expand it; quote such a task for that shell too, or start the session
from `agent`'s own shell.

### The editor

> **The editor works in English only. Set it to English before anything
> else.** In a browser whose language is not English, the editor is
> unusable: its menus and texts come out garbled, because the browser
> fetches translations from Microsoft that do not match the server build.
> Fix it once, the first time you open it: `F1` (or `Ctrl+Shift+P`) opens
> the command palette; type *Configure Display Language*, choose
> **English**, and reload when it asks. The browser keeps the choice in a
> cookie for `127.0.0.1`, and loses it with the cookies, in a private
> window, in another browser or on `localhost`. It holds for good in a
> browser profile of its own for the editor, with English first in its
> languages: the server falls back to the browser's language when there is
> no cookie. That profile also keeps the editor's URLs, with their tokens,
> out of your everyday one.

VS Code in your browser, for the project of a running session: Microsoft's
VS Code Server, in a container of its own beside the session, on the same
`/work`. Off until you accept
[Microsoft's licence for it](https://aka.ms/vscode-server-license), which
allows one user and your own use, no sharing:

```yaml
agentbox_editor_accept_server_license: true
```

Then run:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

It downloads the server build on the VM, checks it against the pinned
SHA-256, and builds
`localhost/agentbox-editor:<agentbox_editor_image_tag>` (about 950 MB). From
then on a session started on a terminal gets an editor and says so:

```text
agentbox: editor in agentbox-<project>-editor; from the controller: agentbox-remote --open-editor <project>
```

Set back to `false`, the next
`ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox`
removes the editor's files and group. The image stays, like every old
tag, and so do the editors' settings and state in `~agent/.agentbox-editor`; delete them
by hand if you do not want them back.

On the controller, with [`agentbox-remote`](#from-the-controller):

```bash
agentbox-remote --open-editor <project>          # on 127.0.0.1:8765
agentbox-remote --open-editor <project> 8766     # another port, for a second project
```

It prints the URL, with the session's token in it, and holds an SSH tunnel
to the editor until `Ctrl-C`. Open the URL in your browser; the project is
already open. `Ctrl-C` ends the tunnel, not the editor.

- **When there is one.** For `agentbox <project>` on a terminal, with or
  without `--auto` or `--tmux`; not for a `-p` run, nor without a
  terminal. `--no-editor` leaves it out for one session, `--editor` starts
  one anyway; with `agentbox_editor: false`, only `--editor` does. It
  stops when the session ends, and `--list` shows it as `editor`.
- **Ending it:** close the editor's tab in the browser first, then the
  tunnel with `Ctrl-C`, then the session. Ended the other way round, with
  the browser tab still open, the next editor may reopen tabs you had
  closed.
- **What it gets.** `/work`, and its own settings and state in
  `~/.agentbox-editor/<project>`. No repository tokens, no API key, no
  Claude login: push from the session. Limits of its own,
  `agentbox_editor_memory` (`1g`), `agentbox_editor_cpus` (`1.0`) and
  `agentbox_editor_pids_limit` (`256`), and the same Squid as the session.
- **No extensions but VS Code's built-in ones, and none can be added.** The
  Marketplace is not on the allowlist; the extensions directory belongs to
  root in the image; and a VSIX uploaded from the browser, which would go
  past Squid, is to be refused by machine settings the editor can read
  but not change. In the release test of `v0.7.0` it was: "not in the
  allowed list". In that of `v0.7.1` a VSIX did not get that far and was
  not installed either; why is open, issue #19.
- **Your own settings** go under *User*, kept in the browser, or
  *Workspace*, in `/work/.vscode`. The *Remote* tab of the Settings UI is
  those machine settings and cannot be changed.
- **After an update from `v0.7.0`,** an unsaved `settings.json` tab from
  before may come back once from the browser's storage, and saving it
  fails with `EROFS: read-only file system`. Close it with *Don't Save*.
- **The display language:** English only, see the note at the top of
  this section. The server takes the language from a cookie, then from
  the browser's `Accept-Language`, and has no option for it; the role
  leaves Microsoft's build unmodified.
- **Two writers on `/work`.** Files are fine, but git in the editor and in
  the session at the same moment can collide on `.git/index.lock`. Commit
  in one place at a time.
- **The token** is new for each session, so a URL from an earlier session
  no longer works: run `--open-editor` again.
- **"no editor in `<project>`"** means no session runs there, or it started
  without an editor. A permission error from the tunnel right after the
  first `sandbox` run with the editor means an SSH connection older than
  the run: the account Ansible uses joined the group `agentbox-editor`
  then, and a connection kept open by `ControlMaster` does not have it yet.
  `ssh -O exit sandbox-vm` closes it.
- **Memory.** About 350 MB with a project open. Two projects with editors
  and language servers want the default 6 GB VM.
- **The browser is outside the sandbox.** It loads the editor from the VM,
  but also talks to Microsoft directly, not through Squid: the
  Marketplace, `*.vscode-cdn.net` for webviews, `www.vscode-unpkg.net` for
  translations. Only the browser does: the editor's server on the VM gets
  no further than Squid.

**Updating VS Code:** set `agentbox_editor_vscode_version`,
`agentbox_editor_vscode_commit` and `agentbox_editor_vscode_sha256`
together, from
`https://update.code.visualstudio.com/api/versions/<version>/server-linux-x64-web/stable`
(`version` there is the commit, `sha256hash` the checksum), and a new
`agentbox_editor_image_tag`; then:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

Why not VS Code's Remote-SSH into the VM: it trusts the remote side, which
here is the untrusted one, and its server would run outside every
container. That, what was tested and the rest are in
[docs/design.md, "The editor"](docs/design.md#the-editor).

### The dashboard

The sandbox in your browser: watch it, start, stop and update its VM, and take
snapshots.
[`examples/agentbox-web`](examples/agentbox-web), a script for the
controller that needs Python 3.10 or newer and nothing else. Install it
like [`agentbox-remote`](#from-the-controller), with
`ansible-playbook tutner.agent_sandbox.update_check -e install_scripts=true`,
or copy it into a directory on your `PATH` yourself. Then, in your Ansible
working directory, which only snapshots need:

```bash
agentbox-web
```

It opens the page in your browser, prints its URL and runs until `Ctrl-C`:

```text
agentbox-web: sandbox-vm at http://127.0.0.1:8770/#<token>  (Ctrl-C ends it)
```

![The tab Monitor in a browser, amber on black. VM: sandbox-vm running, with its memory, disk and load. Projects: api and webshop with a session and an editor each, webshop also with a shell, with memory, CPUs and processes against their limits; docs is not running. Below: the hosts the egress rules refused, three messages between webshop and api, and the versions.](docs/images/dashboard.png)

![The tab Manage & Control. VM: sandbox-vm running, with the buttons Start, which is off, Stop and Restart. Snapshots: the button Take snapshot, and a tree of three snapshots, each with the command to go back to it: base, the baseline, and two that build on it, before-upgrade, pinned, and new-cart, the current one. Debian's updates on the VM: two pending, sudo and tzdata, with their old and new versions; a reboot due for a new kernel; the buttons Check now and Install 2 updates; squid held back because its configuration file was changed on the VM.](docs/images/dashboard-manage.png)

The projects, hosts, messages and updates in the pictures are made up.

To print the URL and open nothing:

```bash
agentbox-web --no-open
```

Without a desktop, such as in an SSH session, it opens nothing either.

The tab **Monitor**:

| Panel | What it shows |
|---|---|
| VM | on or off, its memory and CPUs, its snapshots; the guest's memory, disk and load |
| Projects | session, editor and shell of each, with memory, CPUs and processes against their limits; `tmux` and `YOLO`; the `agentbox-remote` command to get there |
| Refused by the egress rules | the hosts Squid refused, counted, and the latest requests; how many packets nftables rejected on the way past Squid |
| Agent Intercom | the latest messages and refusals, their text included; when the broker started, and for which projects |
| Versions | the release that last applied each role on the VM, and the one installed here |

The tab **Manage & Control**:

| Panel | What it does |
|---|---|
| VM | *Start*, headless; *Stop*, a clean shutdown; *Restart*. *Stop* and *Restart* first name what they end, and ask |
| Snapshots | the snapshots as VirtualBox's tree, with the baseline, the current and the pinned ones marked, each with the command to go back to it; *Take snapshot* runs the playbook [`snapshot`](#snapshots-and-teardown), after it has named what that ends, and asked |
| Debian's updates on the VM | the pending updates, those held back and why, whether a reboot is due; *Check now* fetches the package lists, *Install* installs what [the daily run](#keeping-the-vm-up-to-date) would |

- **One action at a time.** While an update runs, *Stop* and *Restart* wait.
  An update runs on the VM by itself: it goes on when you close the page or
  end `agentbox-web`, which shows its result the next time.
- **A snapshot** shuts a running VM down and starts it again, and merges older
  snapshots away, both as [your inventory says](docs/virtualbox.md#snapshots).
  A VM that is off stays off. Its name is optional: up to 63 letters, digits and
  `.` `_` `-`, beginning with a letter or digit, and not in use yet. Without one
  it is `auto-<date>-<time>`.
- **The tree** shows which snapshot builds on which. Below the sixth level the
  names are not indented further, and the line begins with "…".
- **Pinned snapshots** are those in
  [`snapshot_pinned`](#snapshots-and-teardown), and the question before *Take
  snapshot* names them too. A pin without a snapshot is listed as "Pinned, but
  not there". After a change in `50-mine.yml`, reload the page; left
  open, it reads the inventory once a minute. *Take snapshot* always uses the
  current one. If the list is a template (`{{ … }}`), the page says that it
  can't read the pins; `take` still follows them.
- **Where the snapshot's playbook runs:** in the directory you started
  `agentbox-web` in, or the one `AGENTBOX_DIR` names. If the inventory there has
  no host for the VM, the button is off and the page says why; the rest works.
- **A snapshot goes on without the page** too, also after `Ctrl-C`;
  `agentbox-web`, started again with the same directory, shows it. Ansible's
  output is in `agentbox-web-snapshot.log` there, replaced by the next one. It
  can hold values of your inventory: if the directory is a Git repository, its
  `.gitignore` needs a line `agentbox-web-snapshot.log`; the one from
  `examples/` has it.
- **Going back to a snapshot** is a command to copy, not a button: it throws
  away everything since, in every project.
- ***Start* does not apply new memory or CPU values.** `provision` does
  ([Tuning the VM](#tuning-the-vm)).
- ***Install* fetches the package lists first,** so it can install more than
  the page showed. It does not reboot the VM.
- **No hard power-off.** If the guest has not shut down after two minutes, the
  page shows the command for it.
- **Nothing to deploy.** Nothing is installed on the VM. While the page is
  open, one SSH connection runs a small reader there, through `sudo`; it
  ends a minute after the page is closed or hidden, and with `Ctrl-C`. A
  VM that is off gets no connection.
- **The URL's token** is new at each start: after a restart, open the new
  URL. Whoever has it, on this machine, can read the page and use its buttons
  while the script runs.
- **The browser gets a one-time code,** not the token, because other accounts
  on this machine can see a browser's command line. The page exchanges the
  code for the token, once and within 30 seconds; if your browser took longer,
  open the printed URL. If the code is used twice, the token is dropped, and
  the terminal says to start again.
- **Which project was refused** cannot be told: Squid sees every session
  at the VM's one address.
- **Memory** leaves out the file cache, which the kernel takes back when a
  session needs the room.
- **Settings**, as environment variables: `AGENTBOX_HOST` and
  `AGENTBOX_USER` as for `agentbox-remote`; `AGENTBOX_VM`, the VM's name in
  VirtualBox (default `sandbox-vm`); `AGENTBOX_WEB_PORT` (default `8770`);
  `AGENTBOX_DIR`, your Ansible working directory (default: the current one).
  It shows one VM; for a second one, start it again with another port.
- **Not over the network:** it listens on `127.0.0.1` only, without TLS.
  Do not put a proxy in front of it.

Why it is built this way, and what was tested: [docs/design.md, "The dashboard"](docs/design.md#the-dashboard).

### Autonomous mode

```bash
agentbox --auto <project>                   # no permission prompts
agentbox --auto <project> -p '<task>'       # unattended: runs the task, then exits
```

`--auto` starts Claude Code with `--dangerously-skip-permissions`; further
arguments go to `claude`. Claude asks nothing, so the boundary is what the
VM enforces: the container, Squid, the limits and Claude Code's strict
sandbox. `--auto` sessions get no claude.ai connectors
(`agentbox_auto_claude_env`).

For unattended runs: put the task in single quotes; add `< /dev/null` to
skip the wait for stdin; add `--verbose --output-format stream-json` and
redirect to a file to see which tools Claude called.

`-p` prints nothing until Claude is done. A long silence need not be a
hang: an overloaded API answers `529 Overloaded`, and Claude Code retries
quietly for a while before it gives up.

### YOLO projects

A YOLO project is one where the agent is allowed to change its own
harness: its settings, the project's `.claude/`, hooks, mods and the status
line. Name the projects in `group_vars/agent_sandbox/50-mine.yml`:

```yaml
agentbox_yolo_projects:
  - playground
```

Then apply them:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

Every session in such a project starts in bypass mode, with
`--dangerously-skip-permissions`, interactive ones too, and says so as it
starts. A `claude` you start yourself, in `agentbox <project> bash`, is in
bypass mode too, from the managed settings:

```text
agentbox: YOLO project: bypass mode, the agent may change its own settings, hooks and mods; hooks run outside the inner sandbox with the login readable
```

Its managed settings, `/etc/agentbox/managed-settings-yolo.json`, differ
from the others:

- no deny on Claude's Edit tool for Claude Code's `settings.json` and the
  project's `.claude/`, so Claude can write its own settings,
  `CLAUDE.md`, skills, slash commands and subagents;
- no `allowManagedHooksOnly`, so hooks and mods load from the user's and
  the project's settings, the ones Claude writes included;
- `defaultMode` is `bypassPermissions`, not `default`.

The [status line](#a-status-line) from `agentbox_claude_status_line` is
in them too, and wins over one Claude sets. Without the variable, the one
Claude sets shows.

What stays is everything below the harness: the container, Squid, the
limits, the VM, and [Claude Code's own sandbox](#claude-codes-own-sandbox),
on and strict, for every command Claude runs. The deny rules that keep
Claude's Read and Edit tools off the login stay too.

**What it costs: a hook, a mod or a status line runs outside Claude Code's
sandbox.** Claude Code starts them itself, in the container, where they can
read the login and the project's repository tokens and reach every host
Squid allows. In a YOLO project Claude can write one and have it run with
no one asked. So a YOLO project holds what you would let any code read: a
login you can log out on claude.ai, and tokens with a narrow scope. An API
key with a spending limit is the better credential here.

Links: a YOLO project can be [linked](#agent-intercom) only to another YOLO
project. The role refuses a link between a YOLO project and a guarded one,
since through it a YOLO session could steer one whose harness is closed.

To make a project guarded again, take it off the list and run
`ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox`. What
Claude wrote stays: look through
`~agent/.agentbox/<project>/settings.json` and `/work/.claude/` before the
next session, which reads both, though without their hooks.

Claude Code in bypass mode writes to `.claude/` without asking, though
its documentation says it asks for protected directories; so does an
`--auto -p` run (Claude Code 2.1.336). A hook Claude writes runs at once,
in the same session. Commands Claude runs can write in `/work/.claude/` in
a YOLO project too; in a guarded one they find it read-only. What was
tested: [docs/design.md, "YOLO projects"](docs/design.md#yolo-projects).

### Unix sockets

The commands Claude runs cannot create Unix domain sockets: Claude Code's
sandbox refuses them, with `Operation not permitted`. A tool that needs one
fails, sometimes without a message, as headless LibreOffice does. Name the
projects whose commands may in `group_vars/agent_sandbox/50-mine.yml`. LibreOffice
also needs `/var/tmp` writable, which `agentbox_sandbox_allow_write` opens
for every project:

```yaml
agentbox_unix_socket_projects:
  - reports

agentbox_sandbox_allow_write:
  - "/home/{{ agentbox_image_user }}/.npm"
  - /var/tmp
```

Then apply them, and start the project's session again:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

A session in such a project says so as it starts:

```text
agentbox: Unix sockets: the commands Claude runs may create and reach them in this container
```

LibreOffice itself comes with [software for one project](#software-for-one-project).
Leave `/tmp` out of `agentbox_sandbox_allow_write`: it holds the sockets of
Claude Code's proxy.

**What it costs:** Claude Code's switch is all or nothing, so a command in
such a project reaches every socket in its container. One is the session's
own inbox: a command can send the session a message, and start a turn with
it when the session is idle. Claude is told that such a message comes from
another session and not from you, and the permissions, the sandbox and
Squid hold as before. In a [linked](#agent-intercom) session, a command also
reaches the broker's socket. A project not on the list cannot turn the
switch on itself, a [YOLO project](#yolo-projects) included. What was
tested: [docs/design.md, "Unix sockets"](docs/design.md#unix-sockets).

### Logging in

The first session in a project asks for the Claude login: open the URL it
prints in a browser and paste the code back. Then Claude Code asks whether
you trust the folder; its default answer is *No, exit*, so choose *Yes*. The login is kept per
project, so projects never see each other's login or transcripts.

Optional, an API key instead: create a Podman secret `anthropic_api_key` as
`agent`, and the launcher passes it on, as the environment variable
`ANTHROPIC_API_KEY`. Treat it as readable by every command Claude runs (see
[What it protects, and what not](#what-it-protects-and-what-not)): a key of
its own, with a spending limit.

```bash
read -rs t && printf %s "$t" | podman secret create anthropic_api_key - && unset t
```

### Getting a project in

Clone inside the session, over HTTPS through the proxy. Only allowlisted
hosts work, and there are no SSH keys in the sandbox. A private repository,
and a push to any repository, need a [repository token](#repository-tokens),
written to the VM before the session starts; the session's first lines
name it.

```bash
ansible-playbook tutner.agent_sandbox.git_token -e project=myproj   # on the controller, if it has a token
agentbox myproj bash
git clone https://github.com/<owner>/<repo>.git .      # inside, in /work
exit
agentbox myproj
```

With v0.9.0 the clone into `.` fails, "destination path '.' already
exists and is not an empty directory", because its launcher creates
`/work/.agentbox-tmp` first (issue #24, fixed in v0.9.1). With v0.9.0,
clone with that directory removed first, instead of the `bash` session
above:

```bash
agentbox myproj sh -c 'rmdir /work/.agentbox-tmp && git clone https://github.com/<owner>/<repo>.git .'
```

### Browsing the agent's files

The sandbox account has no SSH login, and needs none for a file browser.
Log in as the account Ansible uses and have SSH start the SFTP server as
`agent` through sudo: every file operation then has `agent`'s rights, and
what you create belongs to `agent:agent`. With
[sshfs](https://github.com/libfuse/sshfs) on the controller, mount a
project and open the mount in any file manager:

```bash
mkdir -p ~/mnt/myproj
sshfs sandbox-vm:/home/agent/projects/myproj ~/mnt/myproj \
  -o sftp_server="sudo -u agent /usr/lib/openssh/sftp-server" \
  -o reconnect,ServerAliveInterval=15
fusermount3 -u ~/mnt/myproj       # unmount, without root (FUSE's helper)
```

Without a mount, the command-line client does the same:

```bash
sftp -s "sudo -u agent /usr/lib/openssh/sftp-server" sandbox-vm:/home/agent/projects/myproj
```

`sandbox-vm` is the VM as `ssh` reaches it, as for
[`AGENTBOX_HOST`](#from-the-controller); with a `sandbox_user` other than
`agent`, change both the user and the path. A `-s` or `sftp_server` with
a `/` in it is run as a command instead of the `sftp` subsystem, in the
home directory of the account Ansible uses, which `agent` cannot read:
name the directory, as above, or `ls` fails. The file managers' own
`sftp://` addresses cannot name the server, so they reach only the
account Ansible uses.

- Changes under `~/projects/<project>` reach a running session at once:
  the directory is its `/work`. So do an application's temporary files,
  such as LibreOffice's `.~lock.<name>#`, which `git status` and the agent
  see while the file is open.
- Do not run git, or a build or test script, in the mount. The scripts
  are the agent's, and so is `/work/.git`: git runs programs its config
  names (`core.fsmonitor`, `core.sshCommand`, `gpg.ssh.program`) and its
  hooks, and on the controller they would run as you. If git refuses the
  mount as "dubious ownership", leave it so: do not add it to
  `safe.directory`. Review and sign in a clone of your own, from the
  remote.
- Mounting all of `/home/agent` also shows `~/.agentbox` (Claude Code's
  logins) and `~/.agentbox-tokens` (the
  [repository tokens](#repository-tokens)) on the controller; mount a
  project instead.
- Each start is a `sudo` entry in the VM's journal. It needs the account
  Ansible uses to run any command over SSH, which the VM gives it.

### Repository tokens

A token lets git in a session clone a private repository, and push to any
repository. A project gets its own tokens: one for a host, one for a
single repository, or both. Each has a lifetime:

- `session`: for the project's next session only. The launcher deletes it
  from the VM when that session ends. It is kept on tmpfs, so it never
  reaches the VM's disk or a snapshot, and a reboot clears it too.
- `permanent`: for every session of the project, until removed. Kept on
  the VM's disk, in `~agent/.agentbox-tokens/<project>/`, and so in every
  snapshot taken while it is there.

The project's [shell](#a-shell-beside-claude) gets both: a `permanent`
token always, a `session` token while the session holds it.

Either way, the token stays valid at GitHub or GitLab until it expires or
you revoke it there. Create it as narrow as the work allows: a GitHub
fine-grained token for the one repository, with *Contents* read, or read
and write to push, and an expiry; on GitLab, a project access token with
`read_repository`, or `write_repository` to push, and an expiry. Protect
the branches an agent must not push to on the remote; the sandbox does not
know about branches.

The tokens come from the controller's own git: the playbook asks
`git credential fill`, so whatever credential helper you use there
answers, whether it reads a password store, a keyring or `gh auth`. Your
inventory names where each token is, never the token:

```yaml
# host_vars/sandbox-vm.yml
agentbox_git_tokens:
  myproj:
    - url: https://github.com/<owner>/<repo>
      lifetime: session                 # or: permanent
      git_config:                       # optional: -c options for git credential fill,
        credential.<setting>: <value>   #   e.g. the one your helper picks the token by
```

`git credential fill` runs from `/`, so no repository's own settings
apply: a helper that picks the token by a per-repository setting gets it
from `git_config`. Check first that your helper answers, for example
`printf 'protocol=https\nhost=github.com\n\n' | git credential fill`,
from outside any repository; it prints the token, so not where others can
see it. The host must be on `egress_allowlist`; a self-hosted GitLab is
added there first.

If you keep your tokens in [`pass`](https://www.passwordstore.org/),
[git-credential-pass-agent](https://github.com/gernottutner-net/git-credential-pass-agent),
by the same author, is one helper that fits: with it registered for the
host, `git_config` names the entry, for example
`credential.passEntry: <entry>`. Any other helper that answers works as
well.

A token covers every repository on its host, unless its entry says
`scope: repository`: then it is for that one repository only, and wins
over the host's token there. A host has at most one host token, and any
number of repository tokens. That is how a submodule elsewhere on the same
host gets a token of its own, such as one from another owner:

```yaml
agentbox_git_tokens:
  myproj:
    - url: https://github.com/<owner>/<repo>          # every repository on github.com
      lifetime: session
    - url: https://github.com/<other-owner>/<submodule>
      lifetime: session
      scope: repository                               # this repository only
```

Write the project's tokens to the VM, a `session` token just before the
session it is for, and remove them again:

```bash
ansible-playbook tutner.agent_sandbox.git_token -e project=myproj
ansible-playbook tutner.agent_sandbox.git_token -e project=myproj -e git_token_action=remove
```

Writing replaces what the project had, and is also how a token is rotated.
A running session sees new `permanent` tokens at its next git command, if
the project had one when it started, since the launcher mounts their
directory; a new `session` token waits for the next session. `scope`
needs v0.10.0 or later: v0.9.1 refuses two entries for one host, with
"more than one token for one host".
The `sandbox` playbook never touches tokens. In the session, git finds
them on its own, through a credential helper in the image, so the token
never ends up in `.git/config` or a remote URL; the launcher names each
token's host, or host and repository, and its lifetime as the session
starts.

Do not count on Claude Code's sandbox either to keep the commands Claude
runs from writing `.git/config`, or to let them. In some release tests
`git push -u` recorded no upstream, though it said so and exited 0; in
others the upstream landed in `.git/config`. Why it differs is not known
([dev/release-tests.md](dev/release-tests.md#not-covered-yet)).
So `.git/config`, like the rest of `/work`, is what Claude may have
written. Set up git configuration you want in `agentbox <project> bash`.

A token is readable by every command Claude runs: git is one of them, and
has to read it. Claude's Read tool can read it too: a deny rule for the
tool would hide it from git as well. So the token's scope is what limits
a misled agent, not its secrecy: a token
that can push can push the project anywhere it reaches. Why, and what was
weighed, is in [docs/design.md, "Repository tokens"](docs/design.md#repository-tokens).

### Claude Code's own sandbox

Always on, in every session and both modes, set by managed settings that
the launcher mounts read-only. They rank above every other settings file,
so neither `/sandbox` nor a project's `.claude/settings*.json` can switch
it off or widen it. For the commands Claude runs:

- they run inside the sandbox without a prompt, and cannot be retried
  outside it;
- they write only in `/work`, temp directories and the paths in
  `agentbox_sandbox_allow_write`, never to Claude Code's settings or the
  project's `.claude/`;
- they cannot read the login;
- they reach only the hosts on `egress_allowlist`, the same list as Squid;
- they cannot create Unix sockets, except in a project listed for it
  ([Unix sockets](#unix-sockets)).

No hook or mod loads unless it comes from the managed settings, which
define none: not the user's, not a project's or a plugin's, and not a mod
Claude writes. Such a mod would otherwise turn on without asking in
`--auto` and in auto mode, and run outside the sandbox, where it can read
the login. The same goes for a status line: one in your or a project's
settings does not show, and nothing says why. The managed settings can
carry one: see [A status line](#a-status-line). In a
[YOLO project](#yolo-projects) all of this is open but the managed status
line, and only the sandbox itself and the deny rules on the login stay.

Deny rules keep Claude's Read and Edit tools off the login and the
settings. Commands you type yourself at Claude Code's `!` prompt are not
sandboxed.

To see that a command Claude runs really is inside the sandbox, have it run
something slow (`sleep 60`) and look from a second shell as `agent`. The
image has no `ps`; `podman top` reads the processes from outside:

```bash
podman top agentbox-<project> pid ppid args | cut -c1-80
```

PID 1 is `/run/podman-init`, `claude` its child, and the command runs below
a `bwrap --new-session …` pair. `[bwrap]` in brackets would be a zombie;
the launcher's `--init` reaps them.

### A status line

Claude Code's status line, the line under the prompt, is the output of a
command that Claude Code runs itself. The sandbox shows one only from the
managed settings, so it comes from your inventory, in
`group_vars/agent_sandbox/50-mine.yml`:

```yaml
agentbox_claude_status_line: >-   # the model's name, from the JSON on stdin
  grep -o '"display_name":"[^"]*"' | cut -d'"' -f4
```

The command gets the session's details as JSON on stdin: the model, the
directory, Claude Code's version, the cost and the context window, among
others. It runs in the session's container, as `dev`, in `/work`, and
**outside Claude Code's sandbox: it can read the login.** It shows in a
[YOLO project](#yolo-projects) too, over one Claude sets. So:

- Review the command, as you would a script you run with the login.
- Write the whole command into the variable. Never point it at a script
  in `/work` or in Claude Code's state directory: Claude can change both,
  and the next redraw would run its version, outside the sandbox.
- Nor run `git` in `/work` from it: git reads the repository's
  `.git/config`, which Claude can write, and runs commands named there,
  such as `core.fsmonitor`. A branch name can be read from `.git/HEAD`
  instead.
- The image has no `jq`. A program the command needs that the image
  lacks comes through `agentbox_apt_packages_extra` and a new tag
  ([Software in the image](#software-in-the-image)).

With `jq` in the image, the command can show how full the context is:

```yaml
agentbox_claude_status_line: |-   # model and context, needs jq
  jq -r '.context_window as $c
    | ($c.current_usage // {}) as $u
    | (($u.input_tokens // 0) + ($u.cache_creation_input_tokens // 0)
       + ($u.cache_read_input_tokens // 0)) as $used
    | "\(.model.display_name // "?")  ctx: \($c.used_percentage // "--")%"
      + if ($c.context_window_size // 0) > 0
        then " (\($used * 100 / $c.context_window_size | floor)%"
          + " of the full window)"
        else "" end'
```

It shows, for example, `Opus 5.5  ctx: 12% (4% of the full window)`. The
two numbers differ on purpose. Since Claude Code 2.1.336,
`used_percentage` counts against the auto-compact window, 400k tokens by
default on models with a 1M window, while `context_window_size` is still
the full window. Compaction starts before the first number reaches 100%:
Claude Code's documentation puts it at about 367k tokens. Both count input tokens only, the cached ones
included.

Apply it with:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

A session started after that shows it; one already running keeps what
it started with. Empty, the default, there is no status line. `agentbox_claude_status_line` needs
v0.12.0 or later; an earlier release ignores it.

### The managed CLAUDE.md

Without being told, a session's agent finds out that it runs in a sandbox
from what fails: a host Squid refuses, a write outside `/work`, a push
that gets a 401. It may then try to work around the failure instead of
saying what it needs. So every session gets a managed `CLAUDE.md`: the
role renders it to `/etc/agentbox/CLAUDE.md`, owned by root, and the
launcher mounts it read-only at `/etc/claude-code/CLAUDE.md`, the path
Claude Code's documentation gives for a managed `CLAUDE.md`. It says, in
short: no root, only `/work` and Claude Code's state directory last, a
refused write or host is reported and not worked around, tokens come from
outside and are taken only from git's credential helper, for git or the
forge's API, never printed, and a failed git authentication is reported
and the agent stops. The text is in
`roles/agentbox/templates/CLAUDE.md.j2`. In a session, `/memory` lists
it; opening it from there fails, because it is read-only and the image
has no editor.

Lines of your own go at the end, in `group_vars/agent_sandbox/50-mine.yml`:

```yaml
agentbox_claude_md_extra: |
  - Write commit messages in English.
  - Ask before every push.
```

**It is guidance, not a control.** An agent can ignore it, and nothing in
the sandbox rests on it: the container, Claude Code's own sandbox, the
deny rules and Squid stay the boundary. What it buys is fewer workarounds,
and fewer tokens read by accident, from an agent that follows it. It is in
every session's context, so keep extra lines short.

Apply it with:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

A running session keeps the file it started with, even when it reads it
again: the playbook replaces the file, and the session's mount still
shows the old one. Start the session
again. The file needs v0.13.0 or later.

### Agent Intercom

Sessions that talk to each other. Off by default. With links in your
inventory, Claude in one session can talk to Claude in another, with nobody
typing:

```yaml
agentbox_peer_links:
  - { from: alpha, to: beta }
  - { from: beta, to: alpha }
```

Apply them with:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

Then start both sessions, each in a terminal of its own, leaving them
open:

```bash
agentbox alpha
agentbox beta
```

Each prints that it is linked:

```text
agentbox: linked session: sends to beta, telemetry on, confirm the channel dialog
```

Without that line the session is not linked: run `sandbox` after every
change to the links; the inventory alone changes nothing on the VM. Then
Claude Code asks you to confirm a warning about development channels, at
every start: choose "I am using
this for local development". Then tell one session what you want, for
example to ask the session in `beta` something. It gets a tool `send`, and
the other wakes up by itself.

**Read this before you link two projects:**

- **A link means the two projects trust each other.** If one session is
  misled by something it read, it can steer the other, which holds that
  project's files and repository tokens. Nothing can filter that.
- **Telemetry is on in a linked session,** because Claude Code's channels
  do not work without it. Squid still denies the telemetry host it was
  seen trying; what goes to `api.anthropic.com` cannot be told.
- **Channels are a research preview,** so an update of Claude Code may
  break this. It was tested with Claude Code 2.1.336, the version in the
  example policy.
- **A project's own `.mcp.json` is off** in a linked session.

Worth knowing:

- Only plain `agentbox <project>` on a terminal is linked. `--auto`, `-p`
  and other commands are not.
- Sessions do not simply obey each other: a message is marked as not from
  the user, and one may decline work its own user did not ask for. Tell
  each session at its own prompt that it will work with the other.
- `agentbox_peer_budget` (40) limits the messages between two projects.
  When it is used up, both sessions are told, and nothing more gets through
  until you start one of them again. A message to a closed session is
  refused.
- Changing links restarts the broker, so linked sessions have to be started
  again.
- Everything sent is in the journal, as `ansible` on the VM:
  `sudo journalctl -u agentbox-peer`.

Remove the links and run
`ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox` again,
and everything is gone.
[docs/design.md](docs/design.md#agent-intercom) has how
it works, what it costs, and what was tested.

## Egress

Everything `agent` sends goes through Squid, which allows only the hosts in
`egress_allowlist`. A direct connection past Squid is dropped by nftables,
and no DNS resolver is reachable. See what was refused:

```bash
sudo grep TCP_DENIED /var/log/squid/access.log | tail -20
```

To allow a host, first decide whether it should be reachable at all: every
entry is also a way out for data. Add it to `egress_allowlist` in
`group_vars/agent_sandbox/50-mine.yml`, which needs the example's hosts too
([Your own values in a file of their
own](#your-own-values-in-a-file-of-their-own)), prefer the exact host over
a leading dot, and apply it from your working directory:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags egress,agentbox
```

Both tags, because Squid and Claude Code's sandbox each get the list.

`DISABLE_TELEMETRY=1` and `DISABLE_ERROR_REPORTING=1` in the example policy
keep Claude Code from trying its telemetry and error-reporting hosts, which
are not on the allowlist. `downloads.claude.ai` stays denied: Claude Code falls
back to cloning its plugin marketplace from GitHub, and updates come only
from an image rebuild.

## Updating Claude Code

The image holds a pinned Claude Code and never updates itself. Change both
values in `group_vars/agent_sandbox/50-mine.yml`:

```yaml
sandbox_image_tag: "0.10.0-cc2.x.y"         # a new tag, never reuse one
agentbox_claude_code_version: "2.x.y"
```

Then apply them from your working directory:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

The new image is built beside the old one, and the next session started
with `agentbox` runs it. A VM has one image for all its projects, so
every project gets the new Claude Code; a session already running keeps
the old one until it ends. The run updates every VM in the group
`agent_sandbox` whose values come from `group_vars`; add `--limit <vm>`
to try one VM first.

The role refuses to rebuild an existing tag from a changed recipe, so a
forgotten tag bump fails loudly. Going back: set both values back; the old
image is still there.

The role only checks whether a tag is new; it never compares tags by
order, so the tag is a name, not a version the role reads. A tag that
starts with the collection's default tag and adds `-cc` and the Claude
Code version is recommended:

- `podman images`, run as `agent`, shows which Claude Code each old image
  holds, which is what you look for when going back.
- It cannot be confused with a later default of the collection, which
  names its own tags `X.Y.Z`.
- After a collection upgrade that changes the image, move the prefix
  along, as in `0.10.0-cc2.x.y`.
- Use `-`, not semver's `+`: image tags do not allow `+`.

A [diagram](docs/images/claude-code-image.svg) shows how Claude Code gets
into the image and into a session, and how an update replaces it.

## Software in the image

The image is `debian:trixie-slim` with `ca-certificates`, `curl`, `git`,
`ripgrep`, `bubblewrap` and `socat`, Node.js with npm, and Claude Code.
Two more come in as dependencies: Python 3, which NodeSource's Node.js
needs, without pip or `venv`; and Perl, which git needs. Nothing else: no
compiler, no `make`, no `jq`, no `less`, no `ps`. A session cannot add any
of it. It runs as `dev`, without root, so `apt-get install` and
`npm install -g` fail. Inside `/work`, a project's own `npm install` works,
as long as its registry is on the allowlist.

What your projects need from Debian goes into the image, through
`agentbox_apt_packages_extra` in `group_vars/agent_sandbox/50-mine.yml`. It adds to
the image's own packages and leaves them as they are; one listed in both is
installed once. A changed list is a changed recipe, so the tag needs bumping
too:

```yaml
sandbox_image_tag: "0.10.0-cc2.1.336-py"   # a new tag, never reuse one
agentbox_apt_packages_extra:
  - python3-venv    # venv and, inside one, pip
  - jq
```

Without the list, or with it empty, the image is built from the same recipe
as before, so the tag stays. `agentbox_apt_packages_extra` needs v0.11.0 or
later; an earlier release ignores it.

Apply it as in [Updating Claude Code](#updating-claude-code):

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

The packages come from Debian, through Squid, so `.debian.org` has to
stay on the allowlist. Every VM in the group gets the same image, and so
does every project on it: whatever is in the image is available to every
session.

### Packages from contrib

The image's Debian sources name `main` only, so a package from Debian's
`contrib` is not found: apt says "Unable to locate package". `contrib`
holds free software that needs something outside Debian, such as
`fonts-ibm-plex` in trixie. `agentbox_apt_components` adds it, for
trixie, trixie-updates and trixie-security; it needs v0.16.0 or later. A
changed list is a changed recipe, so the tag needs bumping too:

```yaml
sandbox_image_tag: "0.10.0-cc2.1.336-contrib"   # a new tag, never reuse one
agentbox_apt_components: [main, contrib]
agentbox_apt_packages_extra:
  - fonts-ibm-plex
```

- **Only `main` and `contrib`.** The run refuses anything else, and a list
  without `main`, before a build. `[main]`, the default, renders the
  Containerfile as before, so the tag stays.
- **For one project.** `apt_components` in a project's entry of
  `agentbox_project_packages`, with the same values, adds `contrib` to
  that project's image only, so the session image and the other projects
  keep `main`. A changed entry is a changed recipe for that project:

  ```yaml
  agentbox_project_packages:
    myproj:
      tag: "2"                          # bumped for the new recipe
      apt_components: [main, contrib]
      apt_packages:
        - fonts-ibm-plex
  ```

  A project image is built `FROM` the session image, so `contrib` set for
  the session image is in every project's image already; a project's
  `[main]` does not take it out.
- **Every session.** With `agentbox_apt_components`, the sources are the
  session image's, so every project's sessions run with them. A session cannot use them: it runs as `dev`,
  without root, and cannot run apt. What the image holds is still only
  what the package lists name.
- **Installers.** Some `contrib` packages download what they install while
  apt installs them, from hosts outside Debian. The build goes through
  Squid like every other, with the sessions' allowlist, so Squid refuses
  a host that is not on it. `ttf-mscorefonts-installer` then fails its
  install step ("The fonts are NOT installed"), and with it the build and
  the run; no image is tagged. Putting the host on the allowlist would
  open it to every session too. An installer that went on after a refused
  download would leave its package installed without what it fetches:
  the role checks that the package is installed, not its files.
- **Debian's next release.** A package can move from `contrib` to `main`
  between releases: `fonts-ibm-plex` is in `main` in forky. When
  `agentbox_base_image` moves on, check whether your packages still need
  `contrib`; taking it out is a changed recipe too.

### Which image, and what a package adds

The launcher names the image a session starts with in its first lines;
`podman images`, run as `agent`, lists every image in storage, old tags
included:

```bash
grep -m1 '^# Runs' /usr/local/bin/agentbox
podman images --format '{{.Repository}}:{{.Tag}}' | grep agentbox
```

What packages would add to that image shows in a container of the image,
run as `agent`, as root inside it, and removed when the command ends:

```bash
podman run --rm --user root localhost/agentbox:<tag> sh -c \
  'apt-get update -qq && apt-get install --no-install-recommends --assume-no <package> ...'
```

apt lists what it would install, leaving out what the image has already,
and ends with "After this operation, … of additional disk space will be
used". `--no-install-recommends` is how the role installs them. On a
session image of `v0.12.0`, `build-essential` came to 48 new packages and
285 MB; `tree`, with no new dependency, to 132 kB. When apt needs nothing
beyond the packages named, it asks nothing, so `--assume-no` does not
stop it, and it installs them, into that container only: `--rm` throws
it away, and the image, the VM and every session stay as they were. A
session cannot do this, since it runs as `dev`, without root.

### Software for one project

What only one project needs goes into an image of that project's own,
through `agentbox_project_packages`. Each project listed there gets
`localhost/agentbox-<project>:<sandbox_image_tag>-<tag>`, built `FROM`
the session image with its packages on top, and its sessions and its
shell (`agentbox --shell`, the `shell` window of `--tmux`) run that image.
Every other project keeps the session image. It needs v0.16.0 or later:

```yaml
agentbox_project_packages:
  myproj:
    tag: "1"            # bump when the list changes
    apt_packages:
      - build-essential
      - python3-venv
      - name: texlive-latex-base   # with its Recommends
        recommends: true
```

- **The tag.** A changed list is a changed recipe: bump that project's
  `tag`, as for `sandbox_image_tag`, or the run fails and says so. A new
  `sandbox_image_tag` changes the first part of every project image's
  tag, so each one is built again on the new session image without a
  change to its own `tag`.
- **The name.** The project's name becomes part of the image's name, which
  allows less than a project name does: only `a-z` and `0-9`, with `.`,
  `_` or `-` only between them, never two in a row. `rh1-arge`, `web.v2`
  and `my_app` pass; `MyProj`, `-app`, `app-`, `my--app` and `a._b` are
  refused.
- **Debian packages only**, as for `agentbox_apt_packages_extra`; what is
  in that list is in every project image too. From `main`, and from
  `contrib` with `apt_components: [main, contrib]` in the project's entry
  ([Packages from contrib](#packages-from-contrib)).
- **Recommends, per package.** apt installs with
  `--no-install-recommends`, as for the session image, so a package comes
  without what it only recommends. An entry with a `name` and
  `recommends: true` installs that package's Recommends too: more
  software, and a larger layer. apt applies the option to a whole call,
  so those packages get a second `apt-get install` of their own, which
  brings the Recommends of the packages it names, not of those in the
  first. A package listed both ways is refused. Changing an entry
  changes the recipe, so it needs a new `tag`, as a changed list does.
- **Size.** Podman keeps the session image's layers once; a project image
  adds only the layer with its own packages. `tree`, and `procps` with
  its Recommends `psmisc` and `linux-sysctl-defaults`, took 2.5 MB on a
  session image of 870 MB; `libreoffice-calc-nogui` and `python3-uno`
  took about 790 MB.
- **The editor** keeps its own image: the packages are not in it.
- **A project taken out of the list** runs the session image again from
  its next session; its image stays in storage, like every old tag.
- **Which image, and what a package adds.** The launcher names the
  image of each project that has one; `podman images` and the measuring
  in [Which image, and what a package adds](#which-image-and-what-a-package-adds)
  work for a project image too, with its name in place of the session
  image's:

  ```bash
  grep 'agentbox-<project>:' /usr/local/bin/agentbox
  podman run --rm --user root localhost/agentbox-<project>:<sandbox_image_tag>-<tag> sh -c \
    'apt-get update -qq && apt-get install --no-install-recommends --assume-no <package> ...'
  ```

  That shows what the packages add to the project's current image. What
  the next image adds over the session image shows with the session image
  and the project's whole list; entries with `recommends: true` need a
  second call without `--no-install-recommends`, as the role makes.

The launcher says so at the start when a project runs an image of its
own. Apply it as above:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

Tested in the release test of v0.16.0
([dev/release-test-runs.md](dev/release-test-runs.md#software-per-project-and-packages-from-contrib)).

## What it protects, and what not

It keeps a session away from the controller's SSH keys, from other
projects and their logins, and from the account Ansible uses; an escape
from the container lands in a sudo-less account. It does not:

- **stop a kernel exploit.** The container runs on the VM's kernel; the VM
  is the boundary, and only as good as VirtualBox's security fixes, whose
  future is in doubt (issue #49).
- **keep the login unreadable to an escape.** The Claude login is
  long-lived, good for the whole account, and kept in plain files under
  `~/.agentbox/<project>`. After a suspect session: log the sandbox's
  sessions out on claude.ai, delete the project's state directory, and
  restore the VM's snapshot.
- **keep the session's environment from the commands Claude runs.** Every
  command inherits it: whatever is in `agentbox_claude_env` or
  `agentbox_auto_claude_env`, and the API key if there is one, is a
  `printenv` away. Command lines are readable too, through the container's
  `/proc`, Claude's prompt among them. What commands cannot read is another
  process's environment, nor the login, which Claude Code's sandbox denies
  them as a file. So a credential never goes into the environment or onto a
  command line.
- **sandbox the [status line](#a-status-line).** Claude Code runs it
  itself, outside its sandbox, where it can read the login: what it runs
  is on whoever sets it.
- **keep a [YOLO project](#yolo-projects)'s agent from its login.** Its
  hooks, mods and status line run outside Claude Code's sandbox, and Claude
  writes them itself.
- **keep a repository token from commands.** git is a command, so every
  command Claude runs can read the project's token; its scope is the
  limit ([Repository tokens](#repository-tokens)).
- **keep two linked projects apart.** That is what
  [a link](#agent-intercom) gives up: a misled session
  can steer the one it is linked to.
- **keep the browser behind Squid.** The [editor](#the-editor)'s server
  runs in the sandbox; the browser on the controller that shows it does
  not, and talks to Microsoft's hosts directly.
- **forget what a session handled.** Claude Code's temp directory, with
  long tool output and pasted content, is kept in
  `~/projects/<project>/.agentbox-tmp`, so it is on the VM's disk, in
  its snapshots, and readable by the project's editor
  ([The launcher](#the-launcher)).
- **prevent leaks to allowed hosts.** The allowlist says which
  organisations the agent may talk to, not what it may say: a gist on
  github.com is as reachable as the rest of github.com.

Why each layer is built the way it is, the findings behind it, and the
decisions it rests on are in [docs/design.md](docs/design.md). What is
tested before a release is in [dev/release-tests.md](dev/release-tests.md),
and what the runs found in
[dev/release-test-runs.md](dev/release-test-runs.md).

## Open questions

Not yet tested, and not claimed:

1. **Heavier work in two concurrent sessions.** Two sessions doing a clone
   and `npm install` fit with room to spare; builds and test suites were
   not measured.
2. **`ANTHROPIC_API_KEY` withheld by name.** The environment was tested with a
   variable of another name; whether Claude Code keeps its API key variable
   from its commands is not known. Assume it does not.
3. **Editors under load.** One editor with a project open used about
   350 MB; two projects with editors, language servers and builds were not
   measured.
4. **Linked sessions with logins other than Pro.** Team, Enterprise and
   API-key logins probably need `channelsEnabled: true` in the managed
   settings for channels, which the collection does not set. Only a Pro
   login was tested.

## Verifying a release

Release tags are annotated and signed with an SSH key, from `v0.7.1`
on; `v0.1.0` to `v0.7.0` are unsigned. To verify one, in a
clone of the repository:

```bash
git config gpg.ssh.allowedSignersFile allowed_signers
git verify-tag vX.Y.Z
```

A file in the repository cannot vouch for itself: before trusting the
result, compare the key in `allowed_signers` with the signing key GitHub
lists for the maintainer at
https://api.github.com/users/gtutner/ssh_signing_keys.

`ansible-galaxy collection install` does not check the signature; verify
the tag in a clone, then install that tag. How releases are made, and the
maintainer's key setup, are in [dev/releasing.md](dev/releasing.md).

## Licence

Copyright (C) 2026 Gernot Tutner

This collection is free software: you can redistribute it and/or modify it
under the terms of the GNU General Public License as published by the Free
Software Foundation, either version 3 of the License, or (at your option) any
later version. It is distributed without any warranty; see
[LICENSE](LICENSE) for the terms.

The releases up to `v0.26.0` are under the MIT licence, and stay so.

One part is not under the GPL: the font in
[`examples/agentbox-web`](examples/agentbox-web), IBM Plex Mono, copyright
2017 IBM Corp., is under the SIL Open Font License 1.1, whose text is in
that file.
