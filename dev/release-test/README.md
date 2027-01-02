# Scripts for the release tests

They run most of [dev/release-tests.md](../release-tests.md) on a VirtualBox
host: they create VMs named `rt-vm` and `rt-vm2`, test on them and destroy
them. That document says what has to be true; the scripts print it, and a
person reads it. A line that starts with `FAIL` is a finding, but not every
result is judged: some lines only say what is wanted.

---

## Contents

- [Before the first run](#before-the-first-run)
- [A run](#a-run)
- [What to run when](#what-to-run-when)
- [The dashboard's page without a VM](#the-dashboards-page-without-a-vm)
- [What they do not cover](#what-they-do-not-cover)

---

## Before the first run

The host needs what the [README](../../README.md#configure) says, room for a VM
of 4 GB, Python 3, and for the dashboard Chromium and Node 22 or newer.
What differs per release and per machine is in a file git does not see:

```bash
mkdir -p local
cp dev/release-test/example.conf local/release-test.conf
echo /local/ >> .git/info/exclude
```

Fill it in; its comments say what each value is. Step 5 needs a private
repository of your own kept for tests, and the variable
[`agentbox_git_tokens`](../../README.md#repository-tokens) for it in a file.

## A run

`S` is a new directory for everything a run writes, logs included. Each
script reads the settings again, so set `NEW` and `OLD` once, before `pre.sh`:

```bash
export S=$(mktemp -d)
bash dev/release-test/pre.sh
bash dev/release-test/steps1-4.sh
```

`pre.sh` makes the key `~/.ssh/id_ed25519_rt-vm` if there is none. It stays
after the run: delete it and its `.pub` by hand.

Two steps need a person. Before `step5-session.sh`, someone has to be ready for
the credential helper's passphrase window; `touch "$S/ready"` says so. Before
`step5-claude.sh`, log in to Claude with the command in `$S/login.txt`.

## What to run when

In this order, on one `rt-vm`:

| Script | What it does | When |
|---|---|---|
| `pre.sh` | installs the commit and the old release apart; the checks without a VM; the working directories `$S/run` and `$S/up` | always |
| `steps1-4.sh` | creates `rt-vm` | always |
| `provision.sh` | the image is fetched only for a new VM, with `rt-vm2` | the role `virtualbox_vm` changes |
| `updates.sh`, `updates-held.sh` | the VM's updates; a package held back. `updates.sh battery` on a laptop that is unplugged | the role `vm_updates` changes |
| `refuse.sh` | refused inventories | `check_inventory.yml` changes |
| `address.sh`, `address-off.sh` | refused addresses, with `rt-vm2`; `agentbox-remote` | `init`, `provision` or `agentbox-remote` changes |
| `dashboard-setup.sh`, `dashboard.sh keep`, `dashboard-off.sh` | the page against the VM, and with the VM off | `agentbox-web`, or what it reads, changes |
| `dashboard-control.sh` | "Manage & Control", after those; restarts the VM, and needs it without snapshots | the same |
| `dashboard-open.sh running`, then `closed` | the page in the desktop's browser; someone looks at it | the same |
| `snapshots.sh` | what `snapshot` keeps, merges away and refuses; deletes the VM's snapshots, turns it off and on | `playbooks/snapshot.yml`, or `tasks/snapshot.yml` in the role `virtualbox_vm`, changes |
| `step5-session.sh`, `step5-cut.sh`, `step5-claude.sh` | repository tokens | always |
| `disk.sh` | the VM's disk; then `DISK=1` for `steps6-9.sh` | the role `virtualbox_vm` changes |
| `loopback.sh` | the guest does not reach the host's `127.0.0.1`; turns the VM off and on | the role `virtualbox_vm` changes |
| `steps6-9.sh` | snapshots, `sandbox` after them, `destroy` | always |

Then the upgrade, on a second new `rt-vm`, when a role, `agentbox-update` or
`update_check` changes: `upgrade.sh a` creates it with the old release, and
`upgrade.sh b` updates it and destroys it. Between the two, `$S/try` runs the
update by hand, and `upgrade-undo.sh` takes that back; without a try, `b` can
follow `a` directly, and after one that was not taken back it stops. The old
release has to be `v0.21.0` or later, the first with `agentbox-update`.

`destroy.sh run` or `destroy.sh up` destroys an `rt-vm` that a failed step left.

`config.sh` and `drive.py` belong to the scripts, and those in `vm/` run on
`rt-vm`.

## The dashboard's page without a VM

After every change to the page of `agentbox-web`; `dev/tests/test-agentbox-web.py`
checks only its script's syntax:

```bash
S=$(mktemp -d) bash dev/release-test/dashboard-ui.sh
```

It ends with `failures: 0`. The data is made up, and the pictures in `$S/shots`
are the source of the two in the README.

## What they do not cover

The checks of the launcher, the editor, the managed `CLAUDE.md`, YOLO projects,
Unix sockets, packages and the known unknowns in
[dev/release-tests.md, "The steps"](../release-tests.md#the-steps) have no script.
