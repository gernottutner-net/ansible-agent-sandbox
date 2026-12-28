# Linting

How the collection's YAML is checked with `yamllint` and `ansible-lint`,
what their configs leave out and why, and how to install them. Both pass
on `main`; a release needs them to pass, see
[dev/release-tests.md](release-tests.md#before).

---

## Contents

- [Running them](#running-them)
- [What they check](#what-they-check)
- [The configs](#the-configs)
  - [Line length](#line-length)
  - [Skipped rules](#skipped-rules)
- [Installing them](#installing-them)
- [The peer broker](#the-peer-broker)
- [The update script](#the-update-script)
- [The init playbook](#the-init-playbook)
- [The dashboard](#the-dashboard)
- [The diagrams](#the-diagrams)
- [Links and tables of contents](#links-and-tables-of-contents)

---

## Running them

From the repository root:

```bash
ansible-lint
yamllint roles playbooks examples meta galaxy.yml
```

Both must end without findings: ansible-lint with `Passed: 0 failure(s),
0 warning(s)` and `Profile 'production' was required, and it passed`,
yamllint with no output and exit code 0.

ansible-lint installs the collection from the working tree into
`.ansible/` in the repository, which `.gitignore` leaves out, and keeps
its cache there. If the collection is also installed under
`~/.ansible/collections`, it warns that another version of
`tutner.agent_sandbox` was found. That does not change the result: it
lints the files in the working tree.

## What they check

- **yamllint:** YAML as YAML: syntax, indentation, line length, truthy
  values, octal values, braces, comments. It knows nothing about Ansible.
- **ansible-lint:** playbooks, roles, `galaxy.yml` and `meta/runtime.yml`
  against Ansible's rules, at the strictest profile, `production`:
  modules by their full name, `changed_when` on commands, `become_user`
  with `become` beside it, names on tasks, and more. It runs yamllint's
  rules too, with the same config.

## The configs

`.yamllint` and `.ansible-lint` in the repository root. ansible-lint
leaves out `.claude/`, `.vscode/`, `.ansible/`, `docs/`, `dev/` and
`security/`: none of them holds Ansible content. It also leaves out `local/`,
local files that it would read although git ignores them.

### Line length

120 columns, not yamllint's default of 80. The comments are wrapped near
80 columns; what runs longer is Jinja expressions, `argv` entries and
conditions, which read better on one line than split mid-expression. At
80, the first run found 106 lines; at 120, six, which were rewrapped.

### Skipped rules

| Rule | Why |
|---|---|
| `var-naming[no-role-prefix]` | The variable names are part of the interface. `sandbox_user` and `egress_allowlist` are shared by several roles, and `vm_` is the documented prefix of `virtualbox_vm` (`vm_updates_` is that of the role `vm_updates`). Role prefixes would break every inventory. |
| `name[template]` | Task names in `virtualbox_vm` start with `[{{ vm_name }}]`, so the output shows, with several VMs, which VM a task ran for. |
| `galaxy[no-changelog]` | The changelog is `CHANGES.md`, which the rule does not recognise, and the collection is never published to Galaxy. |

A new skip needs its reason in `.ansible-lint` and in this table. A
finding in a single place is fixed, or marked with a `# noqa: <rule>`
comment and its reason on that line.

## Installing them

Neither is needed to use the collection; they are tools for working on
it. On Ubuntu 22.04, from apt and from PyPI through pipx, for every user:

```bash
sudo apt install yamllint pipx
sudo PIPX_HOME=/opt/pipx PIPX_BIN_DIR=/usr/local/bin pipx install ansible-lint
```

- apt's own `ansible-lint` (5.4.0) is too old: it predates ansible-core
  2.17 and the profiles. apt's `yamllint` (1.26.3) is fine;
  ansible-lint brings a newer one of its own.
- Do not pin ansible-core 2.17 into ansible-lint's virtualenv:
  ansible-lint 26.10.1 requires `ansible-core!=2.17.*` and refuses to run
  with it. On Python 3.10 it gets 2.16, while the playbooks run with
  whatever ansible-core the system has. The lint rules do not depend on
  that difference.
- `sudo pip install` would mix PyPI packages into the Python apt manages.

An audit of what that install pulls in, through Socket Firewall and
against OSV, is in
[security/audits/2026-11-03-ansible-lint.md](../security/audits/2026-11-03-ansible-lint.md).
On Python 3.10 the tree holds `filelock` 4.1.0 with 17 published
advisories; one is reachable, and only when ansible-lint's cache falls
back to `/tmp`, which it does not when run from a checkout you own.

## The peer broker

The broker is Python, which neither tool reads. Its tests need no VM, no
container and no Claude, only Python 3:

```bash
python3 dev/tests/test-peer-broker.py
```

It ends with `ok`. They start the broker on sockets in a temporary
directory and talk MCP to it: the handshake, the sender, links, the limits,
a second connection and the budget. What only a real session can show is in
[docs/design.md, "What was tested"](../docs/design.md#what-was-tested-1).

## The update script

`examples/agentbox-update` is a shell script, which neither tool reads. Its
tests need no VM and no Ansible, only Python 3:

```bash
python3 dev/tests/test-agentbox-update.py
```

It ends with `ok`. They run the script on a pseudo-terminal, in a temporary
working directory, with stand-ins for the Ansible commands that log their
calls: the order of the steps, each refusal and each question, the summary,
the line while a step runs, the colors, long diffs in `less`, Ctrl-C, and that `50-mine.yml` is never
written. They also check that every task name
in the script's table of plain words is still a task of the playbook
`sandbox`: rename a task, and its line in `words()` changes with it. What only a real VM can show is in
[dev/release-tests.md, "The steps"](release-tests.md#the-steps).

## The init playbook

Both tools read `playbooks/init.yml`, but not what it writes. Its tests need
no VM, only Python 3 and Ansible, and take less than a minute:

```bash
python3 dev/tests/test-init.py
```

It ends with `ok`. They run the playbook in temporary directories, with and
without a terminal: a new directory holds every file of `examples/` but the
controller scripts; one that already holds a part of the configuration is refused
and left as it was; the suggested sizes are those of
`examples/host_vars/sandbox-vm.yml`, and so are the name and the address
while they are free, with stand-ins for `VBoxManage` and `ping`; other answers arrive as Ansible reads
them back; a wrong one is refused with nothing written. A new file in
`examples/` fails the first test until the playbook copies it.

## The dashboard

`examples/agentbox-web` is Python too. Its tests need no VM and no
VirtualBox, only Python 3.10 or newer:

```bash
python3 dev/tests/test-agentbox-web.py
```

It ends with `ok`. Where Node is installed, they also check the syntax of the
page's script. They run the server with stand-ins for `ssh`,
`VBoxManage`, `ansible-galaxy` and `xdg-open`: what the browser gets and what
its one-time code is good for, who is refused, the headers, hostile
and broken data from the VM, the VM off, the connection's end, and the
actions: which requests trigger one, in which state, what a failed one says,
and which commands ran. What
only a real VM and a browser can show is in
[docs/design.md, "What was tested"](../docs/design.md#what-was-tested-8).

## The diagrams

Each file in `docs/images/` that is a diagram is made from its source in
`dev/diagrams/`. A test, which needs only Python 3, checks that the two
belong together:

```bash
python3 dev/tests/test-diagrams.py
```

It ends with `ok`. Run it before a commit that touches a diagram or
`dev/flatten-svg.py`. Whether a diagram is still right is a check by
reading: [dev/diagrams.md](diagrams.md#checking-it-against-the-code).

## Links and tables of contents

Neither tool reads the doc files. A script checks the links between them,
and that each heading of level 2 or 3 is in its file's table of contents:

```bash
python3 dev/check-toc.py
```

It ends with `0 problems`. It reads `README.md`, `docs/*.md` and every
`.md` file under `dev/`, needs only Python 3, and follows no link to the web.
