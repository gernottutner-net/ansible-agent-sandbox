# Copyright (C) 2026 Gernot Tutner
# SPDX-License-Identifier: GPL-3.0-or-later
"""Which VMs VirtualBox has, and which addresses they were created with.

    python3 vm-addresses.py                         the VMs
    python3 vm-addresses.py --ping ADDRESS          and whether ADDRESS answers
    python3 vm-addresses.py --suggest NAME ADDRESS  and a free name and address,
                                                    from these two on

Prints JSON: {"vms": [{"name", "state", "network", "address"}], ...}. Used by
the playbook init and by the role virtualbox_vm. Changes nothing.

VirtualBox does not know a guest's static address, but the cloud-init seed ISO
the role attaches does: its network-config, uncompressed, names it. The ISO
stays attached, so the address can be read while the VM is off. "network" says
whether the VM has a host-only NIC; "address" is null for a VM without such an
ISO, whose address cannot be known.
"""
import json
import re
import subprocess
import sys

# The host-only network's DHCP server is at .100 and serves the ones above.
LAST = 99


def output(*argv):
    """A command's standard output; nothing when it fails or is missing."""
    try:
        done = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60, check=True)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.decode(errors="replace")


def seed_address(path):
    try:
        with open(path, "rb") as iso:
            found = re.search(rb'hostonly0:.*?addresses:\s*- "?(\d+\.\d+\.\d+\.\d+)/', iso.read(16 << 20), re.S)
    except OSError:
        return None
    return found.group(1).decode() if found else None


def virtual_machines():
    found = []
    for name, uuid in re.findall(r'(?m)^"(.*)" \{([0-9a-f-]+)\}$', output("VBoxManage", "list", "vms")):
        info = output("VBoxManage", "showvminfo", uuid, "--machinereadable")
        state = re.search(r'(?m)^VMState="(.*)"$', info)
        seeds = [seed_address(p) for p in re.findall(r'(?m)^"[^"]+"="(.*-seed\.iso)"$', info)]
        found.append({
            "name": name,
            "state": state.group(1) if state else "unknown",
            "network": bool(re.search(r'(?m)^nic\d+="hostonly"$', info)),
            "address": next(filter(None, seeds), None),
        })
    return found


def answers(address):
    try:
        return subprocess.run(["ping", "-n", "-c", "3", "-i", "0.2", "-W", "1", address], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=15, check=False).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def free_name(wanted, vms):
    names = {vm["name"] for vm in vms}
    name, n = wanted, 1
    while name in names:
        n += 1
        name = f"{wanted}-{n}"
    return name


def free_address(first, vms):
    """The first free one from `first` on; `first` itself when none is."""
    taken = {vm["address"] for vm in vms}
    network, last = first.rsplit(".", 1)
    for n in range(int(last), LAST + 1):
        address = f"{network}.{n}"
        if address not in taken and not answers(address):
            return address
    return first


def main(args):
    result = {"vms": virtual_machines()}
    if args[:1] == ["--ping"]:
        result["answers"] = answers(args[1])
    elif args[:1] == ["--suggest"]:
        result["name"] = free_name(args[1], result["vms"])
        result["address"] = free_address(args[2], result["vms"])
    print(json.dumps(result))


if __name__ == "__main__":
    main(sys.argv[1:])
