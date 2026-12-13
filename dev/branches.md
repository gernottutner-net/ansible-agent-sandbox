# Feature branches

Which unfinished features are on branches, and where each one stands. One
line per branch; the details, what is left before the merge and the
findings from tries, are in the branch's issue. How a branch is tried on a
VM is in [testing.md](testing.md#unfinished-features-on-branches).

---

## Contents

- [The branches](#the-branches)
- [How the table is kept](#how-the-table-is-kept)

---

## The branches

| Branch          | Feature                                         | Issue | Status |
|-----------------|-------------------------------------------------|-------|--------|
| `project-software` | Software per project: an image per project with its own Debian packages | #43 | in work |
| `apt-contrib` | Packages from contrib: Debian's `contrib` component for the images | #45 | in work |

Status, one word:

- **in work**: being built, not tried yet.
- **trial**: installed on a VM and tried there.
- **ready**: its tests have run, waiting for the merge into `main`.

---

## How the table is kept

- **Edited on `main` only.** A feature branch never touches this file, so
  it never conflicts in a merge. A branch may carry an older copy; the one
  on `main` counts.
- **A new feature branch** gets an issue of type Feature with the label
  `branch`, and a line here. The issue names the branch, links the design
  section on the branch, and lists what is left before the merge. The
  label stays when the issue closes; the open issues with it are the
  branches in work.
- **A merged branch** loses its line on `main` once it is merged;
  CHANGES.md records the feature from then on.
- **Scratch merges** of features, made only to try them together
  ([testing.md](testing.md#two-features-on-one-vm)), are not listed.
