#!/usr/bin/env python3
"""Tests of examples/agentbox-web, with no VM and no VirtualBox.

    python3 dev/test-agentbox-web.py

Runs the server in this process, with stand-ins for ssh, VBoxManage and
ansible-galaxy on PATH. See dev/linting.md, "The dashboard".
"""
import hashlib
import http.client
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
import threading
import time

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples", "agentbox-web")

SSH = """#!/bin/sh
echo "$$ $*" >>"$FAKE/ssh.log"
cat >"$FAKE/ssh.stdin"
cat "$FAKE/lines"
[ -e "$FAKE/end" ] && { echo "Permission denied (publickey)." >&2; exit 255; }
exec sleep 600
"""
VBOX = """#!/bin/sh
case $1 in
  showvminfo) printf 'name="sandbox-vm"\\nmemory=4096\\ncpus=4\\nVMState="%s"\\nVMStateChangeTime="2026-12-21T21:33:02.000000000"\\n' "$(cat "$FAKE/state")" ;;
  snapshot) printf 'SnapshotName="base"\\nSnapshotUUID="a"\\nSnapshotName-1="pre"\\nSnapshotUUID-1="b"\\nCurrentSnapshotUUID="b"\\n' ;;
esac
"""
GALAXY = """#!/bin/sh
# As the real one: it refuses a locale that is not UTF-8.
case $LC_ALL in *UTF-8) ;; *) exit 1 ;; esac
echo '{"/x": {"tutner.agent_sandbox": {"version": "0.18.0"}}}'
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
    "intercom": [{"at": 3, "event": "sent", "sender": "alpha", "to": "x", "text": "one\ntwo\x07"}],
    "deployed": {"agentbox": "0.18.0"},
    "extra": "dropped",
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

    def __init__(self, web, base):
        self.web, self.base = web, base
        self.collector = web.Collector("sandbox-vm", "agent", "sandbox-vm")
        self.server = web.Server(0, self.collector)
        self.port = self.server.server_port
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def request(self, path, method="GET", token=None, host=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.putrequest(method, path, skip_host=True)
        connection.putheader("Host", host or f"127.0.0.1:{self.port}")
        if token:
            connection.putheader("Authorization", f"Bearer {token}")
        connection.endheaders()
        answer = connection.getresponse()
        body = answer.read()
        connection.close()
        return answer, body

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


def test_off(site):
    status = until("VirtualBox", lambda: (s := site.status())["virtualbox"] and s)
    assert status["virtualbox"]["state"] == "poweroff"
    assert status["virtualbox"]["snapshots"] == [
        {"name": "base", "baseline": True, "current": False},
        {"name": "pre", "baseline": False, "current": True}]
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
    assert reading["intercom"][0]["text"] == "one\ntwo"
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
    empty = web.check({})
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


def main():
    web = load()
    web.INTERVAL, web.RETRY = 0.1, 0.2
    with tempfile.TemporaryDirectory() as base:
        os.mkdir(f"{base}/bin")
        for name, content in (("ssh", SSH), ("VBoxManage", VBOX), ("ansible-galaxy", GALAXY)):
            put(base, f"bin/{name}", content, 0o755)
        os.environ["PATH"] = f"{base}/bin:{os.environ['PATH']}"
        os.environ["FAKE"] = base
        put(base, "state", "poweroff")
        put(base, "lines", json.dumps(READING) + "\n")

        test_check(web)
        test_probe(web, base)
        site = Site(web, base)
        test_http(site)
        test_off(site)
        test_reading(site)
        test_idle(site)
        test_bad_lines(web, base)
    print("ok")


if __name__ == "__main__":
    main()
