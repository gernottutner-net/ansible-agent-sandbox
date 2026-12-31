#!/usr/bin/env python3
"""Tests of playbooks/init.yml, with no VM. Needs Ansible.

    python3 dev/tests/test-init.py

Runs the playbook in temporary directories, on a pseudo-terminal where it
asks, with stand-ins for VBoxManage and ping on PATH. See dev/linting.md, "The init playbook".
"""
import json
import os
import pty
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EXAMPLES = f"{ROOT}/examples"
SCRIPTS = {"agentbox-remote", "agentbox-update", "agentbox-web"}
NAMES = ("vm_name", "vm_hostonly_ip", "vm_memory_mb", "vm_cpus", "vm_disk_size")


def tree(top):
    """Every file below top, with its content; an empty directory as None."""
    found = {}
    for where, dirs, files in os.walk(top):
        for f in files:
            with open(f"{where}/{f}") as text:
                found[os.path.relpath(f"{where}/{f}", top)] = text.read()
        if not dirs and not files and where != top:
            found[os.path.relpath(where, top)] = None
    return found


# $VMS holds a file per VM, what showvminfo prints for it; $VMS/up names the
# addresses that answer. Any other call of VBoxManage is an error.
STUBS = {"VBoxManage": """#!/bin/sh
case $1 in
    list) [ "$2" = vms ] || exit 9
          for f in "$VMS"/*.vm; do
              [ -e "$f" ] || continue
              n=$(basename "$f" .vm)
              echo "\\"${n#*_}\\" {${n%%_*}}"
          done ;;
    showvminfo) cat "$VMS/$2"_*.vm ;;
    *) echo "$*" >> "$VMS/changed"; exit 9 ;;
esac
""", "ping": """#!/bin/sh
for a; do :; done
grep -qx "$a" "$VMS/up" 2>/dev/null
"""}


def virtualbox(vms, up=()):
    """A directory for $VMS: the VMs as (name, state, host-only NIC, address)."""
    d = tempfile.mkdtemp(dir=top)
    for i, (name, state, network, address) in enumerate(vms):
        text = f'VMState="{state}"\nnic1="nat"\nnic2="{"hostonly" if network else "none"}"\n'
        if address:
            iso = f"{d}/{name}-seed.iso"
            with open(iso, "wb") as f:
                f.write(b"\0\xff" * 9000 + b'  nat0:\n    dhcp4: true\n  hostonly0:\n    dhcp4: false\n    addresses:\n'
                        + f'      - "{address}/24"\n'.encode())
            text += f'"SATA-1-0"="{iso}"\n'
        with open(f"{d}/{i:08x}_{name}.vm", "w") as f:
            f.write(text)
    with open(f"{d}/up", "w") as f:
        f.write("".join(f"{a}\n" for a in up))
    return d


def run(cwd, *args, answers=None, home=None, vms="/nonexistent"):
    """The exit code and the output; answers go to a terminal, None is none."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("ANSIBLE_")}
    env.update(PWD=cwd, ANSIBLE_NOCOLOR="1", ANSIBLE_LOCALHOST_WARNING="false",
               VMS=vms, PATH=f"{top}/bin:{os.environ['PATH']}")
    if home:
        env.update(HOME=home)
    cmd = ["ansible-playbook", f"{ROOT}/playbooks/init.yml", *args]
    if answers is None:
        done = subprocess.run(cmd, cwd=cwd, env=env, text=True, timeout=120, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return done.returncode, done.stdout
    # Not pty.fork(): the cases run in threads.
    fd, slave = pty.openpty()
    child = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
    os.close(slave)
    out = b""
    answers = list(answers)
    asked = 0
    while True:
        try:
            chunk = os.read(fd, 4096)
        except OSError:
            break
        if not chunk:
            break
        out += chunk
        # One answer per question, once it is on the screen.
        questions = len(re.findall(rb"(?m)^(?:Directory to create|Name of the VM|Its address|Memory in|CPUs|Disk size)"
                                   rb"[^\r\n]*: ", out))
        while asked < questions and asked < len(answers):
            os.write(fd, answers[asked].encode() + b"\n")
            asked += 1
    os.close(fd)
    return child.wait(timeout=120), out.decode()


def check(name, ok, out):
    if not ok:
        raise SystemExit(f"FAILED: {name}\n{out}")


def inventory(work, vm):
    done = subprocess.run(["ansible-inventory", "--host", vm], cwd=work, text=True, capture_output=True, check=True)
    return json.loads(done.stdout)


top = tempfile.mkdtemp()
os.mkdir(f"{top}/bin")
for stub, script in STUBS.items():
    with open(f"{top}/bin/{stub}", "w") as stub_file:
        stub_file.write(script)
    os.chmod(f"{top}/bin/{stub}", 0o755)
example = {f: text for f, text in tree(EXAMPLES).items() if f not in SCRIPTS}


def new_directory():
    """Without a terminal: the example's files, all but the scripts, unchanged."""
    work = f"{top}/new"
    rc, out = run(top, "-e", "dir=new")
    check("a new directory", rc == 0 and tree(work) == example, out)
    check("the next steps", all(t in out for t in (
        f"cd {work}", "host_vars/sandbox-vm.yml", "50-mine.yml", "agent_sandbox.provision", "agent_sandbox.sandbox",
        "update_check -e install_scripts=true", "HostName 192.168.56.20", "Then: agentbox-remote")), out)
    check("no repository", not os.path.exists(f"{work}/.git"), out)

    # The same directory again: refused before a question, nothing written.
    with open(f"{work}/host_vars/sandbox-vm.yml", "a") as f:
        f.write("# mine\n")
    before = tree(work)
    rc, out = run(top, "-e", "dir=new", answers=[])
    check("a second run", rc != 0 and "already holds" in out and "Name of the VM" not in out
          and tree(work) == before, out)

    # What .gitignore leaves out, and what it does not.
    if not shutil.which("git"):
        return
    subprocess.run(["git", "init", "-q", work], check=True)
    os.makedirs(f"{work}/state")
    for name in ("state/sandbox-vm-snapshot.yml", "agentbox-update.log", "agentbox-web-snapshot.log", "ansible.log",
                 "group_vars/agent_sandbox/00-example.yml.20261223-101500~"):
        with open(f"{work}/{name}", "w") as f:
            f.write("x\n")
    seen = subprocess.run(["git", "-C", work, "ls-files", "-o", "--exclude-standard"], text=True,
                          capture_output=True, check=True).stdout.split()
    check(".gitignore", sorted(seen) == sorted(example), seen)


def present(name):
    """One of the names alone is enough to refuse, also as a dangling link."""
    d = tempfile.mkdtemp(dir=top)
    if name == "link":
        os.symlink("/nonexistent", f"{d}/ansible.cfg")
    else:
        os.makedirs(os.path.dirname(f"{d}/{name}"), exist_ok=True)
        with open(f"{d}/{name}", "w") as f:
            f.write("mine\n")
    listing = sorted(os.listdir(d))
    rc, out = run(top, "-e", f"dir={d}")
    check(f"a directory with {name}", rc != 0 and "already holds" in out and sorted(os.listdir(d)) == listing
          and (name == "link" or tree(d) == {name: "mine\n"}), out)


def other_file():
    """A file that is no configuration is no reason to refuse, and is kept."""
    d = tempfile.mkdtemp(dir=top)       # mode 0700
    with open(f"{d}/README", "w") as f:
        f.write("mine\n")
    rc, out = run(top, "-e", f"dir={d}")
    check("a directory with another file", rc == 0 and tree(d) == {**example, "README": "mine\n"}
          and os.stat(d).st_mode & 0o777 == 0o700, out)
    rc, out = run(top, "-e", f"dir={d}/README")
    check("a file in the way", rc != 0 and "not a directory" in out, out)


def no_directory():
    d = tempfile.mkdtemp(dir=top)
    rc, out = run(d)
    check("no directory named", rc != 0 and "Name the directory" in out and not os.listdir(d), out)
    rc, out = run(d, answers=[""])
    check("no directory answered", rc != 0 and "Name the directory" in out and not os.listdir(d), out)


def only_enter():
    """The questions, all answered with Enter: the defaults are the example's."""
    rc, out = run(top, answers=[f"{top}/a b/enter", "", "", "", "", ""])
    check("only Enter", rc == 0 and tree(f"{top}/a b/enter") == example and f"cd '{top}/a b/enter'" in out, out)
    commented = dict(re.findall(r'(?m)^(?:# )?(vm_\w+): "?([^"\n]*)"?$', example["host_vars/sandbox-vm.yml"]))
    commented["vm_name"] = "sandbox-vm"
    defaults = dict(zip(NAMES, re.findall(r"(?m)^(?:Name|Its|Memory|CPUs|Disk)[^\r\n]*\[([^\]]*)\]: ", out)))
    check("the defaults", defaults == {n: commented[n] for n in NAMES}, f"{defaults}\n{out}")


def own_answers():
    """Answers of one's own, as Ansible reads them back."""
    home = tempfile.mkdtemp(dir=top)
    rc, out = run(top, answers=["mine", "box-2", "192.168.56.21", "8192", "2", "60G"], home=home)
    v = inventory(f"{top}/mine", "box-2") if rc == 0 else {}
    check("own answers", rc == 0 and [v.get(n) for n in NAMES[1:]] == ["192.168.56.21", 8192, 2, "60G"]
          and v["ansible_host"] == v["egress_proxy_address"] == "{{ vm_hostonly_ip }}"
          and v["ansible_ssh_private_key_file"] == "~/.ssh/id_ed25519_box-2"
          and v["vm_ssh_public_key_file"] == "~/.ssh/id_ed25519_box-2.pub"
          and "sandbox_image_tag" in v and "ansible_become" in v
          and set(tree(f"{top}/mine")) == {f.replace("sandbox-vm", "box-2") for f in example}
          and "-f ~/.ssh/id_ed25519_box-2" in out and "Host box-2" in out and "HostName 192.168.56.21" in out
          and "AGENTBOX_HOST=box-2" in out, f"{v}\n{out}")

    # Started inside a working directory, it does not take that one's values.
    rc, out = run(f"{top}/mine", "-e", "dir=../beside")
    check("from a working directory", rc == 0 and tree(f"{top}/beside") == example, out)


def one_size():
    """Only one size changed: the other two stay comments."""
    rc, out = run(top, "-e", "dir=one", "-e", "vm_cpus=8")
    want = example["host_vars/sandbox-vm.yml"].replace("# vm_cpus: 4", "vm_cpus: 8")
    check("one size", rc == 0 and tree(f"{top}/one") == {**example, "host_vars/sandbox-vm.yml": want}, out)


def existing_key():
    """A key that is there is used, and nothing is written to ~/.ssh."""
    home = tempfile.mkdtemp(dir=top)
    os.makedirs(f"{home}/.ssh")
    with open(f"{home}/.ssh/id_ed25519_sandbox-vm.pub", "w") as f:
        f.write("ssh-ed25519 AAAA\n")
    rc, out = run(top, "-e", "dir=~/work", home=home)
    check("a key that exists", rc == 0 and "exists already" in out and "ssh-keygen" not in out
          and os.listdir(f"{home}/.ssh") == ["id_ed25519_sandbox-vm.pub"] and tree(f"{home}/work") == example, out)


def wrong(answer):
    """A wrong answer: refused before anything is written."""
    d = tempfile.mkdtemp(dir=top)
    rc, out = run(d, "-e", "dir=wrong", "-e", answer)
    check(answer, rc != 0 and "start again" in out and not os.listdir(d), out)


def suggestions():
    """The first free name and address, and what is said about the other VMs."""
    vms = virtualbox([("sandbox-vm", "poweroff", True, "192.168.56.20"), ("sandbox-vm-2", "running", True, "192.168.56.22"),
                      ("by hand", "poweroff", True, None), ("nat only", "poweroff", False, None)], up=["192.168.56.21"])
    rc, out = run(top, "-e", "dir=free", vms=vms)
    v = inventory(f"{top}/free", "sandbox-vm-3") if rc == 0 else {}
    check("a free name and address", rc == 0 and v["vm_hostonly_ip"] == "192.168.56.23"
          and "The VM by hand is on a host-only network too" in out and "nat only" not in out
          and "exists already: provision" not in out and "is the address of the VM" not in out, out)
    rc, out = run(top, "-e", "dir=taken", "-e", "vm_name=sandbox-vm-2", "-e", "vm_hostonly_ip=192.168.56.20", vms=vms)
    check("a taken name and address", rc == 0 and "The VM sandbox-vm-2 exists already" in out
          and "192.168.56.20 is the address of the VM sandbox-vm:" in out, out)
    check("VirtualBox unchanged", not os.path.exists(f"{vms}/changed"), out)


def dry_run():
    rc, out = run(top, "-e", "dir=dry", "--check")
    check("--check", rc == 0 and not os.path.exists(f"{top}/dry"), out)


cases = [(f,) for f in (new_directory, other_file, no_directory, only_enter, own_answers, one_size, existing_key,
                        suggestions, dry_run)]
cases += [(present, n) for n in (".gitignore", "ansible.cfg", "group_vars/x.yml", "host_vars/other.yml",
                                 "inventory.yml", "link")]
cases += [(wrong, a) for a in (
    "vm_name=Box", "vm_name=a_b", "vm_name=-a", "vm_name=all", "vm_name=../x", "vm_hostonly_ip=192.168.56",
    "vm_hostonly_ip=192.168.56.256", "vm_hostonly_ip=192.168.56.1", "vm_hostonly_ip=192.168.56.20.",
    "vm_memory_mb=8", "vm_memory_mb=8G", "vm_cpus=0", "vm_disk_size=40", "vm_disk_size=40GB")]

# Each case has directories of its own, so they run side by side.
try:
    with ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) // 2))) as pool:
        for done in [pool.submit(*case) for case in cases]:
            done.result()
finally:
    shutil.rmtree(top)
print("ok")
