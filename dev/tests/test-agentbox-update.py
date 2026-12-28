#!/usr/bin/env python3
"""Tests of examples/agentbox-update, with no VM and no Ansible.

    python3 dev/tests/test-agentbox-update.py

Runs the script on a pseudo-terminal, in a temporary working directory, with
stand-ins for ansible, ansible-galaxy and ansible-playbook on PATH that log
their calls. See dev/linting.md, "The update script".
"""
import fcntl
import os
import pty
import re
import select
import shutil
import signal
import struct
import subprocess
import tempfile
import termios
import time

SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "examples", "agentbox-update"))
EXAMPLE = "group_vars/agent_sandbox/00-example.yml"
MINE = "group_vars/agent_sandbox/50-mine.yml"
OLD, NEW = "limit: 1\n", "limit: 2\n"
MINE_TEXT = "mine: true   # a comment\n"

# $T is the test's directory; $T/fail holds a pattern of a call that fails.
# update_check writes $T/needs as its findings, and once sandbox has run,
# $T/needs-after; the check of sandbox prints $T/dry. A call that matches
# $T/slow takes 3 seconds after its output.
STUB = r"""#!/bin/sh
call="$(basename "$0") $*"
echo "$call" | sed "s/ -e findings_file='[^']*'/ FINDINGS/" >> "$T/calls"
coll="$T/coll/tutner/agent_sandbox"
case $call in
    "ansible-galaxy collection list"*)
        printf '\n# %s\nCollection           Version\n-------------------- -------\n' "$T/coll"
        printf 'tutner.agent_sandbox %s\n' "$(cat "$coll/version")"
        exit 0 ;;
esac
case $call in
    *"--check --diff") cat "$T/dry" ;;
    *update_check*)
        echo "stub: the report of update_check"
        file=${call#*findings_file=\'}
        file=${file%%\'*}
        [ ! -s "$T/needs" ] || cp "$T/needs" "$file"
        [ ! -e "$T/ran" ] || cp "$T/needs-after" "$file" ;;
esac
if [ -s "$T/slow" ] && echo "$call" | grep -q -- "$(cat "$T/slow")"; then
    sleep 3
fi
if [ -s "$T/fail" ] && echo "$call" | grep -q -- "$(cat "$T/fail")"; then
    echo "stub: failed"
    exit 2
fi
case $call in
    "ansible-galaxy collection install"*)
        echo "${call##*,v}" > "$coll/version"
        cp "$T/new-example" "$coll/examples/group_vars/agent_sandbox/00-example.yml" ;;
    *agent_sandbox.sandbox) echo "stub: sandbox ran"; touch "$T/ran" ;;
    "ansible agent_sandbox"*) echo "vm | SUCCESS => {}" ;;
esac
"""

CHECK = "ansible-playbook tutner.agent_sandbox.update_check FINDINGS"
DRY = "ansible-playbook tutner.agent_sandbox.sandbox --check --diff"
RUN = "ansible-playbook tutner.agent_sandbox.sandbox"
SNAP = "ansible-playbook tutner.agent_sandbox.snapshot -e snapshot_action=take -e snapshot_name=pre-update"
PING = "ansible agent_sandbox -m ansible.builtin.ping"
INSTALL = "ansible-galaxy collection install git+https://github.com/gernottutner-net/ansible-agent-sandbox.git,v0.21.0"

PENDING = "vm\tstate\tpending\n"
CURRENT = "vm\tstate\tcurrent\n"
LOOK = "agentbox : Look for the image as the sandbox user (localhost/%s)"
SAME = "agentbox : Assert an existing tag was built from this recipe (localhost/%s)"
STAMP = "Stamp the roles this run applied with the collection's version"


def task(name, *results):
    """One task as Ansible's default callback prints it."""
    if not name.startswith("Stamp"):
        name = "tutner.agent_sandbox." + name
    return f"\nTASK [{name}] ****\n" + "".join(f"{r}\n" for r in results)


def recap(**failed):
    return "\nPLAY RECAP ****\n" + "".join(
        f"{vm:<26} : ok=9    changed=1    unreachable=0    failed={n}    skipped=1    rescued=0    ignored=0\n"
        for vm, n in failed.items())


def refused(image, setting, vm="vm"):
    """The role refusing an image, as an assert prints it: over several lines."""
    return task(LOOK % image, f"ok: [{vm}]") + task(
        SAME % image, f"fatal: [{vm}]: FAILED! => {{", '    "assertion": "_labels == _image_sha",',
        '    "changed": false,', '    "evaluated_to": false,',
        f'    "msg": "localhost/{image} exists but was built from a different recipe (abc, now def). '
        f'Bump {setting} in your inventory rather than rebuilding the tag."', "}")


DRY_OUT = task("agentbox : Write the Containerfile", "ok: [vm]") + task(STAMP, "changed: [vm]") + recap(vm=0)


class Case:
    def __init__(self, example=OLD, new=NEW, installed="0.20.0", fail="", needs=PENDING, after=CURRENT, dry=DRY_OUT):
        self.t = tempfile.mkdtemp()
        self.work = f"{self.t}/work"
        self.write("coll/tutner/agent_sandbox/version", installed + "\n")
        self.write(f"coll/tutner/agent_sandbox/examples/{EXAMPLE}", OLD)
        self.write("new-example", new)
        self.write("fail", fail)
        self.write("calls", "")
        self.write("needs", needs)
        self.write("needs-after", after)
        self.write("dry", dry)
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

    def screen(self, *args, answers="", interrupt="", keys=(), **more):
        """Run it with its output on a terminal too, 60 columns wide; self.out
        is what the terminal got. Ctrl-C is typed once `interrupt` is there,
        and each of `keys` once less stops with its prompt."""
        env = {**os.environ, "T": self.t, "PATH": f"{self.t}/bin:{os.environ['PATH']}", "TERM": "xterm",
               "LC_ALL": "C.UTF-8", **more}
        if "NO_COLOR" not in more:
            env.pop("NO_COLOR", None)
        pid, master = pty.fork()
        if pid == 0:
            os.chdir(self.work)
            # Ignored when these tests run in the background of a script.
            signal.signal(signal.SIGINT, signal.SIG_DFL)
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 60, 0, 0))
            os.execve(SCRIPT, [SCRIPT, *args], env)
        self.pid, self.out, answers, keys = pid, "", answers.splitlines(True), list(keys)
        prompts = 0
        while True:
            if not select.select([master], [], [], 30)[0]:
                os.kill(pid, signal.SIGKILL)
                raise SystemExit(f"FAILED: nothing happens after\n{self.out}")
            try:
                got = os.read(master, 65536)
            except OSError:
                break
            if not got:
                break
            self.out += got.decode(errors="replace")
            if answers and re.search(r"\[y/N(/d)?\] (\(d: show the diff\) )?$", self.out):
                os.write(master, answers.pop(0).encode())
            if self.out.count("q: back to the question") > prompts and keys:
                prompts = self.out.count("q: back to the question")
                os.write(master, keys.pop(0).encode())
            if interrupt and interrupt in self.out:
                interrupt = ""
                os.write(master, b"\x03")
        os.close(master)
        self.calls = [c for c in self.read("calls").splitlines() if "collection list" not in c]
        return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])

    def has(self, *texts):
        """The texts are in the output, wherever its lines are wrapped."""
        flat = " ".join(self.out.split())
        return all(" ".join(t.split()) in flat for t in texts)

    def backups(self):
        return [n for n in os.listdir(f"{self.work}/group_vars/agent_sandbox") if n.endswith("~")]


def check(name, ok, case):
    if not ok:
        raise SystemExit(f"FAILED: {name}\ncalls: {case.calls}\n{case.out}")
    shutil.rmtree(case.t)


# Every name words() maps is a task or handler of the playbook sandbox: a
# renamed one would silently be shown by its new name.
ROOT = os.path.dirname(os.path.dirname(SCRIPT))
names = set()
for top in ("roles/vm_updates", "roles/podman", "roles/egress_proxy", "roles/agentbox", "playbooks"):
    for where, _, files in os.walk(f"{ROOT}/{top}"):
        for f in files:
            if f.endswith(".yml"):
                with open(f"{where}/{f}") as text:
                    names |= {re.sub(r"\{\{.*", "*", n) for n in re.findall(r"(?m)^\s*- name: (.*)$", text.read())}
with open(SCRIPT) as text:
    table = re.search(r"(?s)<<'EOF'\n(.*?)\nEOF\n", text.read()).group(1)
gone = [line for line in table.splitlines() if line.split("|")[0] not in names]
assert not gone, f"no such task: {gone}"

c = Case()
rc = c.run("v0.21.0", answers="y\n")
backup = c.backups()
check("a normal run", rc == 0 and c.calls == [PING, INSTALL, CHECK, DRY, RUN, CHECK]
      and c.read(f"work/{EXAMPLE}") == NEW and len(backup) == 1
      and re.fullmatch(r"00-example\.yml\.\d{8}-\d{6}~", backup[0])
      and c.read(f"work/group_vars/agent_sandbox/{backup[0]}") == OLD
      and "ansible-agent-sandbox.git,v0.20.0" in c.out and "snapshot_action=restore" not in c.out
      and "take back what you changed in group_vars/agent_sandbox/50-mine.yml" in c.out
      and c.has("v0.20.0 -> v0.21.0, checked", "Other playbooks needed first: none",
                "Your own values: nothing to decide", "sandbox would change 1 thing: the version stamp",
                "Example policy: replaced with v0.21.0's", "Full output: agentbox-update.log",
                "Apply this to vm now? [y/N/d]", "done: vm up to date with v0.21.0")
      and "TASK [" not in c.out and "stub:" not in c.out
      and "TASK [" in c.read("work/agentbox-update.log") and "+limit: 2" in c.read("work/agentbox-update.log")
      and os.stat(f"{c.work}/agentbox-update.log").st_mode & 0o777 == 0o600, c)

# The log of the run before is replaced, with its mode.
c = Case()
c.write("work/agentbox-update.log", "the run before\n")
os.chmod(f"{c.work}/agentbox-update.log", 0o644)
c.run("v0.21.0", answers="n\n")
check("the log replaced", "the run before" not in c.read("work/agentbox-update.log")
      and os.stat(f"{c.work}/agentbox-update.log").st_mode & 0o777 == 0o600, c)

# What sandbox would change: plain words once each, an unknown task by its name,
# a new image though --check builds none, no image for the editor that is off.
c = Case(dry=task("agentbox : Write the Containerfile of project pre", "--- before", "+++ after", "+changed: [no]",
                  "changed: [vm]")
         + task(LOOK % "agentbox:2", "ok: [vm]") + task(SAME % "agentbox:2", "skipping: [vm]")
         + task(LOOK % "agentbox-pre:2-1", "ok: [vm]") + task(SAME % "agentbox-pre:2-1", "skipping: [vm]")
         + task(LOOK % "agentbox-editor:1", "skipping: [vm]") + task(SAME % "agentbox-editor:1", "skipping: [vm]")
         + task("agentbox : Write Claude Code's managed settings", "changed: [vm]")
         + task("agentbox : Create the projects and state directories", "changed: [vm] => (item=/a)",
                "changed: [vm] => (item=/b)")
         + task("agentbox : A task of a later release", "changed: [vm -> localhost]")
         + "\nRUNNING HANDLER [tutner.agent_sandbox.egress_proxy : Restart squid service] ****\nchanged: [vm]\n"
         + recap(vm=0))
rc = c.run("v0.21.0", answers="n\n")
check("what sandbox would change", rc == 1 and c.has(
    "sandbox would change 7 things: the image recipe of project pre a new session image a new image for project pre "
    "Claude Code's managed settings the projects and state directories A task of a later release a restart of Squid "
    "Example policy:"), c)

# Nothing to change on any VM: no question, and sandbox does not run.
c = Case(needs=CURRENT + "-\tscript\tagentbox-update\n", dry=recap(vm=0, vm2=0))
rc = c.run("v0.21.0")
check("nothing to change", rc == 0 and c.calls[-1] == DRY and "[y/N" not in c.out and c.has(
    "sandbox would change: nothing", "nothing to apply: sandbox would change nothing on vm and vm2",
    "agentbox-update differs from v0.21.0's"), c)

c = Case(dry=task(STAMP, "ok: [vm]", "changed: [vm2]") + recap(vm=0, vm2=0))
rc = c.run("v0.21.0", answers="n\n")
check("nothing to change on one of two", rc == 1 and c.has("Apply this to vm and vm2 now?"), c)

# d shows the diff and asks again.
c = Case()
rc = c.run("v0.21.0", answers="d\ny\n")
check("the diff on request", rc == 0 and RUN in c.calls and "TASK [" in c.out and c.out.count("[y/N/d]") == 2
      and c.out.count("sandbox would change 1 thing:") == 2, c)

c = Case(needs=PENDING + "vm\tplaybook\tprovision\nvm\tnote\tapplies vm_cpus to a VM it finds off\n")
rc = c.run("v0.21.0", answers="\n")
check("another playbook first", rc == 1 and RUN not in c.calls and c.has(
    "Other playbooks needed first: provision: applies vm_cpus to a VM it finds off",
    "run first: ansible-playbook tutner.agent_sandbox.provision",
    "Apply this to vm now, without running provision first? [y/N/d]"), c)

c = Case(needs=PENDING + "vm\town\tegress_allowlist lacks docs.podman.io, which the new example adds\n")
rc = c.run("v0.21.0", answers="y\n")
check("hidden values", rc == 0 and c.has(
    "Your own values: egress_allowlist lacks docs.podman.io, which the new example adds "
    "-> yours to decide, in group_vars/agent_sandbox/50-mine.yml"), c)

c = Case(needs=PENDING + "vm\ttag\t0.21.0\n", fail="--check",
         dry=refused("agentbox:0.20.0-mine", "sandbox_image_tag") + recap(vm=1))
rc = c.run("v0.21.0")
check("the session image needs a new tag", rc == 1 and c.calls[-1] == DRY and "TASK [" not in c.out and c.has(
    "sandbox cannot run yet", "sandbox stops at an image: localhost/agentbox:0.20.0-mine was built from another recipe "
    "-> set sandbox_image_tag to 0.21.0 or 0.21.0-cc<Claude Code version>, in group_vars/agent_sandbox/50-mine.yml",
    "start again: agentbox-update v0.21.0"), c)

c = Case(fail="--check", dry=refused("agentbox-pre:2-1", "the tag of pre in agentbox_project_packages") + recap(vm=1))
rc = c.run("v0.21.0")
check("a project's image needs a new tag", rc == 1 and "TASK [" not in c.out
      and c.has("-> set the tag of pre in agentbox_project_packages to a new value, in"), c)

# One summary per VM; an error the summary does not explain is shown in full.
two = PENDING + "vm2\tstate\tpending\nvm2\town\tegress_allowlist lacks a.example, which the new example adds\n"
c = Case(needs=two, dry=task(STAMP, "changed: [vm]", "changed: [vm2]")
         + task("agentbox : Install the launcher", "ok: [vm]", "changed: [vm2]") + recap(vm=0, vm2=0))
rc = c.run("v0.21.0", answers="n\n")
check("two VMs", rc == 1 and c.has(
    "vm: Other playbooks needed first: none Your own values: nothing to decide sandbox would change 1 thing: "
    "the version stamp vm2: Other playbooks needed first: none Your own values: egress_allowlist lacks",
    "sandbox would change 2 things: the version stamp the launcher", "Apply this to vm and vm2 now?"), c)

c = Case(needs=two, fail="--check", dry=refused("agentbox:1", "sandbox_image_tag") + task(
    "podman : Install Podman and rootless prerequisites", 'fatal: [vm2]: FAILED! => {"msg": "no apt"}')
    + recap(vm=1, vm2=1))
rc = c.run("v0.21.0")
check("two VMs, one with another error", rc == 1 and "no apt" in c.out
      and c.has("sandbox stops at an image:", "sandbox stops: see the error above"), c)

# A failed step shows its output, and no other step's.
c = Case(fail="agent_sandbox.sandbox$")
rc = c.run("v0.21.0", answers="y\n")
check("sandbox failed", rc == 1 and "stub: failed" in c.out and "TASK [" not in c.out
      and "start again: agentbox-update v0.21.0" in c.out, c)

# Back to a release whose update_check writes no findings.
c = Case(needs="", after="")
rc = c.run("v0.21.0", answers="y\n")
check("no findings", rc == 0 and c.out.count("stub: the report of update_check") == 2
      and c.has("Other playbooks needed first: not known, see the report above"), c)

c = Case(after=CURRENT + "-\tscript\tagentbox-update\n")
rc = c.run("v0.21.0", answers="y\n")
check("a controller script differs", rc == 0 and c.has(
    "agentbox-update differs from v0.21.0's", "update_check -e install_scripts=true"), c)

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
c = Case(fail="--check", dry="")
rc = c.run("v0.21.0", answers="y\n")
assert rc == 1 and c.calls[-1] == DRY and RUN not in c.calls and "stub: failed" in c.out \
    and c.has("start again: agentbox-update v0.21.0"), c.out
c.write("fail", "")
c.write("calls", "")
c.write("dry", DRY_OUT)
rc = c.run("v0.21.0", answers="y\n")
# Its update_check compares with the example the stopped run replaced.
AGAIN = f"{CHECK} -e old_example={c.backups()[0]}"
check("the second run after a stop", rc == 0 and c.calls == [PING, INSTALL, AGAIN, DRY, RUN, CHECK]
      and len(c.backups()) == 1 and "installed already" in c.out and "agentbox-update: v0.21.0, checked" in c.out, c)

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

# On a terminal: the line below a step, cut to the width, then how long it took;
# colors for the diff; none of it in the log.
LONG = "agentbox : Write the managed settings for YOLO projects with Unix sockets"
diff = task(LONG, "--- before", "+++ after", "@@ -1 +1 @@", "-old", "+new", "changed: [vm]")
c = Case(dry=diff + DRY_OUT)
c.write("slow", "--check")
rc = c.screen("v0.21.0", answers="d\ny\n")
drawn = [line.split("\r")[0] for line in c.out.split("\r\x1b[K")[1:]]
check("the line on a terminal", rc == 0 and any(re.fullmatch(r"  [⠋-⠿] 0:0\d  task 3  Stamp the roles .*", d) for d in drawn)
      and all(len(d) < 60 for d in drawn if d.startswith("  ") and "task" in d)
      and len({d for d in drawn if "task 3" in d}) > 1 and "  done, 0:0" in c.out, c)

c = Case(dry=diff + DRY_OUT)
c.write("slow", "agent_sandbox.sandbox$")
rc = c.screen("v0.21.0", answers="d\ny\n")
log = c.read("work/agentbox-update.log")
check("colors on a terminal", rc == 0 and all(x in c.out for x in (
    "\x1b[1m--- before\x1b[0m", "\x1b[36m@@ -1 +1 @@\x1b[0m", "\x1b[31m-old\x1b[0m", "\x1b[32m+new\x1b[0m",
    "\x1b[33mchanged: [vm]\x1b[0m")) and "+new" in log and "\x1b" not in log and "done, 0:0" not in log, c)

c = Case(example=OLD + "edit: 1\n")
rc = c.screen("v0.21.0", answers="n\n")
check("an edited example in color", rc == 1 and "\x1b[32m+edit: 1\x1b[0m" in c.out and c.calls == [PING], c)

c = Case(dry=diff + DRY_OUT)
rc = c.screen("v0.21.0", answers="d\nn\n", NO_COLOR="1")
check("NO_COLOR", rc == 1 and "+new" in c.out and "\x1b[3" not in c.out and "  done, 0:0" in c.out, c)

c = Case(dry=diff + DRY_OUT)
rc = c.screen("v0.21.0", answers="d\nn\n", TERM="dumb")
check("a dumb terminal", rc == 1 and "+new" in c.out and "\x1b" not in c.out and "done, 0:0" not in c.out, c)

# A diff longer than the screen stops at each page; q, and Ctrl-C in it, lead
# back to the question.
many = task(LONG, *(f"+line {n}" for n in range(200)), "changed: [vm]")
for keys, last in (((" ", "q"), 60), (("\x03", "q"), 30)):
    c = Case(dry=many + DRY_OUT)
    rc = c.screen("v0.21.0", answers="d\nn\n", keys=keys)
    check(f"a long diff in less, {keys}", rc == 1 and "\x1b[32m+line 5\x1b[" in c.out and f"+line {last}\x1b" in c.out
          and "+line 120" not in c.out and "space: next page, q: back" in c.out and c.out.count("[y/N/d]") == 2 and RUN not in c.calls, c)

c = Case(example=OLD + "".join(f"edit{n}: 1\n" for n in range(100)))
rc = c.screen("v0.21.0", answers="n\n", keys=["q"])
check("a long edited example in less", rc == 1 and "+edit5: 1" in c.out and "+edit90: 1" not in c.out
      and c.calls == [PING], c)

# The tasks to expect are those of the check; a step that fails says so.
c = Case(fail="agent_sandbox.sandbox$")
c.write("bin/ansible-playbook", STUB.replace("sleep 3", "cat \"$T/dry\"; sleep 3"))
c.write("slow", "agent_sandbox.sandbox$")
rc = c.screen("v0.21.0", answers="y\n")
check("a failed step on a terminal", rc == 1 and "task 2 of about 2  Stamp" in c.out
      and "  stopped after 0:0" in c.out and "stub: failed" in c.out, c)

# Ctrl-C during a step: the way back is printed, and nothing is drawn after it.
c = Case()
c.write("slow", "--check")
began = time.monotonic()
rc = c.screen("v0.21.0", interrupt="task 2")
left = subprocess.run(["pgrep", "-s", str(c.pid)], stdout=subprocess.PIPE, text=True).stdout
check("Ctrl-C", rc == 130 and time.monotonic() - began < 3 and c.calls[-1] == DRY and left == ""
      and "\x1b" not in c.out.split("to go back to v0.20.0")[1], c)

print("ok")
