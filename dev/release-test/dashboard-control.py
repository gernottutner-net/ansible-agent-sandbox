#!/usr/bin/env python3
"""The dashboard's six actions against rt-vm, through its HTTP interface.

    dashboard-control.py <run's directory> <vm/lib.sh>

Started by dashboard-control.sh.
"""
import json
import os
import re
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

S = sys.argv[1]
with open(sys.argv[2]) as lib:
    LIB = lib.read()
BASE = "http://127.0.0.1:" + os.environ["AGENTBOX_WEB_PORT"]
UNIT = "systemctl is-active agentbox-web-update"
RUNNING = ("active", "activating")
failures = 0


def ok(name, condition, detail=""):
    global failures
    failures += not condition
    print("ok  " if condition else "FAIL", name, detail)
    return condition


def ssh(command, script=None, timeout=300):
    stdin = {"input": script} if script else {"stdin": subprocess.DEVNULL}
    return subprocess.run(["ssh", "-o", "ConnectTimeout=5", "rt-vm", command],
                          capture_output=True, text=True, timeout=timeout, **stdin).stdout.strip()


def root(command):
    """Runs a command on rt-vm as root, with the functions of vm/lib.sh."""
    return ssh("sudo bash -s", "{\n" + LIB + "\n" + command + "\n} </dev/null\n", timeout=900)


def step(command):
    """The same, for a command that prints ok and FAIL lines of its own."""
    global failures
    out = root(command)
    failures += out.count("FAIL")
    print(out)


def boot_id():
    try:
        return ssh("cat /proc/sys/kernel/random/boot_id", timeout=20)
    except subprocess.TimeoutExpired:
        return ""


def boot_id_when_up():
    for _ in range(60):
        found = boot_id()
        if found:
            return found
        time.sleep(2)
    return ""


def vm_state():
    out = subprocess.run(["VBoxManage", "showvminfo", "rt-vm", "--machinereadable"],
                         capture_output=True, text=True).stdout
    m = re.search(r'^VMState="(\w+)"', out, re.M)
    return m and m[1]


def updates_of(status):
    return (status.get("reading") or {}).get("updates") or {}


def names(packages):
    return {p["name"] for p in packages}


class Web:
    """A running agentbox-web."""
    count = 0

    def __init__(self):
        self.start()

    def start(self):
        Web.count += 1
        path = f"{S}/control{Web.count}.log"
        with open(path, "w") as log:
            self.process = subprocess.Popen([S + "/bin/agentbox-web", "--no-open"],
                                            stdout=log, stderr=subprocess.STDOUT)
        for _ in range(60):
            with open(path) as log:
                m = re.search(r"/#(\S+)", log.read())
            if m:
                self.token = m[1]
                return
            time.sleep(.25)
        self.end()
        sys.exit("FAIL agentbox-web printed no URL")

    def post(self, action, body=None, **headers):
        headers = {"Authorization": "Bearer " + self.token, "Origin": BASE, **headers}
        try:
            return urllib.request.urlopen(urllib.request.Request(
                BASE + "/api/" + action, method="POST", headers=headers, data=body and body.encode()), timeout=20).status
        except urllib.error.HTTPError as e:
            return e.code

    def status(self):
        return json.loads(urllib.request.urlopen(urllib.request.Request(
            BASE + "/api/status", headers={"Authorization": "Bearer " + self.token}), timeout=20).read())

    def wait(self, condition, timeout, pause=1):
        """The first status that satisfies the condition, or None."""
        end = time.time() + timeout
        while time.time() < end:
            status = self.status()
            if condition(status):
                return status
            time.sleep(pause)
        return None

    def updates(self, condition, timeout=90):
        """The VM's updates as the page has them, once they satisfy the condition, or None."""
        status = self.wait(
            lambda s: updates_of(s).get("found") and condition(updates_of(s)), timeout)
        return updates_of(status) if status else None

    def act(self, action, timeout, body=None):
        """Asks for an action and waits for its end."""
        start = time.time()
        code = self.post(action, body)
        ok(f"{action}: accepted", code == 202, code)
        status = self.wait(lambda s: s["control"] and s["control"]["action"] == action
                           and s["control"]["state"] != "running", timeout)
        control = status and status["control"]
        ok(f"{action}: done", bool(control) and control["state"] == "done",
           f"{time.time() - start:.0f} s {control and control['message'] or ''}")

    def end(self):
        self.process.send_signal(signal.SIGINT)
        return self.process.wait(30)


def check_update(web):
    print("== an update, watched")
    root("idle; apt-get update -q; unattended-upgrade")
    picked = root("pick").split()
    if not ok("a package to downgrade", len(picked) == 3, picked):
        raise SystemExit
    package, old, current = picked
    step(f"down {package} {old}")
    u = web.updates(lambda u: package in names(u["found"]["pending"]))
    ok("pending", u is not None, u and u["found"]["pending"])
    web.act("update", 900)
    u = web.updates(lambda u: not u["found"]["pending"])
    ok("nothing pending", u is not None)
    ok("the result names it", bool(u) and bool(u["run"]) and package in u["run"]["installed"], u and u["run"])
    ok("installed", root("ver " + package) == current)
    return package, old, current


def check_interrupted_update(web, package, old, current):
    print("== an update, with agentbox-web ended in the middle, and Squid held back")
    step(f"down {package} {old}")
    step("oldsquid")
    conf = root("sha256sum /etc/squid/squid.conf")
    ok("both pending", web.updates(lambda u: {package, "squid"} <= names(u["found"]["pending"])) is not None)
    ok("update: accepted", web.post("update") == 202)
    for _ in range(40):
        if ssh(UNIT) in RUNNING:
            break
        time.sleep(.3)
    print("     ended, exit code", web.end())
    unit = ssh(UNIT)
    ok("the update goes on without it", unit in RUNNING, unit)

    web.start()
    shown = web.wait(lambda s: (updates_of(s).get("run") or {}).get("state") == "running", 40, .3)
    ok("started again, it shows the update running", shown is not None)
    code = web.post("stop")
    unit = ssh(UNIT)
    ok("Stop refused meanwhile", code == 409 and vm_state() == "running", f"{code}, the unit after it: {unit}")
    if code == 202:
        raise SystemExit
    u = web.updates(lambda u: u["run"] and u["run"]["state"] != "running"
                    and "squid" in names(u["found"]["held"]), 600)
    ok("then its result, Squid held back",
       u is not None and package in u["run"]["installed"] and "squid" not in u["run"]["installed"],
       u and (u["run"], u["found"]["held"]))
    ok("nothing else pending", bool(u) and not u["found"]["pending"])
    ok("installed", root("ver " + package) == current)
    ok("Squid left alone", root("ver squid").endswith("~rt1"))
    ok("squid.conf as before", root("sha256sum /etc/squid/squid.conf") == conf)

    root("idle; apt-get -y -q -o Dpkg::Options::=--force-confold full-upgrade")
    ok("Squid updated by hand, its file kept",
       not root("ver squid").endswith("~rt1") and root("sha256sum /etc/squid/squid.conf") == conf)
    ok("no longer held", web.updates(lambda u: "squid" not in names(u["found"]["held"])) is not None)


def check_restart(web):
    """Returns the boot ID after the restart."""
    print("== a reboot that is due, and Restart")
    u = web.updates(lambda u: True)
    if u and u["reboot"] is None:
        root('dpkg-reconfigure "linux-image-$(uname -r)"')      # its hook asks for one, as after an update
    u = web.updates(lambda u: u["reboot"] is not None, 40)
    ok("shown", u is not None, u and u["reboot"])
    before = boot_id()
    web.act("restart", 330)
    after = boot_id()
    ok("another boot", bool(after) and after != before)
    ok("no reboot due", web.updates(lambda u: u["reboot"] is None) is not None)
    return after


def check_stop_and_start(web, boot):
    print("== Stop and Start")
    ok("Start refused while it runs", web.post("start") == 409)
    # Start follows Stop at once, several times: a query at the same moment once
    # made VirtualBox refuse it.
    for n in range(4):
        web.act("stop", 150)
        if n == 0:
            ok("VirtualBox: off", vm_state() == "poweroff")
            ok("Restart refused while it is off", web.post("restart") == 409)
        web.act("start", 160)
        ok("VirtualBox: running", vm_state() == "running")
        if n < 3:
            new = boot_id_when_up()
            ok("the VM answers, a new boot", new not in ("", boot))
            boot = new
    web.end()
    time.sleep(5)
    ok("still running after Ctrl-C", vm_state() == "running")
    ok("the VM answers, a new boot", boot_id_when_up() not in ("", boot))


def snapshots():
    """The names, root first."""
    out = subprocess.run(["VBoxManage", "snapshot", "rt-vm", "list", "--machinereadable"],
                         capture_output=True, text=True).stdout
    return re.findall(r'^SnapshotName[-0-9]*="(.*)"$', out, re.M)


def playbook(*args):
    done = subprocess.run(["ansible-playbook", "tutner.agent_sandbox.snapshot", "--limit", "rt-vm", *args],
                          cwd=S + "/run", capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return done.returncode == 0


def check_pins(web):
    """On a VM that is off, with the baseline dash-base and dash-off after it,
    which it pins; leaves dash-branch beside them."""
    print("== a pin, and a branch")
    mine = S + "/run/group_vars/agent_sandbox/50-mine.yml"
    with open(mine) as f:
        before = f.read()
    try:
        with open(mine, "a") as f:
            f.write("\nsnapshot_pinned: [dash-off, 2027-01-01]\n")
        ok("restored the baseline", playbook("-e", "snapshot_action=restore", "-e", "snapshot_name=dash-base"))
        web.act("snapshot", 900, "dash-branch")
        ok("the pinned one is left too", snapshots() == ["dash-base", "dash-off", "dash-branch"], snapshots())
        status = web.wait(lambda s: s["virtualbox"] and len(s["virtualbox"]["snapshots"]) == 3, 30)
        ok("the page has the tree", bool(status) and [s["more"] for s in status["virtualbox"]["snapshots"]]
           == [[], [True], [False]])
        ok("and the pins", bool(status) and status["ansible"]["pinned"] == ["dash-off", "2027-01-01"],
           status and status["ansible"])
    finally:
        with open(mine, "w") as f:
            f.write(before)


def check_snapshots(web):
    """On a VM without snapshots, which it is again afterwards."""
    print("== Take snapshot")
    if not ok("no snapshots yet", not snapshots(), snapshots()):
        return
    state = S + "/run/state/rt-vm-snapshot.yml"
    before = boot_id_when_up()
    web.act("snapshot", 900, "dash-base")
    ok("the baseline, as named", snapshots() == ["dash-base"], snapshots())
    with open(state) as f:
        ok("recorded in the state file", 'snapshot_baseline: "dash-base"' in f.read())
    after = boot_id_when_up()
    ok("running, a new boot", vm_state() == "running" and after not in ("", before))
    ok("a reading again", web.updates(lambda u: True) is not None)

    ok("a name in use refused", web.post("snapshot", "dash-base") == 409)
    ok("a name with a space refused", web.post("snapshot", "a b") == 409)
    ok("the VM runs on", boot_id() == after)

    ssh("touch /home/ansible/dash-before; sync")
    web.act("snapshot", 900)
    auto = snapshots()[-1]
    ok("without a name: auto-<time>", re.fullmatch(r"auto-\d{8}-\d{6}", auto) is not None, auto)
    boot_id_when_up()
    ssh("touch /home/ansible/dash-after; sync")
    ok("restored with the page's command", playbook("-e", "snapshot_action=restore", "-e", "snapshot_name=" + auto))
    boot_id_when_up()
    left = ssh("ls /home/ansible | grep dash-")
    ok("back at the snapshot", left == "dash-before", left)

    print("== Take snapshot, with agentbox-web ended in the middle")
    before = boot_id()
    ok("snapshot: accepted", web.post("snapshot", "dash-third") == 202)
    time.sleep(4)
    print("     ended, exit code", web.end())
    web.start()
    ok("started again, it shows it running", web.wait(
        lambda s: s["control"] and s["control"]["action"] == "snapshot" and s["control"]["state"] == "running",
        20, .3) is not None)
    ok("Stop refused meanwhile", web.post("stop") == 409)
    status = web.wait(lambda s: s["control"] and s["control"]["state"] != "running", 900)
    ok("then done", bool(status) and status["control"]["state"] == "done", status and status["control"])
    ok("the baseline and the newest are left", snapshots() == ["dash-base", "dash-third"], snapshots())
    ok("running, a new boot", vm_state() == "running" and boot_id_when_up() not in ("", before))

    print("== Take snapshot of a VM that is off")
    web.wait(lambda s: s["virtualbox"], 30)
    web.act("stop", 150)
    web.act("snapshot", 900, "dash-off")
    ok("still off", vm_state() == "poweroff")
    ok("taken", snapshots() == ["dash-base", "dash-off"], snapshots())
    check_pins(web)
    web.act("start", 160)
    boot_id_when_up()

    print("== without the inventory")
    web.end()
    inventory = os.environ.pop("AGENTBOX_DIR")
    web.start()
    status = web.wait(lambda s: s["ansible"], 30)
    ok("says why", bool(status) and not status["ansible"]["host"], status and status["ansible"])
    ok("Take snapshot refused", web.post("snapshot") == 409)
    web.end()
    os.environ["AGENTBOX_DIR"] = inventory
    web.start()

    for name in ("dash-branch", "dash-off", "dash-base"):
        ok("deleted " + name, playbook("-e", "snapshot_action=delete", "-e", "snapshot_name=" + name))
    ok("no snapshots left", not snapshots())
    os.unlink(state)


def main():
    web = Web()
    try:
        ok("without the token: 401", web.post("check", Authorization="Bearer x") == 401)
        ok("another origin: 403", web.post("check", Origin="http://example.com") == 403)
        ok("a reading", web.updates(lambda u: True) is not None)
        web.act("check", 300)
        package = check_update(web)
        check_interrupted_update(web, *package)
        check_snapshots(web)
        boot = check_restart(web)
        check_stop_and_start(web, boot)
    finally:
        if web.process.poll() is None:
            web.end()
    print("failures:", failures)
    return bool(failures)


sys.exit(main())
