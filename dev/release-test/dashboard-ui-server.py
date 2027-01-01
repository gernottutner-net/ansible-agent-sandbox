#!/usr/bin/env python3
"""Runs agentbox-web with the stand-ins of its tests and made-up data.

    dashboard-ui-server.py <seconds>

Started by dashboard-ui.sh. Prints the page's URL and the directory of the
stand-ins, which also holds the URL with a one-time code, in onetime.
"""
import importlib.util
import json
import os
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GIB, MIB = 2 ** 30, 2 ** 20
NOW = time.time()
VERSION = "0.26.0"


def load_tests():
    spec = importlib.util.spec_from_file_location(
        "tests", os.path.join(HERE, "..", "tests", "test-agentbox-web.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def adapt(script, *changes):
    """A stand-in with other values; fails if the tests no longer have the old ones."""
    for old, new in changes:
        assert old in script, old
        script = script.replace(old, new)
    return script


def container(name, image, age, memory, memory_max, cpu, cpu_max, pids):
    return {"name": "agentbox-" + name, "image": "localhost/" + image, "started": int(NOW - age),
            "memory": memory * MIB, "memory_max": memory_max * GIB, "cpu": cpu, "cpu_max": cpu_max,
            "pids": pids, "pids_max": 256}


def refused(age, host):
    return {"at": NOW - age, "method": "CONNECT", "host": host}


def message(age, sender, to, text):
    return {"at": NOW - age, "event": "sent", "sender": sender, "to": to, "text": text}


READING = {
    "guest": {"load": 1.34, "cpus": 4, "uptime": 9e3,
              "memory_total": int(5.8 * GIB), "memory_used": int(2.6 * GIB),
              "disk_total": int(39.2 * GIB), "disk_used": int(11.7 * GIB)},
    "projects": ["api", "docs", "webshop"],
    "tmux": ["agentbox-api", "agentbox-webshop"],
    "yolo": [],
    "containers": [
        container("api", "agentbox:0.10.0", 2900, 467, 2, .31, 1.5, 23),
        container("api-editor", "agentbox-editor:0.1.0", 2900, 131, 1, .01, 1, 21),
        container("webshop", "agentbox:0.10.0", 5400, 812, 2, .94, 1.5, 41),
        container("webshop-editor", "agentbox-editor:0.1.0", 5400, 214, 1, .03, 1, 29),
        container("webshop-shell", "agentbox:0.10.0", 5400, 3, 2, 0, 1.5, 2),
    ],
    "squid": {
        "since": NOW - 14300,
        "recent": [refused(140, "example.com:443"), refused(1250, "telemetry.example.net:443"),
                   refused(1251, "telemetry.example.net:443"), refused(2630, "cdn.example.org:443")],
        "hosts": [{"host": "telemetry.example.net:443", "count": 14},
                  {"host": "cdn.example.org:443", "count": 3},
                  {"host": "example.com:443", "count": 1}],
    },
    "bypasses": 2,
    "linked": True,
    "intercom": [
        message(320, "webshop", "api", "Works, the cart shows the new total. Thanks!"),
        message(610, "api", "webshop", 'Done: GET /cart now returns "total" as a number. The tests pass.'),
        message(980, "webshop", "api",
                'The cart endpoint returns "total" as a string. Can you make it a number?'),
        {"at": NOW - 14400, "event": "up", "projects": ["api", "webshop"]},
    ],
    "deployed": {role: VERSION for role in ("agentbox", "egress_proxy", "podman", "vm_updates")},
    "boot": "x",
    "updates": {
        "installer": True, "asked": True, "lists": NOW - 7200,
        "reboot": ["linux-image-6.12.130+deb13-amd64"], "run": None,
        "found": {
            "pending": [{"name": "sudo", "old": "1.9.16p2-3+deb13u5", "new": "1.9.16p2-3+deb13u9"},
                        {"name": "tzdata", "old": "2026e-0+deb13u1", "new": "2026f-0+deb13u1"}],
            "held": [{"name": "squid", "reason": "config"}],
            "others": [],
        },
    },
}


def main():
    tests = load_tests()
    web = tests.load()
    web.INTERVAL = web.RETRY = 1
    web.INVENTORY_AGE = 3600    # so that only the page can ask for it
    base = tempfile.mkdtemp(dir=os.environ["S"])
    os.mkdir(base + "/bin")
    stand_ins = {
        # readings that go on, and a failing command that takes a moment
        "ssh": adapt(tests.SSH,
                     ('cat "$FAKE/lines"\n', 'while :; do cat "$FAKE/lines"; sleep 1; done\n'),
                     ('cat "$FAKE/errors"', 'sleep 2; cat "$FAKE/errors"')),
        "VBoxManage": adapt(tests.VBOX,
                            ("memory=4096", "memory=6144"),
                            ("2026-12-21T21:33:02",
                             time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(NOW - 9000)))),
        "ansible-inventory": tests.INVENTORY,
        # a snapshot that takes a moment
        "ansible-playbook": adapt(tests.PLAYBOOK, ('while [ -e "$FAKE/hold" ]; do sleep 0.05; done', "sleep 2")),
        "ansible-galaxy": adapt(tests.GALAXY, ("0.18.0", VERSION)),
    }
    for name, script in stand_ins.items():
        tests.put(base, "bin/" + name, script, 0o755)
    os.mkdir(base + "/work")
    tests.put(base, "work/inventory.json",
              json.dumps({"_meta": {"hostvars": {"sandbox-vm": {"snapshot_pinned": ["before-upgrade"]}}},
                          "agent_sandbox": {"hosts": ["sandbox-vm"]}}))
    # As after a restore of base and another take: the pinned one on a branch of its own.
    tests.put(base, "snapshots", "".join(
        f'SnapshotName{key}="{name}"\nSnapshotUUID{key}="{name}"\n'
        for key, name in (("", "base"), ("-1", "before-upgrade"), ("-2", "new-cart")))
        + 'CurrentSnapshotUUID="new-cart"\n')
    os.environ["PATH"] = base + "/bin:" + os.environ["PATH"]
    os.environ["FAKE"] = base
    for name, content in (("lines", json.dumps(READING) + "\n"), ("state", "running"), ("boot", "a"), ("code", "0"),
                          ("output", tests.RECAP % 0), ("playbook.code", "0")):
        tests.put(base, name, content)

    text = web.text     # the pictures name a directory like a user's
    web.text = lambda value, *rest, **named: text(
        "/home/you/sandbox" if value == base + "/work" else value, *rest, **named)
    site = tests.Site(web, base)
    web.CODE_TIMEOUT = 600
    page = f"http://127.0.0.1:{site.port}/#"
    tests.put(base, "onetime", page + "code=" + site.server.new_code())
    print(page + site.server.token, base, flush=True)
    time.sleep(int(sys.argv[1]))
    site.close()


main()
