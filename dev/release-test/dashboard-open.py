#!/usr/bin/env python3
"""Watches agentbox-web open its page, then uses the page's one-time code again.

    dashboard-open.py <run's directory> <name of the log>

Started by dashboard-open.sh.
"""
import os
import re
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

S, NAME = sys.argv[1:]
BASE = "http://127.0.0.1:" + os.environ["AGENTBOX_WEB_PORT"]
LOG = f"{S}/open-{NAME}.log"
failures = 0
opened = {}         # URL of the page on a command line -> the program


def ok(name, condition, detail=""):
    global failures
    failures += not condition
    print("ok  " if condition else "FAIL", name, detail, flush=True)


def watch_command_lines():
    end = time.time() + 15
    while time.time() < end:
        for pid in filter(str.isdigit, os.listdir("/proc")):
            try:
                with open(f"/proc/{pid}/cmdline", "rb") as f:
                    args = f.read().decode("utf-8", "replace").split("\0")
            except OSError:
                continue
            for arg in args:
                if arg.startswith(BASE + "/#"):
                    opened.setdefault(arg, os.path.basename(args[0]))
        time.sleep(.01)


def request(path, authorization, method="GET"):
    headers = {"Authorization": authorization, "Origin": BASE}
    try:
        return urllib.request.urlopen(
            urllib.request.Request(BASE + path, method=method, headers=headers), timeout=10).status
    except urllib.error.HTTPError as e:
        return e.code


def log_text():
    with open(LOG) as f:
        return f.read()


watcher = threading.Thread(target=watch_command_lines)
watcher.start()
with open(LOG, "w") as log:
    web = subprocess.Popen([S + "/bin/agentbox-web"], stdout=log, stderr=subprocess.STDOUT)
watcher.join()
token = re.search(re.escape(BASE) + r"/#(\S+)", log_text())[1]
codes = [u.split("#code=")[1] for u in opened if "#code=" in u]
ok("a command line holds #code=", len(codes) == 1, sorted(set(opened.values())))
ok("none holds the token", not any(token in u for u in opened))
print("     look at the page now: its data shows", flush=True)
time.sleep(20)
if codes:
    code = request("/api/open", "Code " + codes[0], "POST")
    ok("the browser had used the code; a second use is refused", code == 409, code)
    time.sleep(1)
    ok("the terminal says so", "used twice" in log_text())
    code = request("/api/status", "Bearer " + token)
    ok("the token is dropped", code == 401, code)
print("     look at the page again: it says that its access has ended", flush=True)
time.sleep(10)
web.send_signal(signal.SIGINT)
print("     exit code", web.wait(20))
print("failures:", failures)
sys.exit(bool(failures))
