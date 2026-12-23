#!/usr/bin/env python3
"""Tests of examples/agentbox-update, with no VM and no Ansible.

    python3 dev/test-agentbox-update.py

Runs the script on a pseudo-terminal, in a temporary working directory, with
stand-ins for ansible, ansible-galaxy and ansible-playbook on PATH that log
their calls. See dev/linting.md, "The update script".
"""
import os
import pty
import re
import shutil
import subprocess
import tempfile

SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "examples", "agentbox-update"))
EXAMPLE = "group_vars/agent_sandbox/00-example.yml"
MINE = "group_vars/agent_sandbox/50-mine.yml"
OLD, NEW = "limit: 1\n", "limit: 2\n"
MINE_TEXT = "mine: true   # a comment\n"

# $T is the test's directory; $T/fail holds a pattern of a call that fails.
STUB = r"""#!/bin/sh
call="$(basename "$0") $*"
echo "$call" >> "$T/calls"
coll="$T/coll/tutner/agent_sandbox"
case $call in
    "ansible-galaxy collection list"*)
        printf '\n# %s\nCollection           Version\n-------------------- -------\n' "$T/coll"
        printf 'tutner.agent_sandbox %s\n' "$(cat "$coll/version")"
        exit 0 ;;
esac
if [ -s "$T/fail" ] && echo "$call" | grep -q -- "$(cat "$T/fail")"; then
    echo "stub: failed"
    exit 2
fi
case $call in
    "ansible-galaxy collection install"*)
        echo "${call##*,v}" > "$coll/version"
        cp "$T/new-example" "$coll/examples/group_vars/agent_sandbox/00-example.yml" ;;
    "ansible agent_sandbox"*) echo "vm | SUCCESS => {}" ;;
esac
"""

CHECK = "ansible-playbook tutner.agent_sandbox.update_check"
DRY = "ansible-playbook tutner.agent_sandbox.sandbox --check --diff"
RUN = "ansible-playbook tutner.agent_sandbox.sandbox"
SNAP = "ansible-playbook tutner.agent_sandbox.snapshot -e snapshot_action=take -e snapshot_name=pre-update"
PING = "ansible agent_sandbox -m ansible.builtin.ping"
INSTALL = "ansible-galaxy collection install git+https://github.com/gernottutner-net/ansible-agent-sandbox.git,v0.21.0"


class Case:
    def __init__(self, example=OLD, new=NEW, installed="0.20.0", fail=""):
        self.t = tempfile.mkdtemp()
        self.work = f"{self.t}/work"
        self.write("coll/tutner/agent_sandbox/version", installed + "\n")
        self.write(f"coll/tutner/agent_sandbox/examples/{EXAMPLE}", OLD)
        self.write("new-example", new)
        self.write("fail", fail)
        self.write("calls", "")
        self.write(f"work/{EXAMPLE}", example)
        self.write(f"work/{MINE}", MINE_TEXT)
        for name in ("ansible", "ansible-galaxy", "ansible-playbook"):
            self.write(f"bin/{name}", STUB)
            os.chmod(f"{self.t}/bin/{name}", 0o755)

    def write(self, path, text):
        path = f"{self.t}/{path}"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def read(self, path):
        with open(f"{self.t}/{path}") as f:
            return f.read()

    def run(self, *args, answers="", tty=True):
        env = {**os.environ, "T": self.t, "PATH": f"{self.t}/bin:{os.environ['PATH']}"}
        env.pop("AGENTBOX_UPDATE_SOURCE", None)
        master, slave = pty.openpty()
        os.write(master, answers.encode())
        done = subprocess.run([SCRIPT, *args], cwd=self.work, env=env, text=True, timeout=30,
                              stdin=slave if tty else subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        os.close(slave)
        os.close(master)
        self.out = done.stdout
        # The script's reads of the installed version change nothing.
        self.calls = [c for c in self.read("calls").splitlines() if "collection list" not in c]
        assert self.read(f"work/{MINE}") == MINE_TEXT, "50-mine.yml was written"
        return done.returncode

    def backups(self):
        return [n for n in os.listdir(f"{self.work}/group_vars/agent_sandbox") if n.endswith("~")]


def check(name, ok, case):
    if not ok:
        raise SystemExit(f"FAILED: {name}\ncalls: {case.calls}\n{case.out}")
    shutil.rmtree(case.t)


c = Case()
rc = c.run("v0.21.0", answers="y\n")
backup = c.backups()
check("a normal run", rc == 0 and c.calls == [PING, INSTALL, CHECK, DRY, RUN, CHECK]
      and c.read(f"work/{EXAMPLE}") == NEW and len(backup) == 1
      and re.fullmatch(r"00-example\.yml\.\d{8}-\d{6}~", backup[0])
      and c.read(f"work/group_vars/agent_sandbox/{backup[0]}") == OLD
      and "ansible-agent-sandbox.git,v0.20.0" in c.out and "snapshot_action=restore" not in c.out
      and "take back what you changed in group_vars/agent_sandbox/50-mine.yml" in c.out, c)

c = Case()
rc = c.run("--snapshot", "v0.21.0", answers="y\n")
check("--snapshot", rc == 0 and c.calls == [PING, SNAP, INSTALL, CHECK, DRY, RUN, CHECK]
      and "snapshot_action=restore" in c.out, c)

c = Case(fail="snapshot_action=take")
rc = c.run("v0.21.0", "--snapshot")
check("a failed snapshot", rc == 1 and c.calls == [PING, SNAP] and "to go back" not in c.out, c)

for both in (False, True):
    c = Case()
    c.write("work/group_vars/agent_sandbox.yml", OLD)
    if not both:
        shutil.rmtree(f"{c.work}/group_vars/agent_sandbox")
        c.write(f"work/{MINE}", MINE_TEXT)      # run() looks at it
    rc = c.run("v0.21.0")
    check("one policy file", rc == 1 and c.calls == [] and "Moving from one file to two" in c.out, c)

c = Case(example=OLD + "edit: 1\n")
rc = c.run("v0.21.0", answers="n\n")
check("an edited example, no", rc == 1 and c.calls == [PING] and "+edit: 1" in c.out and not c.backups()
      and c.read(f"work/{EXAMPLE}") == OLD + "edit: 1\n", c)

c = Case(example=OLD + "edit: 1\n")
rc = c.run("v0.21.0", answers="y\ny\n")
check("an edited example, yes", rc == 0 and RUN in c.calls and len(c.backups()) == 1
      and c.read(f"work/{EXAMPLE}") == NEW, c)

c = Case(new=OLD)
rc = c.run("v0.21.0", answers="y\n")
check("the example unchanged", rc == 0 and not c.backups() and RUN in c.calls, c)

c = Case(fail="ansible.builtin.ping")
rc = c.run("v0.21.0")
check("the VM off", rc == 1 and c.calls == [PING] and "sandbox.provision" in c.out, c)

c = Case(fail="collection install")
rc = c.run("v0.21.0")
check("a failed install", rc == 1 and c.calls == [PING, INSTALL] and c.read(f"work/{EXAMPLE}") == OLD, c)

# The image stop, and the run after the tag was changed.
c = Case(fail="--check")
rc = c.run("v0.21.0", answers="y\n")
assert rc == 1 and c.calls[-1] == DRY and RUN not in c.calls and "start again: agentbox-update v0.21.0" in c.out, c.out
c.write("fail", "")
c.write("calls", "")
rc = c.run("v0.21.0", answers="y\n")
check("the second run after a stop", rc == 0 and c.calls == [PING, INSTALL, CHECK, DRY, RUN, CHECK]
      and len(c.backups()) == 1 and "installed already" in c.out, c)

for answer in ("n\n", "\n"):
    c = Case()
    rc = c.run("v0.21.0", answers=answer)
    check("no at the last question", rc == 1 and c.calls[-1] == DRY and "to go back to v0.20.0" in c.out, c)

for args in ([], ["0.21.0"], ["v0.21"], ["main"], ["v0.21.0", "--force"], ["v0.21.0", "v0.22.0"], ["v0.19.0"]):
    c = Case()
    rc = c.run(*args)
    check(f"arguments {args}", rc == 1 and c.calls == [], c)

c = Case()
rc = c.run("v0.21.0", tty=False)
check("no terminal", rc == 1 and c.calls == [] and "terminal" in c.out, c)

print("ok")
