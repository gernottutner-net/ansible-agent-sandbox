#!/usr/bin/env python3
"""Compares what agentbox-web shows with rt-vm's own data, then ends it.

    dashboard.py <run's directory> <pid of agentbox-web>

Started by dashboard.sh. Leaves a picture of the page in dashboard.png.
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

S, PID = sys.argv[1], int(sys.argv[2])
failures = 0

# Sends a message each way through the peer broker's sockets, on rt-vm as agent.
MESSAGES = '''
import json, socket
def connect(project):
    s = socket.socket(socket.AF_UNIX)
    s.connect("/run/agentbox-peer/%s/peer.sock" % project)
    s.settimeout(5)
    return s, s.makefile("r")
def send(s, f, to, text):
    call = {"name": "send", "arguments": {"to": to, "text": text}}
    s.sendall((json.dumps({"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": call}) + "\\n").encode())
    while True:
        m = json.loads(f.readline())
        if m.get("id") == 7:
            return m["result"]["content"][0]["text"]
a, b = connect("dl-a"), connect("dl-b")
print(send(*a, "dl-b", "rt <b>one</b>"), send(*b, "dl-a", "rt two"))
'''


def ok(name, condition, detail=""):
    global failures
    failures += not condition
    print("ok  " if condition else "FAIL", name, detail)


def vm(command, **kwargs):
    return subprocess.run(["ssh", "rt-vm", command], capture_output=True, text=True, timeout=40, **kwargs)


def url():
    for _ in range(40):
        with open(S + "/dashboard.log") as f:
            m = re.search(r"(http://127\.0\.0\.1:\d+)/#(\S+)", f.read())
        if m:
            return m.groups()
        time.sleep(.25)
    sys.exit("FAIL agentbox-web printed no URL")


BASE, TOKEN = url()


def request(headers):
    try:
        return urllib.request.urlopen(
            urllib.request.Request(BASE + "/api/status", headers=headers), timeout=10).read()
    except urllib.error.HTTPError as e:
        return e.code


def status():
    return json.loads(request({"Authorization": "Bearer " + TOKEN}))


def fresh_reading():
    status()        # the page is open: the probe goes on reading
    time.sleep(9)
    return status()["reading"]


def denied(reading):
    return sum(h["count"] for h in reading["squid"]["hosts"] if h["host"].startswith("example.com"))


def check_projects(reading):
    projects = {p["name"]: p for p in reading["projects"]}
    listed = {line.split()[0]: sorted(line.split()[1:])
              for line in vm("sudo -iu agent agentbox --list").stdout.splitlines()}
    stats = {c["name"]: c for c in
             json.loads(vm("sudo -iu agent podman stats --no-stream --format json").stdout)}
    for name in ("dl-a", "dl-b"):
        p = projects[name]
        words = sorted(["running" if c["kind"] == "session" else c["kind"] for c in p["containers"]]
                       + ["tmux"] * p["tmux"] + ["yolo"] * p["yolo"])
        ok(name + " as agentbox --list", words == listed[name], " ".join(words))
        for c in p["containers"]:
            s = stats["agentbox-" + name + ("" if c["kind"] == "session" else "-" + c["kind"])]
            ok("  " + c["kind"] + " as podman stats", str(c["pids"]) == str(s["pids"]),
               f"page {c['memory'] / 1e6:.1f} MB, {c['pids']} pids, {c['cpu_max']} CPUs; "
               f"stats {s['mem_usage']}, {s['pids']} pids")


def check_events(before):
    vm("sudo -iu agent podman exec agentbox-dl-a curl -sS -m 10 https://example.com")
    vm("sudo -iu agent podman exec agentbox-dl-a timeout 5 bash -c 'exec 3<>/dev/tcp/1.1.1.1/443'")
    o = vm("sudo -iu agent python3 -I -", input=MESSAGES)
    print("     broker answered:", o.stdout.strip(), o.stderr.strip()[-200:])
    after = fresh_reading()
    log = vm("sudo grep -c 'TCP_DENIED.*example.com' /var/log/squid/access.log").stdout.strip()
    ok("the refused example.com", denied(after) == denied(before) + 1,
       f"{denied(before)} -> {denied(after)}; log: {log}")
    ok("the connection past Squid", after["bypasses"] > before["bypasses"],
       f"{before['bypasses']} -> {after['bypasses']} packets")
    sent = [(e["sender"], e["to"], e["text"]) for e in after["intercom"] if e["event"] == "sent"]
    ok("the messages", sent[:2] == [("dl-b", "dl-a", "rt two"), ("dl-a", "dl-b", "rt <b>one</b>")], sent[:2])
    print("     versions:", after["deployed"])


def check_page():
    directory = os.path.join(os.environ["CHROMIUM_DIR"], f"rt-dashboard-{os.getpid()}")
    os.makedirs(directory)
    chromium = [os.environ["CHROMIUM"], "--headless", "--disable-gpu", "--hide-scrollbars",
                f"--user-data-dir={directory}/profile", "--virtual-time-budget=6000", "--window-size=1240,1800"]
    page = f"{BASE}/#{TOKEN}"
    try:
        status()
        dom = subprocess.run(chromium + ["--dump-dom", page], capture_output=True, text=True, timeout=40).stdout
        subprocess.run(chromium + [f"--screenshot={directory}/page.png", page], capture_output=True, timeout=40)
        shutil.copy(directory + "/page.png", S + "/dashboard.png")
    finally:
        shutil.rmtree(directory, ignore_errors=True)
    ok("the page in Chromium",
       all(x in dom for x in ("dl-a", "dl-b", "rt two", "&lt;b&gt;one&lt;/b&gt;", "example.com")), f"{len(dom)} bytes")


ok("without the token", request({}) == 401)
for _ in range(20):
    if status()["reading"]:
        break
    time.sleep(1)
first = fresh_reading()
check_projects(first)
check_events(first)
check_page()
os.kill(PID, signal.SIGINT)
time.sleep(8)
probe = vm("pgrep -f '^python3 -I -$'")
ok("no probe left after Ctrl-C", probe.returncode == 1, probe.stdout.strip())
print("failures:", failures)
sys.exit(bool(failures))
