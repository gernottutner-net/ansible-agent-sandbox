#!/usr/bin/env python3
"""Makes the refused inventories for refuse.sh, and prints each with its tag.

    refuse.py <run directory> <target directory>

Each is a copy of the run directory with one mistake in 00-example.yml. An
assertion that fails means that the example policy has changed: adapt the text
that is replaced.
"""
import os
import shutil
import sys

RUN, TARGET = sys.argv[1:]
EXAMPLE = "group_vars/agent_sandbox/00-example.yml"
POLICY = open(os.path.join(RUN, EXAMPLE), encoding="utf-8").read()

LINKS = ("agentbox_peer_links: []\n"
         "#   - { from: alpha, to: beta }\n"
         "#   - { from: beta, to: alpha }\n")
ITEMS = ("  - { from: alpha, to: beta }\n"
         "  - { from: beta, to: alpha }\n")
ALLOWLIST = "egress_allowlist:\n"
URL = ALLOWLIST + "  - https://example.com/x\n"


def replace(old, new, text=POLICY):
    assert text.count(old) == 1, old
    return text.replace(old, new)


CASES = {
    "strayed-links": ("agentbox", replace(LINKS, "# agentbox_peer_links:\n" + ITEMS)),
    "mixed-link": ("agentbox", replace(
        "agentbox_yolo_projects: []", "agentbox_yolo_projects: [alpha]",
        replace(LINKS, "agentbox_peer_links:\n" + ITEMS))),
    "socket-name": ("agentbox", replace(
        "agentbox_unix_socket_projects: []", 'agentbox_unix_socket_projects: ["my proj"]')),
    "yolo-no-items": ("agentbox", replace("agentbox_yolo_projects: []", "agentbox_yolo_projects:")),
    "url": ("agentbox", replace(ALLOWLIST, URL)),
    "budget": ("agentbox", replace(LINKS, LINKS + "agentbox_peer_budget: forty\n")),
    "url-egress": ("egress", replace(ALLOWLIST, URL)),
}

for name, (tag, policy) in CASES.items():
    directory = os.path.join(TARGET, name)
    shutil.copytree(RUN, directory, ignore=shutil.ignore_patterns("*.log"))
    with open(os.path.join(directory, EXAMPLE), "w", encoding="utf-8") as f:
        f.write(policy)
    print(name, tag)
