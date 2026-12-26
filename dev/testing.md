# Trying an unreleased change

How to run a change that is not released yet on a VM that is already
deployed: the working tree installed apart from the released collection,
the playbook run against it, and the way back. This is for trying a change
before it is committed or released. It does not replace the release tests
in [docs/release-tests.md](../docs/release-tests.md), which run on a new VM.

---

## Contents

- [Install the working tree apart](#install-the-working-tree-apart)
- [Unfinished features on branches](#unfinished-features-on-branches)
  - [Two features on one VM](#two-features-on-one-vm)
- [Run it](#run-it)
- [Going back](#going-back)
- [Caveats](#caveats)
  - [The version stamp](#the-version-stamp)
  - [Image changes](#image-changes)
  - [Snapshots on a VM in use](#snapshots-on-a-vm-in-use)

---

## Install the working tree apart

Install from the repository directory, not from a Git URL: an install from
a directory builds the collection from the files as they are, uncommitted
changes included, while `git+file://…` takes only what is committed. Put
it in a directory of its own, so that the released collection under
`~/.ansible/collections` stays as it is:

```bash
repo=/path/to/ansible-agent-sandbox
try=/tmp/agent-sandbox-try
ansible-galaxy collection install "$repo" -p "$try" --force
```

`--force` replaces what an earlier try left there. Run it again after each
change in the working tree.

## Unfinished features on branches

A try from the working tree takes whatever the working tree holds at that
moment, and is lost with `/tmp` at the next reboot. Once a feature is
committed, install the try from a branch instead: it builds what the
branch holds, at any time, whatever the working tree holds:

```bash
repo=/path/to/ansible-agent-sandbox
try=/tmp/agent-sandbox-try
ansible-galaxy collection install "git+file://$repo,<branch>" -p "$try" --force
```

- **Each unfinished feature on a branch of its own.** `main` holds
  finished work only, so that a release can be cut from it once
  [the checks it owes](../docs/release-tests.md#to-test-before-the-next-release)
  have run; a feature is merged into `main` once its tests have run. Small
  fixes and docs go to `main` directly.
- **Each feature branch has an issue, labelled `branch`, and a line in
  [branches.md](branches.md)**, which says where it stands.
- **Two unfinished features on one VM:** a scratch merge of both,
  installed from a worktree of its own
  ([Two features on one VM](#two-features-on-one-vm)).
- **While a VM runs a try, every `sandbox` run on it goes through the
  try.** A run with the released collection puts the released roles back,
  and the feature is gone from the VM without a word. Keep a note of which
  branch each VM runs ([The version stamp](#the-version-stamp)).

### Two features on one VM

Each branch alone drops the other's feature, so a VM that runs two
unfinished features runs a merge of both. The merge needs no branch and
no commit: it is made in a worktree of its own, in the clone's `tmp/`,
which `.gitignore` keeps out of the repository. The try goes beside it,
in `tmp/` as well, where it lasts across reboots, unlike `/tmp`:

```bash
repo=/path/to/ansible-agent-sandbox
merge=$repo/tmp/agent-sandbox-merge
try=$repo/tmp/agent-sandbox-try
git -C "$repo" worktree add --detach "$merge" <first-branch>
git -C "$merge" merge --no-commit <second-branch>
git -C "$merge" status --short
```

- **Conflicts:** resolve those in `roles/`, `playbooks/` and `meta/` by
  hand, so that both features are kept; `git -C "$merge" status --short`
  shows them as `UU`. Conflicts in `CHANGES.md` and the docs may stay as
  they are: they do not matter for a run.
- **Install from the worktree**, which builds the files as they are,
  the resolved conflicts included, then run as in [Run it](#run-it) with
  `try` as above:

  ```bash
  ansible-galaxy collection install "$merge" -p "$try" --force
  ```

- **A new commit on either branch** reaches the VM only through a new
  merge: remove the worktree, make it again, resolve the same conflicts,
  install, and run `sandbox`.
- **Done**, when neither feature is tried any more, or both are on
  `main`: remove the worktree. Keep the try while the VM runs it.

  ```bash
  git -C "$repo" worktree remove --force "$merge"
  ```

## Run it

From your working directory, the one with your `ansible.cfg` and
inventory, with `ANSIBLE_COLLECTIONS_PATH` naming the directory above.
Limit the run to the roles the change touches:

```bash
try=/tmp/agent-sandbox-try
ANSIBLE_COLLECTIONS_PATH="$try" ansible-playbook tutner.agent_sandbox.sandbox --check --diff --tags agentbox
ANSIBLE_COLLECTIONS_PATH="$try" ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

The variable applies to that one command only. Without it, the next
`ansible-playbook` runs the released collection again.

A session that is running keeps what it started with: the launcher and
the managed settings it was started with. Start the session again to try
the change in it.

## Going back

Run the same playbook with the released collection, without
`ANSIBLE_COLLECTIONS_PATH`:

```bash
ansible-playbook tutner.agent_sandbox.sandbox --check --diff --tags agentbox
ansible-playbook tutner.agent_sandbox.sandbox --tags agentbox
```

The released roles write the files they own as the release has them.
What they do not own stays: a file the trial added that no released role
knows of, and anything a session wrote in a project or in its state
directory. The `--check --diff` run shows what the released roles change;
look for what the trial added beyond it by hand.

## Caveats

### The version stamp

Each `sandbox` run records the collection's version for the roles it ran,
in `/etc/agent-sandbox/deployed.json`. From a working tree that is the
version in `galaxy.yml`, the last release's, so the VM claims a release it
does not run, and `update_check` reports nothing to do. After a try,
remember that the VM is on it until you go back. A stamp that shows a run
from an unreleased tree is open
([docs/design.md, "Decisions"](../docs/design.md#decisions) 23).

### Image changes

The role refuses to rebuild an existing tag from a changed Containerfile.
An image built from the working tree under the next release's tag would
then block that release's own build on the VM. Try an image change under
a tag of its own, such as the current tag with `-try1` appended, set as
`sandbox_image_tag` for the try, and set the tag back when you go back.
The tried image stays in the sandbox user's storage until it is removed
by hand.

### Snapshots on a VM in use

A snapshot is the cleanest way back, but by default `snapshot` take shuts
the guest down first and starts it again
([docs/virtualbox.md, "No saved RAM state"](../docs/virtualbox.md#no-saved-ram-state)),
which ends every session on it. `snapshot_poweroff: false` takes it live
instead, with the guest's RAM saved beside it. On a VM with sessions you
want to keep, the way back is the run above, or a live snapshot. A
snapshot with the shutdown suits a VM kept for tests.
