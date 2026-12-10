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
| `yolo-projects` | YOLO projects: an agent that may change its own harness | #38 | trial |
| `claude-md`     | Managed `CLAUDE.md`: the agent told where it runs | #33 | trial |
| `tmux-shell`    | `agentbox --shell`, the shell window of `--tmux` | #39 | trial |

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
- **Throwaway branches** that merge features only to try them together
  are not listed.
