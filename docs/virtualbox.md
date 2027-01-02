# The VirtualBox VM

How the collection creates, snapshots and destroys the sandbox VM, with the
`virtualbox_vm` role and the playbooks `provision`, `wait`, `snapshot` and
`destroy`. All of them run on the VirtualBox host itself; the sandbox roles
then configure the guest over SSH.

---

## Contents

- [The VirtualBox host](#the-virtualbox-host)
- [Provisioning](#provisioning)
- [Waiting for the guest](#waiting-for-the-guest)
- [Adding a VM](#adding-a-vm)
- [Snapshots](#snapshots)
  - [Retention: one rolling snapshot plus the baseline](#retention-one-rolling-snapshot-plus-the-baseline)
  - [No saved RAM state](#no-saved-ram-state)
  - [Re-baselining](#re-baselining)
  - [Behaviour notes](#behaviour-notes)
- [Destroying a VM](#destroying-a-vm)
- [Moving an existing VM to a VDI](#moving-an-existing-vm-to-a-vdi)
  - [Rebuild it](#rebuild-it)
  - [Convert its disk](#convert-its-disk)
- [Why two NICs](#why-two-nics)
- [VirtualBox 7.0 specifics](#virtualbox-70-specifics)
- [KVM conflict](#kvm-conflict)
- [Troubleshooting](#troubleshooting)

---

## The VirtualBox host

Developed and tested on an Ubuntu 22.04 host with VirtualBox 7.0.26. Needed
there, and checked by the provision playbook before it touches anything:

- VirtualBox 7.0, with the `vboxdrv` module loaded. VirtualBox no longer
  supports 7.0, since March 2025, so it gets no security fixes; 7.2, the
  only supported series, is not tested here yet, and the playbook warns
  on it and goes on. The collection never installs or upgrades
  VirtualBox.
- `qemu-img` and `cloud-localds`:

  ```bash
  sudo apt install qemu-utils cloud-image-utils
  ```

- A host-only interface, `vboxnet0` by default (`vm_hostonly_interface`),
  usually at `192.168.56.1/24` with a DHCP pool `.101–.254`:

  ```bash
  VBoxManage hostonlyif create
  VBoxManage hostonlyif ipconfig vboxnet0 --ip 192.168.56.1 --netmask 255.255.255.0
  ```

  Static VM addresses must stay below `.101`, or they collide with the DHCP
  pool; the playbook warns if one does not.
- KVM must not hold the virtualization extensions, see
  [KVM conflict](#kvm-conflict).
- An SSH key pair for the VM. Its public half is injected by cloud-init;
  passphrase-less is fine when the key opens only this VM.

## Provisioning

```bash
ansible-playbook tutner.agent_sandbox.provision --limit sandbox-vm
```

![Flowchart of the playbook provision. It checks the VirtualBox host and the VM's address, and stops before the VM is created or started if a check fails. If the VM does not exist, it fetches Debian's checksum list, downloads the image only if the cached one is not current, builds the disk and the seed ISO, and creates the VM; a failure there is rolled back. If the VM exists, nothing is downloaded; if its memory or CPUs differ from the variables, they are applied while it is off, and otherwise only a warning is shown. Then, once per VM, it closes the guest's way to the host's 127.0.0.1, with a warning if the VM is running, since it has to be off once for that. It starts the VM if it is not running, and waits for SSH, for cloud-init and for the seed marker. The VM is then ready for the playbook sandbox.](images/provision.svg)

Per run, on the VirtualBox host:

- **Preflight:** every targeted VM names its host-only address and its key;
  `VBoxManage`, `qemu-img` and `cloud-localds` exist; `vboxdrv` is loaded;
  the host-only interface exists; MACs and addresses are unique among the
  targeted VMs; KVM is not holding virtualization.
- **Address:** a VM is not created with the address of another VM in
  VirtualBox, on or off, read from that VM's seed ISO; and a VM that is not
  running is not started while something answers a ping at its address. Not
  noticed: a VM that is off and was not made by this collection, or whose
  address was changed inside it.
- **Image:** `debian-13-generic-amd64.qcow2` is downloaded into
  `~/.cache/ansible-vbox-images/` and verified against Debian's published
  `SHA512SUMS`, once for all targeted VMs, and only if one of them does not
  exist yet. The cached image is downloaded again only when Debian has
  published a newer one. It is shared by every VM and never changed by the
  role; an existing VM has its own disk, so starting it with `provision`
  downloads nothing.
- **Per VM:** the image is copied, grown with `qemu-img resize` while it is
  still qcow2, and converted to a dynamically allocated VDI, attached with
  discard on, to a SATA controller with the host I/O cache on
  ([VirtualBox 7.0 specifics](#virtualbox-70-specifics), 6). `user-data`,
  `meta-data` and `network-config` are rendered from the host's variables
  into a cloud-init seed ISO. Then `createvm`, `modifyvm`, `storagectl`,
  `storageattach` and `startvm --type headless`.
- **Idempotent:** an existing VM is detected with `showvminfo` and its
  creation skipped. An existing but powered-off VM gets `vm_memory_mb` and
  `vm_cpus` with `modifyvm` where they differ, and is started. A VM that
  is running, paused or saved keeps its values, with a message naming them;
  the role never shuts a guest down for them. A VM without the setting that
  keeps it from the host's loopback gets it
  ([Why two NICs](#why-two-nics)). Everything else, the disk size among it,
  stays as created. See [Tuning the VM](../README.md#tuning-the-vm).
- **Atomic:** the slow, fallible work (download, resize, convert, seed ISO)
  happens in a scratch directory before `createvm` runs, and the
  registration that follows is wrapped in `block`/`rescue`. A failure
  partway unregisters the VM and removes its artefacts, rather than leaving
  a registered VM without a disk that every later run would skip as
  "already exists". If you ever find one, delete it and re-run:

  ```bash
  VBoxManage unregistervm <name> --delete-all
  ```

The guest gets an `ansible` account with passwordless sudo and your key,
root locked, password logins off, and the root filesystem grown to
`vm_disk_size`. Everything else is the sandbox playbook's job.

## Waiting for the guest

`tutner.agent_sandbox.wait` runs at the end of `provision`, and on its own:

1. TCP/22 accepts connections: the guest booted and claimed its static
   address.
2. `cloud-init status --wait`, then a marker file: the `ansible` user, its
   sudo rule and its key exist.

SSH answering does **not** mean cloud-init has finished. The sandbox
playbook run in that window fails with permission errors.

`snapshot` waits too, with only the first of the two: after `take` or
`restore` has restarted a VM, it returns once Ansible can reach the guest
over SSH. A restored guest has been seeded already.

## Adding a VM

Add it to `agent_sandbox` in `inventory.yml`, and give it a host_vars file
like `examples/host_vars/sandbox-vm.yml` with its own `vm_hostonly_ip` and
key. Its MACs are derived from its name; set `vm_nat_mac` and
`vm_hostonly_mac` (12 hex digits, no separators) only to choose your own,
unique across VMs. Anything left out
falls back to `roles/virtualbox_vm/defaults/main.yml`: 6 GB RAM, 4 CPUs, a
40 GB disk. Then:

```bash
ansible-playbook tutner.agent_sandbox.provision --limit <name>
ansible-playbook tutner.agent_sandbox.sandbox --limit <name>
```

**Sizing.** As a guide: 2 CPUs, 4 GB and a 20 GB disk are enough for one
session; real work wants 4 CPUs or more and 8–16 GB, on an SSD. Each
session may use up to `sandbox_memory` (2 GB by default) with no swap, and
1.5 CPUs (`sandbox_cpus`), so the VM needs that much memory per
concurrent session, on top of Squid and the guest itself. Old image tags
stay in `agent`'s storage for going back, and take disk space until
removed.

## Snapshots

A snapshot freezes the VM's disk at a moment; restoring throws away
everything since. It is a whole-machine undo, not a backup: it lives on the
same disk as the VM. Long chains of snapshots slow disk I/O and take up
space, which is why `take` prunes (see
[Retention](#retention-one-rolling-snapshot-plus-the-baseline)).

For the sandbox, it is the cheap way back after a session you do not trust:

```bash
# Before the session
ansible-playbook tutner.agent_sandbox.snapshot --limit sandbox-vm \
  -e snapshot_action=take -e snapshot_name=pre-session

# After it, back to the state before
ansible-playbook tutner.agent_sandbox.snapshot --limit sandbox-vm \
  -e snapshot_action=restore -e snapshot_name=pre-session
```

Actions: `list` (the default), `take`, `restore`, `delete`,
`restorecurrent`. [The dashboard](../README.md#the-dashboard) has a button that
runs `take`.

![Flowchart of the playbook snapshot. It checks the request first: if there is no such VM, no such snapshot to restore or delete, or snapshot_keep is less than 1, it stops, nothing has changed, and a running VM keeps running. Then it does one action. Take shuts a running VM down cleanly, and stops without a snapshot if it does not go off in time; with snapshot_poweroff: false the VM stays on. It takes the snapshot; if that fails, it skips the pruning, and the run ends as failed once the VM is up again. Then it prunes: it goes through the snapshots in VirtualBox's list one by one, children first, until there is no other; it keeps the one just taken, with snapshot_keep: 2 its parent too, the root, the recorded baseline, the names in snapshot_pinned, and one with two or more branches until one is gone, and merges the rest away. If a merge fails, it goes on with the next snapshot, and the run ends as failed once the VM is up again. Then it starts the VM again if it shut it down, also after a failure. Restore powers a running VM off at once, goes back to the snapshot, and starts the VM again if it was running; if VirtualBox refuses, the VM stays off. Delete merges the named snapshot away, the baseline and pinned names too, and leaves the VM on or off. At the end, every action records the root as the baseline, and the playbook waits for a VM it started.](images/snapshot.svg)

`restorecurrent` does what `restore` does, with the current snapshot, and
needs no name.

### Retention: one rolling snapshot plus the baseline

`take` does not accumulate. The defaults, the first two of which are also in
`00-example.yml`, with what
[a pin means](../README.md#snapshots-and-teardown) in the README:

```yaml
snapshot_keep: 1
snapshot_pinned: []          # extra names to keep; normally empty
snapshot_prune: true
snapshot_pin_root: true
```

After every `take`, the tree is pruned to the snapshot just taken plus the
**baseline**, its root. With `snapshot_keep: 2`, the parent of the one just
taken stays too, with 3 that one's parent, and so on; the value has to be 1
or more. A snapshot on another branch, left from before a `restore`, goes
unless its name is in `snapshot_pinned`. One with two or more children stays
until one is left, because VirtualBox refuses to delete it. Pruning runs after the new
snapshot exists, so there is never a moment without a restore point. The
first snapshot you take is the baseline; take it right after the sandbox
playbook has run on a fresh VM and the
[smoke tests](../README.md#check-the-sandbox) have passed.

The baseline is protected twice:

- by **position** (`snapshot_pin_root`): whatever is the root, whatever it
  is called;
- by **name**: its name is recorded in a generated file,
  `state/<host>-snapshot.yml` next to your inventory
  (`snapshot_state_dir`), loaded at the start of every run and rewritten at
  the end. It changes only on a re-baseline, so it can be kept in Git, and
  it regenerates itself if deleted.

Deleting a snapshot is a **disk merge**, not a metadata edit: VirtualBox
merges the snapshot's disk image with its child, the differencing image that
holds what changed after the snapshot. Don't interrupt it.

### No saved RAM state

A snapshot of a **running** VM writes a `.sav` with the guest's whole
working set: 1.3 GB for a 6 GB guest, against 163 MB for the disk delta
beside it. For a rollback point that is pure overhead. So
`snapshot_poweroff: true` shuts the guest down cleanly (`acpipowerbutton`)
first, takes the snapshot of the stopped VM, and restarts it if it had been
running, waiting until the guest answers over SSH. `snapshot_poweroff:
false` keeps the RAM state and uses `--live`.

### Re-baselining

The rolling snapshot is a delta from the baseline and only grows. Now and
then, collapse the chain to today's known-good state:

```bash
# 1. Take the NEW baseline first. The old one survives, still the root.
ansible-playbook tutner.agent_sandbox.snapshot --limit sandbox-vm \
  -e snapshot_action=take -e snapshot_name=base-2026-11

# 2. Then drop the old baseline. Its image merges into the chain.
ansible-playbook tutner.agent_sandbox.snapshot --limit sandbox-vm \
  -e snapshot_action=delete -e snapshot_name=<old baseline>
```

Take before delete: delete first, and the rolling snapshot becomes the root
and un-prunable.

A description with spaces needs the JSON form of `-e`, because
`-e key="two words"` passes only `two`:

```bash
-e '{"snapshot_description": "baseline after the upgrade to Claude Code 2.x"}'
```

For the original pristine state, don't re-baseline: `destroy`, then
`provision` and `sandbox`, rebuild it in minutes.

### Behaviour notes

- `take` without `snapshot_name` generates `auto-YYYYmmdd-HHMMSS`.
- `restore` and `delete` need an explicit `snapshot_name`, a name or an ID. If
  there is no such snapshot, they stop before anything changes.
- If `take` fails, or a merge after it, a VM that was shut down for it is
  started again, and the run ends as failed, with the reason last. After a
  failed merge, the new snapshot is there, and the next `take` tries again.
- `restore` powers a running VM off first and restarts it afterwards.
- `restore` also brings back the VM's settings from when the snapshot was
  taken, its memory and CPUs among them: a `base` taken at 6 GB comes back
  with 6 GB, whatever `vm_memory_mb` says now. The next `provision` that
  finds the VM off applies the variables again.
- Both `take` and `restore` return only once a VM they restarted answers
  over SSH again, within `vm_boot_timeout` (300 s by default). A VM that
  was off stays off and is not waited for.
- After a restore, Ansible's fact cache may still describe the newer state.
  If anything looks inconsistent, clear it (`.ansible_facts` or whatever
  your `ansible.cfg` names).

## Destroying a VM

```bash
ansible-playbook tutner.agent_sandbox.destroy --limit sandbox-vm
```

Powers the VM off, then `unregistervm --delete` removes it with all its
disks and snapshots, `closemedium` deletes the seed ISO, and the machine
folder and the build artefacts go last. It asks before each VM (skip with
`-e destroy_confirm=yes`) and refuses to run on more than one VM without
`-e destroy_all=yes`. The cached base image is kept, and so is the
snapshot state file next to your inventory: delete
`state/<host>-snapshot.yml` by hand if the VM is not coming back.

## Moving an existing VM to a VDI

A VM created by `v0.16.0` or earlier keeps its VMDK, which only grows
([VirtualBox 7.0 specifics](#virtualbox-70-specifics), 6). It works as
before, so moving is a choice, not part of the update. Two ways, both
with `v0.17.0` or later installed:

- **[Rebuild it](#rebuild-it)**, the recommended way: a new VM from the
  playbooks, with the projects copied over.
- **[Convert its disk](#convert-its-disk)**: the VM stays as it is, with
  everything on it, and only its snapshots go.

Both were tried on a test VM built by `v0.16.0`
([release test of v0.17.0](../dev/release-test-runs.md#moving-a-vm-to-a-vdi)), with a
project and a file in Claude Code's state directory, not with a real
Claude login or repository tokens on it.

End every session first. In the commands, `sandbox-vm` is the VM's
inventory name, and for `ssh` a `Host` entry in your `~/.ssh/config` for
the account Ansible uses.

### Rebuild it

`destroy` deletes the VM with its projects, logins, tokens and snapshots,
so copy out first what is to stay. The archive holds the projects and
Claude Code's state, the Claude logins among it: treat it as a secret.
The repository tokens are left out, since `git_token` writes them again.
Anything else you keep on the VM by hand needs a copy of its own.

```bash
# 1. Projects and Claude Code's state, into a file only you can read
( umask 077; ssh sandbox-vm 'sudo tar -C /home/agent -czf - projects .agentbox' > sandbox-vm-agent.tar.gz )
tar -tzf sandbox-vm-agent.tar.gz > /dev/null && echo "the archive is readable"
```

Go on only if the archive is readable.

```bash
# 2. The old VM goes, a new one with a VDI comes; destroy asks first
ansible-playbook tutner.agent_sandbox.destroy --limit sandbox-vm
ansible-playbook tutner.agent_sandbox.provision --limit sandbox-vm
ansible-playbook tutner.agent_sandbox.sandbox --limit sandbox-vm
```

The new VM has a new SSH host key. If `ssh` refuses it, remove the old
one, by the name or address `ssh` complains about:
`ssh-keygen -R <name or address>`.

```bash
# 3. Projects and state back
ssh sandbox-vm 'sudo tar -C /home/agent -xzpf -' < sandbox-vm-agent.tar.gz
```

Then run `git_token` for each project with
[repository tokens](../README.md#repository-tokens), check a project in a
session, take a new [baseline](#snapshots), and delete the archive.

### Convert its disk

The snapshots belong to the old disk and have to go; the VM's current
state stays. The host needs room for a second copy of the disk. Back up
what matters first, with step 1 of [Rebuild it](#rebuild-it).

```bash
# 1. Shut the VM down
VBoxManage controlvm sandbox-vm acpipowerbutton
while VBoxManage list runningvms | grep -q '"sandbox-vm"'; do sleep 2; done

# 2. List its snapshots
ansible-playbook tutner.agent_sandbox.snapshot --limit sandbox-vm
```

Delete each one listed; its image is merged into the disk:

```bash
ansible-playbook tutner.agent_sandbox.snapshot --limit sandbox-vm \
  -e snapshot_action=delete -e snapshot_name=<name>
```

With no snapshot left, copy the disk and put the copy in its place. The
host I/O cache is not optional: with it off, a discard can hang the disk
for good. Write `--name SATA --hostiocache on` with spaces: VirtualBox
7.0.26 refuses the form with `=` here, "Too few parameters".

```bash
# 3. The disk as a VDI, beside the old one
disk="$(VBoxManage showvminfo sandbox-vm --machinereadable | sed -n 's/^"SATA-0-0"="\(.*\)"$/\1/p')"
echo "$disk"     # ends in .vmdk, and is not under Snapshots/
VBoxManage clonemedium disk "$disk" "${disk%.vmdk}.vdi" --format=VDI

# 4. Host I/O cache on, the VDI in the old disk's place
VBoxManage storagectl sandbox-vm --name SATA --hostiocache on &&
VBoxManage storageattach sandbox-vm --storagectl=SATA --port=0 --device=0 \
  --type=hdd --nonrotational=on --discard=on --medium="${disk%.vmdk}.vdi"
grep -o 'useHostIOCache="[a-z]*"' "${disk%.vmdk}.vbox"
```

Go on only if the last line says `useHostIOCache="true"`.

```bash
# 5. Start it; trim what was copied but is free in the guest
ansible-playbook tutner.agent_sandbox.provision --limit sandbox-vm
ssh sandbox-vm 'sudo fstrim -v /'
```

Check a project in a session. The old disk is untouched until you delete
it, in the same shell:

```bash
# 6. The old disk goes
VBoxManage closemedium disk "$disk" --delete
```

Then take a new [baseline](#snapshots).

## Why two NICs

- **NIC1, NAT:** the way out (apt, npm, the model API). Always `10.0.2.15`
  inside VirtualBox's per-VM NAT, so DHCP.
- **NIC2, host-only:** a static address for SSH from the host, and the
  address Squid listens on. No gateway, on purpose: a second default route
  would race with NAT's.

The sandbox needs both: a pasta container carries a copy of the NAT
address as its own, so Squid cannot listen there, and it cannot reach the
VM's loopback either. The host-only address is the one left.

`network-config` matches interfaces by MAC, never by kernel name, so the
static address survives any interface renaming.

**The host's own `127.0.0.1` is closed to the guest.** By default, a guest
behind VirtualBox's NAT can reach it as `10.0.2.2`, and with it every service
that listens only there, such as a mail server, CUPS or a development server.
The egress rules refuse it to `agent`, but not to `ansible` or root.
`provision` therefore sets, once per VM, on a new VM before its first start:

```bash
VBoxManage setextradata sandbox-vm 'VBoxInternal/Devices/e1000/0/LUN#0/Config/LocalhostReachable' 0
```

- `e1000` is the device of the default `vm_nic_type`; `provision` takes the one
  that fits the VM's NIC1. Only the default was tried.
- It is not `modifyvm --nat-localhostreachable1=off`, because that does not
  last: once VirtualBox's service has ended, 7.2.24 reads the saved setting
  back as on.
- It applies when the VM is started, not when the guest reboots. On a running
  VM, `provision` sets it and says that the VM has to be off once.
- It stays when a snapshot is restored, an older one too.
- Services that listen on the host's other addresses are not covered: the
  host's firewall decides about those.

To check, with the VM running; `0` is right:

```bash
grep LocalhostReachable "$HOME/VirtualBox VMs/sandbox-vm/Logs/VBox.log"
```

## VirtualBox 7.0 specifics

Verified against 7.0.26:

1. The `modifyvm` flags are the hyphenated 7.0 spellings. The 6.x names
   still work as aliases, but are no longer what 7.0 documents:

   | 6.x | 7.0 (used here) |
   |---|---|
   | `--hostonlyadapter2` | `--host-only-adapter2` |
   | `--nictype1` | `--nic-type1` |
   | `--cableconnected1` | `--cable-connected1` |
   | `--macaddress1` | `--mac-address1` |
   | `--ostype` (on `modifyvm`) | `--os-type` |

   7.1 still accepts them; the playbook warns on any version that is not
   7.0.
2. `createvm` takes `--ostype`, `modifyvm` takes `--os-type`. Both are
   right.
3. `showvminfo --machinereadable` still prints the old key names
   (`hostonlyadapter2`, `nictype2`, `macaddress2`): the flags going in are
   hyphenated, the keys coming out are not. It matters if you parse that
   output.
4. There is no `Debian13_64` OS type in 7.0, so `Debian_64` is used. It is a
   GUI label only: it sets the creation wizard's default hardware, which
   `modifyvm` and `storagectl` override anyway, and has no effect at run
   time. The guest is Debian 13 because of the image. To check:

   ```bash
   ansible sandbox-vm -m command -a 'head -2 /etc/os-release'
   ```

5. The resize happens while the image is still qcow2, in one step with the
   build. `modifymedium --resize` would work on the VDI too; it refuses a
   VMDK, which VMs created by `v0.16.0` or earlier have.
6. The disk is a VDI, `qemu-img convert -O vdi -o static=off`, dynamically
   allocated, and attached with `--discard=on`: by VirtualBox's manual it
   passes the guest's discards on to a VDI only, and compacts and resizes
   only a VDI. The SATA controller has the host I/O cache on: with it
   off, VirtualBox's default, a discard can hang the disk for good, and
   the VM with it (VirtualBox issue #897). What a user can expect,
   tried on 7.0.26
   ([docs/design.md, "VDI disks with discard"](design.md#vdi-disks-with-discard),
   issue #30):
   - Data written and deleted goes from the file on the host within
     seconds, from the base disk and from a snapshot's differencing
     image alike; the guest mounts `/` with `discard`, and
     `fstrim.timer` catches the rest weekly.
   - Data that was in the base disk when a snapshot was taken stays on
     the host until the snapshot is deleted and the guest has trimmed
     again after a reboot. With the rolling snapshot that is the state
     of the VM at the baseline.
   - `modifymedium --compact`, with the VM off, frees only blocks that
     were overwritten with zeros; with discard working there are
     rarely any.

   VMs created by `v0.16.0` or earlier have a `monolithicSparse` VMDK,
   which only grows, and the host I/O cache off; `provision` keeps both.
   [Moving an existing VM to a VDI](#moving-an-existing-vm-to-a-vdi) says
   how to change that.
7. `unregistervm --delete` plus a `closemedium dvd … --delete` for the seed
   ISO, not `--delete-all`. `--delete-all` fails as soon as the seed ISO is
   referenced more than once, by the current state and a snapshot, as on
   every VM after its first `take`: it deletes the snapshot images and the
   ISO, then stops at the base disk with `E_ACCESSDENIED` ("The object is
   not ready"), leaving the disk registered and the `.vbox` behind.
   `--delete` alone leaves the ISO registered, which blocks a later
   re-create, hence the `closemedium`.
8. `qemu-img` on an Ubuntu 22.04 host is 6.2: old, but it handles the
   `resize` and the `convert` correctly, to VMDK before and to VDI now;
   VirtualBox 7.0 reads the VDI it writes.

## KVM conflict

On host kernels 6.8 and newer, KVM claims the virtualization extensions
when its module loads, and VirtualBox VMs fail to start with
`VERR_SVM_IN_USE` (AMD) or `VERR_VMX_IN_VMX_ROOT_MODE` (Intel). The
preflight detects this and stops with the fix.

Persistent, keeps KVM usable alongside VirtualBox:

```bash
sudo sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT="\(.*\)"/GRUB_CMDLINE_LINUX_DEFAULT="\1 kvm.enable_virt_at_load=0"/' /etc/default/grub
sudo update-grub && sudo reboot
cat /sys/module/kvm/parameters/enable_virt_at_load   # -> N
```

For this boot only:

```bash
sudo modprobe -r kvm_amd kvm      # AMD
sudo modprobe -r kvm_intel kvm    # Intel
```

## Troubleshooting

**The sandbox playbook fails with permission denied right after
provisioning.** cloud-init had not finished. Run
`ansible-playbook tutner.agent_sandbox.wait --limit sandbox-vm`.

**The VM starts but never answers on its host-only address.** Watch it
boot and check cloud-init inside the guest:

```bash
VBoxManage startvm sandbox-vm --type separate
# in the guest:
sudo cat /var/log/cloud-init-output.log
sudo cloud-init status --long
ip -br addr
```

Most likely a MAC shared with another VM, or one set in host_vars that does
not match the VM's.

**Re-create fails with a UUID-already-registered error.** Stale media,
for example from a `destroy` that stopped partway:

```bash
VBoxManage list hdds
VBoxManage closemedium disk <uuid> --delete
VBoxManage list dvds
VBoxManage closemedium dvd <uuid> --delete
```

**Checksum mismatch on the base image.** Debian rotated `latest/`. Delete
the cache and re-run: `rm -rf ~/.cache/ansible-vbox-images`.

**VirtualBox rejects the host-only range.** Allow it in
`/etc/vbox/networks.conf`, e.g. `* 192.168.56.0/21`. Without that file,
`192.168.56.0/24` is allowed by default.
