#!/usr/bin/env python3
"""Tests of examples/agentbox-web, with no VM and no VirtualBox.

    python3 dev/tests/test-agentbox-web.py

Runs the server in this process, with stand-ins for ssh, VBoxManage,
the ansible commands and xdg-open on PATH. See dev/linting.md, "The dashboard".
"""
import hashlib
import http.client
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "examples", "agentbox-web")

SSH = """#!/bin/sh
for last; do :; done
case $last in
  *python3*) ;;
  *) echo "$last" >>"$FAKE/actions.log"
     case $last in
       *boot_id) cat "$FAKE/boot"; exit ;;
       *reboot) echo after >"$FAKE/boot"; exit 255 ;;
     esac
     cat "$FAKE/errors" >&2 2>/dev/null; exit "$(cat "$FAKE/code")" ;;
esac
echo "$$ $*" >>"$FAKE/ssh.log"
cat >"$FAKE/ssh.stdin"
cat "$FAKE/lines"
[ -e "$FAKE/end" ] && { echo "Permission denied (publickey)." >&2; exit 255; }
exec sleep 600
"""
VBOX = """#!/bin/sh
# VirtualBox locks the VM for every command: two at once are noted.
if mkdir "$FAKE/busy" 2>/dev/null; then trap 'rmdir "$FAKE/busy"' EXIT; sleep 0.03; else echo "$*" >>"$FAKE/overlap"; fi
echo "$*" >>"$FAKE/calls"
case $1 in
  showvminfo) printf 'name="sandbox-vm"\\nmemory=4096\\ncpus=4\\nVMState="%s"\\nVMStateChangeTime="2026-12-21T21:33:02.000000000"\\n' "$(cat "$FAKE/state")" ;;
  startvm|controlvm)
    echo "$*" >>"$FAKE/actions.log"
    [ -e "$FAKE/broken" ] && { echo "Progress 0%" >&2; echo "VBoxManage: error: no <b>memory</b>" >&2; echo "more" >&2; exit 1; }
    [ "$1" = startvm ] && [ -s "$FAKE/locked" ] && { sed -i 1d "$FAKE/locked"; echo "VBoxManage: error: The machine 'sandbox-vm' is already locked by a session (or being locked or unlocked)" >&2; exit 1; }
    [ -e "$FAKE/stuck" ] && exit 0
    [ "$1" = startvm ] && echo running >"$FAKE/state" || echo poweroff >"$FAKE/state" ;;
  snapshot) cat "$FAKE/snapshots" 2>/dev/null || printf 'SnapshotName="base"\\nSnapshotUUID="a"\\nSnapshotName-1="pre"\\nSnapshotUUID-1="b"\\nCurrentSnapshotUUID="b"\\n' ;;
esac
"""
GALAXY = """#!/bin/sh
# As the real one: it refuses a locale that is not UTF-8.
case $LC_ALL in *UTF-8) ;; *) exit 1 ;; esac
echo '{"/x": {"tutner.agent_sandbox": {"version": "0.18.0"}}}'
"""

INVENTORY = """#!/bin/sh
echo read >>"$FAKE/inventory.log"
[ -e "$FAKE/slow" ] && trap 'sleep 0.6' EXIT     # what it read is old by then
cat inventory.json 2>/dev/null || echo '{"_meta": {"hostvars": {}}, "all": {"children": ["ungrouped"]}}'
[ ! -e broken ]
"""
# Runs until $FAKE/hold is gone, as a playbook that takes its time.
PLAYBOOK = """#!/bin/sh
echo "$PWD: $*" >>"$FAKE/playbook.log"
echo $$ >"$FAKE/playbook.pid"
: >"$FAKE/calls"
while [ -e "$FAKE/hold" ]; do sleep 0.05; done
[ -s "$FAKE/calls" ] && cp "$FAKE/calls" "$FAKE/meanwhile"
echo; cat "$FAKE/output"; exit "$(cat "$FAKE/playbook.code")"
"""
RECAP = "PLAY RECAP *****\nsandbox-vm : ok=20 changed=4 unreachable=0 failed=%d skipped=9\n"

OPENER = """#!/bin/sh
echo "$*" >"$FAKE/opened.new"; mv "$FAKE/opened.new" "$FAKE/opened"
[ -e "$FAKE/no-browser" ] && exit 3
echo $$ >"$FAKE/browser.pid"
exec sleep 600
"""

READING = {
    "guest": {"load": 0.5, "cpus": 4, "uptime": 10.0, "memory_total": 100, "memory_used": 50,
              "disk_total": 100, "disk_used": 20},
    "projects": ["alpha", "my.app", "x", "x-editor", "../etc", "a b", 7],
    "containers": [
        {"name": "agentbox-alpha", "image": "localhost/agentbox:1", "started": 1, "memory": 5, "memory_max": 10,
         "cpu": 0.1, "cpu_max": 1.5, "pids": 3, "pids_max": 256, "Command": ["claude", "-p", "a secret prompt"]},
        {"name": "agentbox-alpha-editor"}, {"name": "agentbox-x-editor"}, {"name": "agentbox-alpha-shell"}, "junk"],
    "tmux": ["agentbox-my+app", ""],
    "yolo": ["alpha"],
    "squid": {"since": 1, "recent": [{"at": 2, "method": "CONNECT", "host": "<script>alert(1)</script>"}],
              "hosts": [{"host": "evil\u202e\x1b[31m.example", "count": 3}]},
    "bypasses": 4, "linked": True,
    "intercom": [{"at": 3, "event": "sent", "sender": "alpha", "to": "x", "text": "one\ntwo\x07"},
                 {"at": 2, "event": "up", "projects": ["alpha", "../etc", 7, "x"]}],
    "deployed": {"agentbox": "0.18.0"},
    "extra": "dropped",
    "boot": "0b1c",
    "updates": {"installer": True, "asked": True, "lists": 5, "extra": "dropped", "reboot": ["linux-image-amd64", 7],
                "found": {"pending": [{"name": "su\u202edo<b>", "old": "1", "new": "2", "origin": "Debian:13/stable"}, 3],
                          "others": [], "held": [{"name": "squid", "reason": "config"}]},
                "run": {"state": "done", "installed": ["tzdata", None], "message": None}},
}

# IBM's files, as published in @ibm/plex-mono@2.5.0.
FONTS = {
    "/plex-400.woff2": "e8993d946649b9d01abb1ed06d574b19d8ea3e66b5c3948602db335c44c18e56",
    "/plex-600.woff2": "b7acd05041ab65f3b7039e218ddd893065e11a07e85ea85019473152a51b6b7d",
}


def load():
    loader = importlib.machinery.SourceFileLoader("agentbox_web", SOURCE)
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("agentbox_web", loader))
    sys.dont_write_bytecode = True
    loader.exec_module(module)
    return module


def until(what, condition, seconds=10):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if result := condition():
            return result
        time.sleep(0.05)
    raise AssertionError(f"timed out: {what}")


class Site:
    """The server, and the stand-ins' directory."""

    def __init__(self, web, base, vm="sandbox-vm"):
        self.web, self.base = web, base
        self.collector = web.Collector("sandbox-vm", "agent", vm, f"{base}/work")
        self.server = web.Server(0, self.collector)
        self.port = self.server.server_port
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def request(self, path, method="GET", token=None, host=None, headers=(), data=b""):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.putrequest(method, path, skip_host=True)
        connection.putheader("Host", host or f"127.0.0.1:{self.port}")
        if token:
            connection.putheader("Authorization", f"Bearer {token}")
        for name, value in headers:
            connection.putheader(name, value)
        connection.endheaders(data or None)
        answer = connection.getresponse()
        body = answer.read()
        connection.close()
        return answer, body

    def act(self, name, origin=None, headers=(), token=None, data=b""):
        own = f"http://127.0.0.1:{self.port}"
        answer, body = self.request(f"/api/{name}", "POST", token=token or self.server.token,
                                    headers=[("Origin", origin or own), *headers,
                                             *([("Content-Length", str(len(data)))] if data else [])], data=data)
        return answer.status, body.decode()

    def ended(self):
        until("the action to end", lambda: self.collector.controls.last["state"] != "running")
        return self.collector.controls.last

    def status(self):
        answer, body = self.request("/api/status", token=self.server.token)
        assert answer.status == 200, answer.status
        return json.loads(body)

    def close(self):
        self.collector.close()
        self.server.shutdown()
        self.server.server_close()

    def calls(self):
        try:
            with open(f"{self.base}/ssh.log", encoding="utf-8") as handle:
                return handle.read().splitlines()
        except FileNotFoundError:
            return []


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def put(base, name, content, mode=0o644):
    path = f"{base}/{name}"
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    os.chmod(path, mode)


def test_http(site):
    token = site.server.token
    assert site.request("/api/status")[0].status == 401
    assert site.request("/api/status", token="wrong")[0].status == 401
    assert site.request("/api/status", token="w\xf6rng")[0].status == 401
    assert not site.calls(), "a refused request started the probe"
    for host in ("evil.example", "localhost:%d" % site.port, "127.0.0.1"):
        for path in ("/", "/api/status"):
            assert site.request(path, token=token, host=host)[0].status == 403, host
    for method in ("POST", "PUT", "DELETE", "HEAD", "OPTIONS"):
        assert site.request("/api/status", method, token=token)[0].status == 405, method
    for path in ("/x", "/api/status?x", "/../etc/passwd", "/app.js/"):
        assert site.request(path, token=token)[0].status == 404, path
    for path in ("/", "/app.js", "/app.css"):
        answer, body = site.request(path)
        assert answer.status == 200
        assert token.encode() not in body
        assert "default-src 'none'" in answer.headers["Content-Security-Policy"]
        assert "unsafe" not in answer.headers["Content-Security-Policy"]
        assert answer.headers["X-Content-Type-Options"] == "nosniff"
        assert answer.headers["Cache-Control"] == "no-store"
        assert answer.headers["Set-Cookie"] is None
        assert answer.headers["Access-Control-Allow-Origin"] is None
    for path, digest in FONTS.items():
        answer, body = site.request(path)
        assert answer.status == 200 and answer.headers["Content-Type"] == "font/woff2"
        assert hashlib.sha256(body).hexdigest() == digest, path
        assert f"url({path})" in site.web.STYLE
    assert "http" not in site.web.STYLE, "the page fetches something from elsewhere"
    for unsafe in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
        assert unsafe not in site.web.SCRIPT, unsafe


def actions(base):
    try:
        with open(f"{base}/actions.log", encoding="utf-8") as handle:
            return handle.read().splitlines()
    except FileNotFoundError:
        return []


def test_refused_actions(site):
    """Nothing but the page itself, with the token, triggers an action."""
    own = ("Origin", f"http://127.0.0.1:{site.port}")
    for name in site.web.ACTIONS:
        path = f"/api/{name}"
        assert site.request(path, "POST", headers=[own])[0].status == 401
        assert site.request(path, "POST", token="wrong", headers=[own])[0].status == 401
        assert site.request(path, "POST", token=site.server.token, host="evil.example", headers=[own])[0].status == 403
        assert site.request(path, "POST", token=site.server.token)[0].status == 403, "without an origin"
        for origin in ("null", "http://evil.example", "http://127.0.0.1:1", f"http://localhost:{site.port}"):
            assert site.act(name, origin)[0] == 403, origin
        for length in ("64", "-1", "+1", "x", "9999999"):
            assert site.act(name, headers=[("Content-Length", length)])[0] == 400, length
        assert site.act(name, headers=[("Content-Length", "0"), ("Content-Length", "2")])[0] == 400
        if name != "snapshot":
            assert site.act(name, data=b"x") == (400, "no body expected\n"), name
        assert site.act(name, headers=[("Transfer-Encoding", "chunked")])[0] == 400
        for method in ("GET", "PUT", "DELETE", "HEAD", "OPTIONS"):
            assert site.request(path, method, token=site.server.token, headers=[own])[0].status == 405, method
    for name in ("poweroff", "", "start/", "start?x", "../api/start", "status"):
        assert site.act(name)[0] == 405, name
    assert site.request("start", "POST", token=site.server.token, headers=[own])[0].status == 405
    # The VM is off: only a start fits.
    for name in ("stop", "restart", "check", "update"):
        assert site.act(name) == (409, "the VM is poweroff\n"), name
    assert not actions(site.base) and site.collector.controls.last is None


def test_code(web, base):
    """The one-time code gives the token once; a second use ends it."""
    said = []
    tell, web.tell = web.tell, said.append
    site = Site(web, base)
    own = ("Origin", f"http://127.0.0.1:{site.port}")

    def redeem(code, *headers, method="POST", host=None):
        answer, body = site.request("/api/open", method, host=host,
                                    headers=[("Authorization", f"Code {code}"), *(headers or [own])])
        return answer.status, body.decode()

    token = site.server.token
    for code in ("", "None", token):
        assert redeem(code)[0] == 401, "without a code"
    code = site.server.new_code()
    assert code != token
    for wrong in ("", "None", token, code[:-1], "w\xf6rng"):
        assert redeem(wrong)[0] == 401, wrong
    assert redeem(code, own, host="evil.example")[0] == 403
    assert redeem(code, ("Origin", "http://evil.example"))[0] == 403
    assert redeem(code, ("X-None", ""))[0] == 403, "without an origin"
    assert redeem(code, own, ("Content-Length", "2"))[0] == 400
    for method in ("GET", "PUT", "DELETE", "HEAD", "OPTIONS"):
        assert redeem(code, method=method)[0] == 405, method
    assert site.request("/api/status", token=code)[0].status == 401, "the code is no token"

    assert redeem(code) == (200, token), "a refused request used the code up"
    site.status()
    site.server.code_ends = 0       # late or not, a second use counts
    assert not said
    assert redeem(code)[0] == 409
    assert len(said) == 1 and "used twice" in said[0], said
    assert site.request("/api/status", token=token)[0].status == 401
    assert site.server.token not in said[0]
    assert redeem(code)[0] == 401 and len(said) == 1

    # Too late, and never used.
    token = site.server.token
    code = site.server.new_code()
    site.server.code_ends = 0
    assert redeem(code)[0] == 401 and site.server.token == token

    # No browser: the code goes, and the token too if somebody had the code.
    code = site.server.new_code()
    site.server.not_opened()
    assert redeem(code)[0] == 401 and site.server.token == token and len(said) == 2
    code = site.server.new_code()
    assert redeem(code)[0] == 200
    site.server.not_opened()
    assert site.server.token != token and len(said) == 3
    # A browser that ends badly later on is none of this.
    token = site.server.token
    assert redeem(site.server.new_code())[0] == 200
    site.server.code_ends = 0
    site.server.not_opened()
    assert site.server.token == token and len(said) == 3
    site.close()
    web.tell = tell


def test_open(base):
    """The script itself: what the browser gets, and when none is opened."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    bare = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    bare["AGENTBOX_WEB_PORT"] = str(port)
    opened, log = f"{base}/opened", f"{base}/web.log"

    def printed():
        with open(log, encoding="utf-8") as handle:
            return handle.read()

    def start(*args, **env):
        for name in ("opened", "browser.pid"):
            if os.path.exists(f"{base}/{name}"):
                os.unlink(f"{base}/{name}")
        with open(log, "w", encoding="utf-8") as handle:
            script = subprocess.Popen([sys.executable, SOURCE, *args], env={**bare, **env}, stderr=handle)
        until("the URL", lambda: "Ctrl-C ends it" in printed())
        return script, re.search(r"/#(\S+)", printed()).group(1)

    def end(script):
        script.send_signal(signal.SIGINT)
        assert script.wait(10) == 0

    for display in ("DISPLAY", "WAYLAND_DISPLAY"):
        script, token = start(**{display: ":7"})
        until("the browser", lambda: os.path.exists(f"{base}/browser.pid"))
        with open(opened, encoding="utf-8") as handle:
            url = handle.read().strip()
        assert re.fullmatch(rf"http://127\.0\.0\.1:{port}/#code=[\w-]{{43}}", url), url
        assert token not in url and url not in printed()
        with open(f"{base}/browser.pid", encoding="utf-8") as handle:
            pid = int(handle.read())
        end(script)
        assert alive(pid), "Ctrl-C ended the browser too"
        os.kill(pid, signal.SIGTERM)

    for args, env in ((("--no-open",), {"DISPLAY": ":7"}), ((), {}), ((), {"DISPLAY": ""})):
        script, _ = start(*args, **env)
        time.sleep(0.5)
        end(script)
        assert not os.path.exists(opened), (args, env)
        assert printed().count("\n") == 1, printed()

    put(base, "no-browser", "")
    script, _ = start(DISPLAY=":7")
    until("the hint", lambda: "no browser opened; open the URL" in printed())
    end(script)
    os.unlink(f"{base}/no-browser")

    for args, code in ((["-h"], 0), (["--open"], 2), (["--no-open", "x"], 2)):
        done = subprocess.run([sys.executable, SOURCE, *args], env=bare, stdout=subprocess.DEVNULL, timeout=10)
        assert done.returncode == code, args


def test_actions(web, base):
    if os.path.exists(f"{base}/overlap"):       # of the tests before, whose sites are closed
        os.unlink(f"{base}/overlap")
    put(base, "state", "poweroff")
    put(base, "boot", "before\n")
    put(base, "code", "0")
    site = Site(web, base)
    controls = site.collector.controls

    put(base, "broken", "")
    assert site.act("start")[0] == 202
    last = site.ended()
    assert last["state"] == "failed" and last["message"] == "VBoxManage: error: no <b>memory</b>", last
    os.unlink(f"{base}/broken")

    assert site.act("start")[0] == 202
    assert site.ended()["state"] == "done"
    assert site.act("start") == (409, "the VM is running\n")
    until("a reading", lambda: site.status()["reading"])

    assert site.act("restart")[0] == 202
    assert site.ended()["state"] == "done", controls.last
    assert site.act("check")[0] == 202
    assert site.ended()["state"] == "done"

    put(base, "errors", "Hit: x\nE: Could not resolve 'deb.debian.org'\nlast\n")
    put(base, "code", "100")
    assert site.act("check")[0] == 202
    assert site.ended()["message"] == "E: Could not resolve 'deb.debian.org'"
    put(base, "code", "255")
    assert site.act("update")[0] == 202
    assert "goes on without it" in site.ended()["message"]
    assert site.status()["control"]["state"] == "failed"

    # While an update runs on the VM, nothing else.
    reading = json.loads(json.dumps(READING))
    reading["updates"]["run"]["state"] = "running"
    put(base, "lines", json.dumps(reading) + "\n")
    site.collector.drop()
    until("the update", lambda: (r := site.status()["reading"]) and r["updates"]["run"]["state"] == "running")
    for name in ("stop", "restart", "check", "update"):
        assert site.act(name) == (409, "an update is running on the VM\n"), name
    put(base, "lines", json.dumps(READING) + "\n")
    site.collector.drop()
    until("its end", lambda: (r := site.status()["reading"]) and r["updates"]["run"]["state"] == "done")

    # A guest that does not shut down, and a second action meanwhile.
    put(base, "stuck", "")
    web.STOP_TIMEOUT = 1.5
    assert site.act("stop")[0] == 202
    assert site.act("restart") == (409, "another action is running\n")
    last = site.ended()
    assert last["state"] == "failed" and last["hint"] == "VBoxManage controlvm sandbox-vm poweroff", last
    os.unlink(f"{base}/stuck")
    assert site.act("stop")[0] == 202
    assert site.ended()["state"] == "done"
    assert until("off", lambda: site.status()["virtualbox"]["state"] == "poweroff")

    # Another program has the VM locked, for a moment or for good.
    put(base, "locked", "x\nx\n")
    before = len(actions(base))
    assert site.act("start")[0] == 202
    assert site.ended()["state"] == "done"
    assert len(actions(base)) == before + 3
    put(base, "state", "poweroff")
    put(base, "locked", "x\n" * 99)
    web.LOCK_TIMEOUT = 1.5
    assert site.act("start")[0] == 202
    last = site.ended()
    assert last["state"] == "failed" and "already locked by a session" in last["message"], last
    os.unlink(f"{base}/locked")
    assert not os.path.exists(f"{base}/overlap"), "two VBoxManage commands at once"

    done = actions(base)
    assert done[:3] == ["startvm sandbox-vm --type headless"] * 2 + [web.REMOTE["boot"]], done
    assert set(done) <= {*web.REMOTE.values(), "startvm sandbox-vm --type headless",
                         "controlvm sandbox-vm acpipowerbutton"}, done
    site.close()


def test_script(web, base):
    """The page's script parses. Only where Node is installed."""
    if not shutil.which("node"):
        print("no node: the page's script is not checked")
        return
    put(base, "app.js", web.SCRIPT)
    subprocess.run(["node", "--check", f"{base}/app.js"], check=True)


def test_updates(web):
    """What the probe makes of apt's and unattended-upgrade's output."""
    probe = {"__name__": "probe"}
    exec(compile(web.PROBE, "probe", "exec"), probe)   # pylint: disable=exec-used
    out = """Reading package lists...
The following packages have been kept back:
  podman
  crun
The following packages will be upgraded:
  sudo tzdata
Inst sudo [1.9-3+deb13u5] (1.9-3+deb13u9 Debian:13.8/stable, Debian-Security:13/stable-security [amd64]) []
Inst linux-image-6.12-amd64 (6.12-1 Debian-Security:13/stable-security [amd64])
Inst tzdata [2026a] (2026f Debian:13-updates/stable-updates [all])
Inst curl [8.14] (8.23 Debian Backports:13/stable-backports [amd64])
Inst tool [1] (2 vendor.example:1/any [amd64])
Conf sudo (1.9-3+deb13u9 Debian:13.8/stable [amd64])
"""
    ours, others, kept = probe["pending"](out, True)
    assert [u["name"] for u in ours] == ["sudo", "linux-image-6.12-amd64", "tzdata"], ours
    assert ours[0]["old"] == "1.9-3+deb13u5" and ours[0]["new"] == "1.9-3+deb13u9" and ours[1]["old"] is None
    assert [u["name"] for u in others] == ["curl", "tool"] and kept == ["podman", "crun"]
    ours, others, _ = probe["pending"](out, False)
    assert "tzdata" in [u["name"] for u in others], "stable-updates without the role's line"
    log = ("Starting unattended upgrades script\nPackage old has conffile prompt and needs to be upgraded manually\n"
           "Starting unattended upgrades script\nPackage squid has conffile prompt and needs to be upgraded manually\n")
    assert probe["asks"](log) == ["squid"] and probe["asks"]("") == []
    begin, run = "agentbox-web: update begins\n", probe["update_run"]
    assert run("", False) is None and run("", True)["state"] == "running"
    ended = begin + "Packages that will be upgraded: sudo tzdata\nagentbox-web: update ends 0\n"
    assert run(ended, False) == {"state": "done", "installed": ["sudo", "tzdata"]}
    assert run(ended + begin, True) == {"state": "running", "installed": []}
    assert run(ended + begin, False)["state"] == "interrupted"
    failed = run(begin + "E: Failed to fetch x\nW: old\nagentbox-web: update ends 100\n", False)
    assert failed["state"] == "failed" and failed["message"] == "E: Failed to fetch x", failed


    held = ("Package squid has conffile prompt and needs to be upgraded manually\n"
            "failed to read deb file /x/mirrors_debian.list (E:Invalid archive signature)\n")
    ran = begin + held + "Packages that will be upgraded: sudo\nAll upgrades installed\nagentbox-web: update ends 1\n"
    assert run(ran, False) == {"state": "held", "installed": ["sudo"]}, run(ran, False)
    assert run(begin + held + "No packages found\nagentbox-web: update ends 0\n", False)["state"] == "held"
    ran = begin + held + "Packages that will be upgraded: squid sudo\nPackage squid is blacklisted.\nagentbox-web: update ends 1\n"
    assert run(ran, False) == {"state": "held", "installed": ["sudo"]}, run(ran, False)
    ran = begin + held + "dpkg: error processing sudo\nagentbox-web: update ends 1\n"
    assert run(ran, False)["message"] == "dpkg: error processing sudo"


def test_off(site):
    status = until("VirtualBox", lambda: (s := site.status())["virtualbox"] and s)
    assert status["virtualbox"]["state"] == "poweroff"
    assert status["virtualbox"]["snapshots"] == [
        {"name": "base", "baseline": True, "current": False, "more": []},
        {"name": "pre", "baseline": False, "current": True, "more": [False]}]
    # VirtualBox's list of a tree: the root with three children, the first with two.
    put(site.base, "snapshots", "".join(
        f'SnapshotName{key}="{name}"\nSnapshotUUID{key}="{name}"\n' for key, name in (
            ("", "root"), ("-1", "a"), ("-1-1", "a1"), ("-1-1-1", "a11"), ("-1-2", "a2"), ("-2", "b"), ("-3", "c")))
        + 'CurrentSnapshotUUID="a2"\n')
    found = until("the tree", lambda: (s := site.status()["virtualbox"]["snapshots"]) and len(s) == 7 and s)
    tree = {s["name"]: s["more"] for s in found}
    assert tree == {"root": [], "a": [True], "a1": [True, True], "a11": [True, True, False], "a2": [True, False],
                    "b": [True], "c": [False]}, tree
    os.unlink(f"{site.base}/snapshots")
    time.sleep(0.5)
    assert not site.calls(), "ssh although the VM is off"
    assert status["reading"] is None


def test_reading(site):
    put(site.base, "state", "running")
    status = until("a reading", lambda: (s := site.status())["reading"] and s["installed"] and s)
    assert status["installed"] == "0.18.0"
    reading = status["reading"]
    projects = {p["name"]: p for p in reading["projects"]}
    assert list(projects) == ["alpha", "my.app", "x", "x-editor"], list(projects)
    assert [c["kind"] for c in projects["alpha"]["containers"]] == ["session", "editor", "shell"]
    assert [c["kind"] for c in projects["x-editor"]["containers"]] == ["session"]
    assert projects["alpha"]["yolo"] and not projects["x"]["yolo"]
    assert projects["my.app"]["tmux"] and not projects["alpha"]["tmux"]
    assert reading["squid"]["recent"][0]["host"] == "<script>alert(1)</script>"
    assert reading["squid"]["hosts"][0]["host"] == "evil[31m.example"
    assert reading["intercom"][0]["text"] == "one\ntwo" and reading["intercom"][0]["projects"] == []
    assert reading["intercom"][1]["event"] == "up" and reading["intercom"][1]["projects"] == ["alpha", "x"]
    updates = reading["updates"]
    assert updates["found"]["pending"][0]["name"] == "sudo<b>" and updates["reboot"] == ["linux-image-amd64"]
    assert updates["found"]["held"] == [{"name": "squid", "reason": "config"}] and "extra" not in updates
    assert updates["run"]["installed"] == ["tzdata"]
    assert "extra" not in reading and "secret prompt" not in json.dumps(status)

    calls = site.calls()
    assert len(calls) == 1, calls
    for option in ("BatchMode=yes", "ForwardAgent=no", "ClearAllForwardings=yes", "-- sandbox-vm exec sudo -n"):
        assert option in calls[0], option
    with open(f"{site.base}/ssh.stdin", encoding="utf-8") as handle:
        compile(handle.read(), "probe", "exec")


def test_idle(site):
    pid = int(site.calls()[-1].split()[0])
    assert alive(pid)
    site.web.IDLE = 0.5
    until("the idle probe to end", lambda: not alive(pid))
    site.web.IDLE = 60
    until("a new probe", lambda: site.status()["reading"])
    assert len(site.calls()) == 2
    pid = int(site.calls()[-1].split()[0])
    site.close()
    until("the probe to end with the server", lambda: not alive(pid))


def test_bad_lines(web, base):
    """Whatever the VM sends, the server answers and says what is wrong."""
    put(base, "state", "running")
    for line, message in (
        ("not json\n", "something other"),
        ("[1]\n", "something other"),
        ("[" * 100000 + "\n", "something other"),
        ("x" * (web.MAX_LINE + 10) + "\n", "too long"),
        ('{"error": "no account agent on the VM"}\n', "no account agent"),
    ):
        put(base, "lines", line)
        site = Site(web, base)
        status = until(message, lambda: (s := site.status())["probe"]["error"] and s)
        assert message in status["probe"]["error"], status["probe"]["error"]
        assert status["reading"] is None
        site.close()
    put(base, "lines", "")
    put(base, "end", "")
    site = Site(web, base)
    status = until("ssh's message", lambda: (s := site.status())["probe"]["error"] and s)
    assert "Permission denied" in status["probe"]["error"]
    site.close()
    os.unlink(f"{base}/end")


def test_check(web):
    """Wrong types become None or go; nothing raises."""
    junk = [None, True, -1, float("nan"), float("inf"), 10 ** 400, "x", [], {}, [None], [[]], {"a": 1}, [{"at": "x"}]]
    for key in READING:
        for value in junk:
            json.dumps(web.check({**READING, key: value}), allow_nan=False)
    for key in ("squid", "containers", "intercom"):
        for value in junk:
            raw = json.loads(json.dumps(READING))
            entry = raw[key] if isinstance(raw[key], dict) else raw[key][0]
            for name in entry:
                json.dumps(web.check({**raw, key: {**entry, name: value} if key == "squid"
                                      else [{**entry, name: value}]}), allow_nan=False)
    for value in junk:
        event = web.check({**READING, "intercom": [{"event": "up", "projects": value}]})["intercom"][0]
        assert event["projects"] == [], event
    for key in READING["updates"]:
        for value in junk:
            json.dumps(web.check({**READING, "updates": {**READING["updates"], key: value}}), allow_nan=False)
    empty = web.check({})
    assert empty["updates"] is None
    assert empty["projects"] is None and empty["squid"] is None and empty["bypasses"] is None


def test_probe(web, base):
    """The probe's own parsing, without the VM."""
    probe = {"__name__": "probe"}
    exec(compile(web.PROBE, "probe", "exec"), probe)   # pylint: disable=exec-used
    log = f"{base}/access.log"
    line = "1734870000.123      0 192.168.56.20 {} 3900 {} {} - HIER_NONE/- text/html\n"
    put(base, "access.log",
        line.format("TCP_TUNNEL/200", "CONNECT", "api.anthropic.com:443")
        + line.format("TCP_DENIED/403", "CONNECT", "example.com:443")
        + line.format("TCP_DENIED/403", "GET", "http://user:pw@evil.example/?secret=1") + "garbage\n\n")
    squid = probe["Squid"](log)
    first = squid.read()
    assert [r["host"] for r in first["recent"]] == ["evil.example", "example.com:443"], first
    assert first["since"] == 1734870000.123
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(line.format("TCP_DENIED/403", "CONNECT", "example.com:443")[:-20])
    assert len(squid.read()["recent"]) == 2, "half a line counted"
    with open(log, "a", encoding="utf-8") as handle:
        handle.write("\n")
    assert squid.read()["hosts"][0] == {"host": "example.com:443", "count": 2}
    os.rename(log, log + ".1")
    put(base, "access.log", line.format("TCP_DENIED/403", "CONNECT", "new.example:443"))
    assert squid.read()["recent"][0]["host"] == "new.example:443", "log rotation"
    assert probe["Squid"](f"{base}/none").read() is None


def test_find_host(web, base):
    work = f"{base}/inventories"
    os.mkdir(work)

    def find(vm="sandbox-vm", **groups):
        meta = groups.pop("meta", {})
        put(work, "inventory.json", json.dumps({"_meta": {"hostvars": meta}, **groups}))
        return web.find_host(work, vm)

    assert "no host" in web.find_host(work, "sandbox-vm")[1]
    assert find(agent_sandbox={"hosts": ["sandbox-vm", "b"]}) == ("sandbox-vm", None, [])
    assert find(agent_sandbox={"children": ["x", "agent_sandbox"]}, x={"hosts": ["sandbox-vm"]})[0] == "sandbox-vm"
    assert "no host" in find(all={"hosts": ["sandbox-vm"]})[1]
    named = {"a": {"vm_name": "sandbox-vm"}, "sandbox-vm": {"vm_name": "other"}, "c": {"vm_name": "{{ x }}"}}
    assert find(meta=named, agent_sandbox={"hosts": ["a", "sandbox-vm", "c"]}) == ("a", None, [])
    named["b"] = {"vm_name": "sandbox-vm"}
    assert "more than one" in find(meta=named, agent_sandbox={"hosts": ["a", "b"]})[1]
    assert "pattern" in find("a:b", agent_sandbox={"hosts": ["a:b"]})[1]
    for given, pinned in ((["a", "a", ""], ["a"]), ([2026, "b"], ["2026", "b"]), ([], []), (None, None), ("a", None),
                          ("{{ x }}", None), (["a", "{{ x }}"], None), (["{% x %}"], None),
                          ([{"__ansible_vault": "x"}], None), ([["a"]], None)):
        found = find(meta={"a": {"vm_name": "sandbox-vm", "snapshot_pinned": given}}, agent_sandbox={"hosts": ["a"]})
        assert found == ("a", None, pinned), (given, found)
    for broken in ({"agent_sandbox": []}, {"agent_sandbox": {"hosts": 7}}):
        assert "gave no inventory" in find(**broken)[1]
    put(work, "inventory.json", "nonsense")
    assert "gave no inventory" in web.find_host(work, "sandbox-vm")[1]
    put(work, "broken", "")
    assert "could not read" in web.find_host(work, "sandbox-vm")[1]


def test_playbook_failure(web):
    why = web.playbook_failure
    assert why("x\n" + RECAP % 0) is None
    assert why("x\n") == why("") == "the playbook did not run to its end"
    assert why('\nfatal: [a]: FAILED! => {"msg": "did not power off"}\n\n' + RECAP % 1) == "did not power off"
    assert why('\nfatal: [a]: FAILED! => {"msg": "non-zero return code", "stderr": "0%\\nVBoxManage: error: no"}\n') \
        == "VBoxManage: error: no"
    assert why('\nfatal: [a]: FAILED! => broken\n') == "a task failed"
    assert why("\nERROR! the playbook: x could not be found\n") == "the playbook: x could not be found"


def test_snapshot(web, base):
    work, log = f"{base}/work", f"{base}/work/{web.SNAPSHOT_LOG}"
    command = f"{work}: tutner.agent_sandbox.snapshot --limit sandbox-vm -e snapshot_action=take"
    put(base, "state", "running")
    put(base, "output", RECAP % 0)
    put(base, "playbook.code", "0")
    put(work, web.SNAPSHOT_LOG, "the run before\n")

    def played():
        try:
            with open(f"{base}/playbook.log", encoding="utf-8") as handle:
                return handle.read().splitlines()
        except FileNotFoundError:
            return []

    # Without the VM in the inventory, only the snapshot is refused.
    site = Site(web, base)
    until("the inventory", lambda: site.status()["ansible"])
    assert site.status()["ansible"]["host"] is None and site.status()["ansible"]["pinned"] is None
    code, message = site.act("snapshot")
    assert code == 409 and "no host for the VM sandbox-vm" in message and work in message, message
    put(work, "inventory.json", json.dumps({"_meta": {"hostvars": {}}, "agent_sandbox": {"hosts": ["sandbox-vm"]}}))

    for name in (b"a b", b"a'b", b'a"b', b"{{x}}", b"-x", b".x", b"a\n", b"a=b", b"a/b", "\xe4".encode(), b"\xff", b"\0",
                 b"123e4567-e89b-12d3-a456-426614174000", b"base", b"pre"):
        code, message = site.act("snapshot", data=name)
        assert code == 409, (name, message)
    assert site.act("snapshot", data=b"x" * 64) == (400, "a name of up to 63 characters expected\n")
    assert not played() and site.collector.controls.last is None

    assert site.act("snapshot")[0] == 202
    assert site.ended()["state"] == "done", site.collector.controls.last
    assert site.status()["ansible"] == {"directory": work, "host": "sandbox-vm", "error": None, "pinned": []}
    assert os.stat(log).st_mode & 0o777 == 0o600
    with open(log, encoding="utf-8") as handle:
        assert "the run before" not in handle.read()
    for name in (b"x" * 63, b"pre-session.2_A"):
        assert site.act("snapshot", data=name)[0] == 202
        assert site.ended()["state"] == "done"
    assert played() == [command, f"{command} -e snapshot_name={'x' * 63}", f"{command} -e snapshot_name=pre-session.2_A"]

    # A changed pin shows without an action; nothing else of the inventory does.
    put(work, "inventory.json", json.dumps({
        "_meta": {"hostvars": {"sandbox-vm": {"snapshot_pinned": ["base", "gone"], "token": "a secret"}}},
        "agent_sandbox": {"hosts": ["sandbox-vm"]}}))
    web.INVENTORY_AGE = 0.2
    until("the pins", lambda: site.status()["ansible"]["pinned"] == ["base", "gone"])
    web.INVENTORY_AGE = 60
    assert "a secret" not in json.dumps(site.status())

    # Nor does it wait for that when the page asks, as a reload does.
    def reads():
        with open(f"{base}/inventory.log", encoding="utf-8") as handle:
            return len(handle.readlines())

    def pin(name):
        put(work, "inventory.json", json.dumps({"_meta": {"hostvars": {"sandbox-vm": {"snapshot_pinned": [name]}}},
                                                "agent_sandbox": {"hosts": ["sandbox-vm"]}}))

    def reload():
        answer, body = site.request("/api/status?inventory", token=site.server.token)
        assert answer.status == 200 and json.loads(body)["finding"], body

    assert site.request("/api/status?inventory")[0].status == 401
    until("the last read", lambda: not site.status()["finding"])
    before = reads()
    pin("one")
    time.sleep(0.5)
    assert site.status()["ansible"]["pinned"] == ["base", "gone"] and reads() == before, "read without being asked"
    put(base, "slow", "")
    reload()
    until("a read", lambda: reads() == before + 1)
    time.sleep(0.2)
    pin("two")          # the read under way has missed it
    for _ in range(5):
        reload()
    until("the new pin", lambda: site.status()["ansible"]["pinned"] == ["two"])
    until("the end", lambda: not site.status()["finding"])
    assert reads() == before + 2, "five reloads, one more read"
    os.unlink(f"{base}/slow")

    # While it runs: nothing else, and no question to VirtualBox.
    put(base, "hold", "")
    assert site.act("snapshot")[0] == 202
    until("the playbook", lambda: len(played()) == 4)
    assert site.act("stop") == (409, "another action is running\n")
    time.sleep(0.5)
    assert site.status()["control"]["state"] == "running"
    os.unlink(f"{base}/hold")
    assert site.ended()["state"] == "done"
    assert not os.path.exists(f"{base}/meanwhile"), "VBoxManage while the playbook ran"

    # It failed, and left the VM off.
    put(base, "hold", "")
    put(base, "output", '\nfatal: [sandbox-vm]: FAILED! => {"msg": "no <b>space</b>"}\n' + RECAP % 1)
    put(base, "playbook.code", "2")
    assert site.act("snapshot")[0] == 202
    until("the playbook", lambda: len(played()) == 5)
    put(base, "state", "poweroff")
    os.unlink(f"{base}/hold")
    last = site.ended()
    assert last["state"] == "failed" and last["hint"] == f"less {log}", last
    assert last["message"] == "no <b>space</b>. The VM is off now: Start starts it.", last
    assert site.act("snapshot")[0] == 202, "the VM is off, which fits too"
    assert site.ended()["message"] == "no <b>space</b>.", site.collector.controls.last

    # An update on the VM, and states that do not fit.
    put(base, "state", "saved")
    assert site.act("snapshot") == (409, "the VM is saved\n")
    put(base, "state", "running")
    reading = json.loads(json.dumps(READING))
    reading["updates"]["run"]["state"] = "running"
    put(base, "lines", json.dumps(reading) + "\n")
    site.collector.drop()
    until("the update", lambda: (r := site.status()["reading"]) and r["updates"]["run"]["state"] == "running")
    assert site.act("snapshot") == (409, "an update is running on the VM\n")
    put(base, "lines", json.dumps(READING) + "\n")
    site.close()

    # The script ended in the middle: the playbook goes on, the next one finds it.
    put(base, "hold", "")
    put(base, "output", RECAP % 0)
    put(base, "playbook.code", "0")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    said = f"{base}/snapshot-web.log"
    with open(said, "w", encoding="utf-8") as handle:
        script = subprocess.Popen([sys.executable, SOURCE, "--no-open"], stderr=handle, start_new_session=True, env={
            **os.environ, "AGENTBOX_WEB_PORT": str(port), "AGENTBOX_DIR": work})

    def told():
        with open(said, encoding="utf-8") as handle:
            return handle.read()

    until("the URL", lambda: "Ctrl-C ends it" in told())
    before = len(played())
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    connection.request("POST", "/api/snapshot", headers={
        "Origin": f"http://127.0.0.1:{port}", "Authorization": "Bearer " + re.search(r"/#(\S+)", told()).group(1)})
    assert connection.getresponse().status == 202
    connection.close()
    until("the playbook", lambda: len(played()) == before + 1)
    os.killpg(script.pid, signal.SIGINT)        # as Ctrl-C does, to all in the terminal
    assert script.wait(10) == 0
    assert f"goes on without this; its output is in {log}" in told(), told()
    with open(f"{base}/playbook.pid", encoding="utf-8") as handle:
        assert alive(int(handle.read()))
    site = Site(web, base)
    assert site.act("stop") == (409, "another action is running\n")
    control = site.status()["control"]
    assert control["action"] == "snapshot" and time.time() - control["at"] < 20, control
    time.sleep(0.5)
    os.unlink(f"{base}/hold")
    assert site.ended()["state"] == "done", site.collector.controls.last
    assert not os.path.exists(f"{base}/meanwhile"), "VBoxManage while the playbook ran"
    until("a reading", lambda: site.status()["reading"])
    site.close()


def main():
    web = load()
    web.INTERVAL, web.RETRY = 0.1, 0.2
    with tempfile.TemporaryDirectory() as base:
        os.mkdir(f"{base}/bin")
        os.mkdir(f"{base}/work")
        for name, content in (("ssh", SSH), ("VBoxManage", VBOX), ("ansible-galaxy", GALAXY),
                              ("xdg-open", OPENER), ("ansible-inventory", INVENTORY), ("ansible-playbook", PLAYBOOK)):
            put(base, f"bin/{name}", content, 0o755)
        os.environ["PATH"] = f"{base}/bin:{os.environ['PATH']}"
        os.environ["FAKE"] = base
        put(base, "state", "poweroff")
        put(base, "lines", json.dumps(READING) + "\n")

        test_check(web)
        test_probe(web, base)
        test_updates(web)
        test_script(web, base)
        test_find_host(web, base)
        test_playbook_failure(web)
        site = Site(web, base)
        test_http(site)
        test_off(site)
        test_refused_actions(site)
        test_code(web, base)
        test_open(base)
        test_reading(site)
        test_idle(site)
        test_bad_lines(web, base)
        put(base, "lines", json.dumps(READING) + "\n")
        test_actions(web, base)
        test_snapshot(web, base)
    print("ok")


if __name__ == "__main__":
    main()
