# Diagrams

How the diagrams in `docs/images/` are made and how to change them
without breaking them in some viewers. There are nine, all shown in
`docs/design.md` except `provision.svg` and `snapshot.svg`, which are in
`docs/virtualbox.md`:

- `docs/images/architecture.svg`, under "Why this stack": how a session is
  contained.
- `docs/images/claude-code-image.svg`, under "`agentbox`: image, managed
  settings and launcher": how Claude Code gets into the image and into a
  session, and how an update replaces it.
- `docs/images/agent-tools.svg`, under "Tools the agent writes for
  itself": the planned wrapper that runs a status line or hook the agent
  wrote in a sandbox of its own.
- `docs/images/provision.svg`, under "Provisioning": a flowchart of the
  playbook `provision`.
- `docs/images/snapshot.svg`, under "Snapshots": a flowchart of the
  playbook `snapshot`, with what `take` keeps and what it merges away.
- `docs/images/sandbox.svg`, under "The playbook `sandbox`": a flowchart of
  the playbook `sandbox`.
- `docs/images/podman.svg`, under "`podman`: runtime and identity": the
  parts of rootless Podman when a session runs.
- `docs/images/podman-ids.svg`, in the same section: how user numbers in a
  container translate to the VM.
- `docs/images/agentbox.svg`, under "`agentbox`: image, managed settings
  and launcher": what the role `agentbox` makes from the inventory, and
  where a session uses it.

---

## Contents

- [Source and published file](#source-and-published-file)
- [Why the published file is flattened](#why-the-published-file-is-flattened)
- [The rules for a source](#the-rules-for-a-source)
- [The palette](#the-palette)
- [The layout grid](#the-layout-grid)
  - [architecture.svg](#architecturesvg)
  - [claude-code-image.svg](#claude-code-imagesvg)
  - [agent-tools.svg](#agent-toolssvg)
  - [provision.svg](#provisionsvg)
  - [snapshot.svg](#snapshotsvg)
  - [sandbox.svg](#sandboxsvg)
  - [podman.svg](#podmansvg)
  - [podman-ids.svg](#podman-idssvg)
  - [agentbox.svg](#agentboxsvg)
- [Changing a diagram](#changing-a-diagram)
- [Checking it](#checking-it)
- [Checking it against the code](#checking-it-against-the-code)

---

## Source and published file

Each diagram exists twice, under the same name:

| | Where | Written by |
|---|---|---|
| Source | `dev/diagrams/<name>.svg` | hand: classes and CSS custom properties, readable and easy to change |
| Published | `docs/images/<name>.svg` | `dev/flatten-svg.py`, from the source; never edited by hand |

```bash
dev/flatten-svg.py dev/diagrams/<name>.svg docs/images/<name>.svg
```

The script needs Python 3 and nothing else. No drawing tool, nothing to
install. Both files are committed together.

## Why the published file is flattened

A diagram has to render in three kinds of places:

- **GitHub and browsers**, as an `<img>`. Full CSS, including
  `prefers-color-scheme`.
- **Plain SVG viewers** built on librsvg (GNOME's image viewer, GIMP).
  They do not support CSS custom properties: a first version that
  coloured everything with `var(--…)` showed as a black rectangle.
- **ImageMagick's built-in renderer**, the weakest: no multi-class
  selectors, no `fill-opacity`, and no `<tspan>` layout.

So the script makes the published file safe for all three:

- **Colours become attributes.** Every shape and text gets its light
  `fill`, `stroke`, font and size as presentation attributes, which every
  renderer reads.
- **No transparency.** Each `fill-opacity` tint becomes a solid colour,
  the tint blended over the background.
- **CSS holds only the dark override.** The `<style>` block keeps a single
  `@media (prefers-color-scheme: dark)` block that sets only `fill` and
  `stroke`. CSS beats presentation attributes, so a font set there would
  override the monospace attributes. A viewer that ignores the CSS shows
  the light version.
- **Single quotes inside attributes**, so `'Segoe UI'` does not end the
  attribute value.

The classes stay on the elements: they are what the dark block hooks into.

## The rules for a source

- **The `<style>` block starts with the two palettes.** Its first line is
  the light palette on `svg{--bg:…;--fg:…;…}`, its second the dark one
  inside `@media (prefers-color-scheme: dark){svg{…}}`. The script reads
  them from there.
- **One selector per rule after that**, `text` or `.class`: no
  combinators, no nesting. An element with several classes gets them in
  the order of its `class` attribute, so the last one wins, as `chip` does
  in `class="frame b-vm chip"`.
- **No `<tspan>`.** ImageMagick lays it out on top of the text before it.
  A bold word in a sentence is a separate `<text>` with its own `x`.
- **Self-contained.** No `<script>`, no `<foreignObject>`, no external
  fonts or images. Fonts are system stacks: `system-ui, -apple-system,
  "Segoe UI", Roboto, sans-serif`, and `ui-monospace, SFMono-Regular,
  Menlo, Consolas, monospace` for code.
- **Nothing private**, as everywhere in the repository: addresses and
  limits are the example policy's.
- The `data-layer` and `data-part` attributes on the groups, and the
  empty `<g id="sim">`, do nothing in the file: they are unused, and
  harmless.

## The palette

The outline colour of a box is the role that builds it, which the
controller column of the first drawing explains. The tints are what the
script computes for the published file.

| Class | Meaning | Light | Light tint | Dark | Dark tint |
|---|---|---|---|---|---|
| `vm` | `virtualbox_vm` | `#2f6fae` | `#e4ebf3` | `#6aa8e0` | `#17212d` |
| `upd` | `vm_updates` | `#a3386c` | `#ece4eb` | `#e682b0` | `#26202b` |
| `pod` | `podman` | `#13806f` | `#deebec` | `#3cc4b3` | `#14272b` |
| `egr` | `egress_proxy` | `#b8650f` | `#ede6df` | `#f0a35a` | `#2b2623` |
| `box` | `agentbox` | `#6648b8` | `#e4e3f2` | `#a990ec` | `#222435` |
| `tok` | `git_token` | `#94750a` | | `#e0c048` | `#2d2d21` |
| `mu` | not built by a role; muted text | `#5a6575` | `#e8eaee` | `#95a2b4` | `#1b2129` |
| `ok` | allowed path, allowlist | `#1f7f45` | `#dce9e5` | `#5cc77a` | `#192b27` |
| `no` | blocked | `#c23a2f` | `#efe4e6` | `#f07066` | `#271e23` |

Background and text: light `#f4f6f9` and `#18212c`, dark `#0f141b` and
`#e3e8ef`.

The class prefixes: `b-` a box (tint fill, colour stroke), `c-` coloured
text, `s-` a solid swatch, `l-` a line (`l-ok` allowed, `l-no` blocked,
dashed, `l-mu` neutral, `l-box` the image's path), `x` the red cross at a
blocked end, `chip` a small label box with a solid background.

## The layout grid

All diagrams are 1290 px wide and share the conventions below the
first table.

### architecture.svg

`viewBox="0 0 1290 850"`. From left to right:

| Column | x | What |
|---|---|---|
| Controller | 20–225 | playbooks, roles in run order, policy, legend |
| VirtualBox host | 245–1080 | dashed outline |
| VM | 265–1050 | |
| Nested layers | 280–740 | `agent` 280, Podman 296, container 312, Claude Code 328; each step inward is 16 px |
| Egress column | 770–1030 | nftables y 300–410, Squid y 450–590, `ansible` y 640–760 |
| Internet | 1110–1270 | denied hosts y 300–450, allowlist y 480–680 |

Text inside a box starts 16 px from its left edge. Headings are 14 px,
running text 12 px, code 11 px, notes 10 to 11 px. The `stops:` line of
each layer is italic and muted.

The allowed path runs from the Claude Code box at y 470, up the gap at
x 755 into nftables at y 355, down at x 900 into Squid, and out at y 540
through the NAT chip to the allowlist.

### claude-code-image.svg

`viewBox="0 0 1290 1070"`. Four rows inside the VM, with 40 px between
them for the arrows, and the update strip below the VM:

| Row | y | Left | Right |
|---|---|---|---|
| Recipe | 130–290 | `/etc/agentbox/` x 265–505, build or not x 535–745 | |
| Build | 330–565 | `podman build` x 265–745 | Squid x 775–1030, internet x 1090–1270 |
| Storage | 605–725 | image storage x 265–745 | the role's check x 775–1030 |
| Run | 765–845 | launcher x 265–505 | session container x 535–1030 |
| Update | 918–1010 | four steps, 290 px wide, 30 px apart, x 20–1270 | |

The controller sits at x 20–225, y 130–330, and the VM at x 245–1050,
y 90–860. Each build step names the host it needs, right-aligned, in the
`egress_proxy` colour.

### agent-tools.svg

`viewBox="0 0 1290 660"`. The session container at x 20–1270, y 76–480,
holds three boxes in a row, and the strip for the way without the
wrapper sits below it:

| Part | x | y |
|---|---|---|
| Claude Code | 40–370 | 120–360 |
| The wrapper | 430–710 | 120–250 |
| `bwrap`, for each call | 770–1250 | 120–455 |
| The agent's tools, inside `bwrap` | 786–1234 | 300–380 |
| Without the wrapper | 20–1270 | 500–612 |

The arrow Claude writes the tools along runs at y 340 in the
`agentbox` colour, with the managed `CLAUDE.md` named below it; what comes back runs at y 420 from the scripts to the
bottom of the Claude Code box at x 205.

### provision.svg

`viewBox="0 0 1290 1319"`. A flowchart, read from top to bottom, with the
steps numbered 1 to 6:

| Part | x | y |
|---|---|---|
| The main column: steps and questions, centred on x 645 | 480–810 | 80–1307 |
| An existing VM: its memory and CPUs | 20–450 | 390–960 |
| A new VM: checksum list, disk, seed ISO, registration, rollback | 850–1270 | 390–960 |
| The image's download, for a new VM | 520–800 | 533–598 |
| Start and the stops | 930–1270 | 180–1273 |

A question is a diamond in `b-mu`, drawn as a `<path>`: the script does
not flatten `<polygon>`. A step is a box in `b-vm`, a stop one in `b-no`,
reached by a dashed `l-no` line. The tag says whether a step runs once for
all targeted VMs or for each. The branches meet again at y 627, 960 and
1169. When the order of the tasks in the role `virtualbox_vm` or in the
playbook `wait` changes, this drawing changes too.

### snapshot.svg

`viewBox="0 0 1290 1753"`. A flowchart like `provision.svg`, with the same
shapes and lines. The steps are numbered 1 to 7 along the action `take`:

| Part | x | y |
|---|---|---|
| The main column: the request, `take` and the end, centred on x 645 | 450–840 | 80–1733 |
| `restore`, with its stop | 20–325 | 348–895 |
| The pruning, a frame without a fill, `o-vm` | 340–930 | 666–1364 |
| `delete` | 980–1270 | 342–441 |
| The other stops, and a failed take or merge | 930–1270 | 138–1249 |

The questions in the frame are centred on x 540. Each of the first four
has its variable or its reason at the same y in the box "Keep it"; the
fifth, for the next snapshot, goes back up at x 360. The actions meet again
at y 1480. When the playbook, the order of its tasks or what the pruning
keeps changes, this drawing changes too.

### sandbox.svg

`viewBox="0 0 1290 1653"`. A flowchart like `provision.svg`, with the same
shapes and lines. The steps are numbered 1 to 6, as in the list below it in
`docs/design.md`:

| Part | x | y |
|---|---|---|
| The main column: steps and questions, centred on x 645 | 450–840 | 80–1641 |
| The warning about an older collection | 20–380 | 249–314 |
| What `--tags` and `--check` change, as plain text | 20–400 | 476–596 |
| The role `agentbox`, a frame without a fill, `o-box` | 20–860 | 708–1500 |
| An image's build, inside that frame | 40–380 | 950–1015 |
| The stops | 930–1270 | 587–1475 |

A step has the colour of its role, and `b-mu` where the playbook itself
does it. The tag names the option that selects the role, `always` for a
step that runs with any tag, or `per image`. The branches meet again at
y 342 and 1155. When the playbook, the order of the tasks in one of the
four roles or what they check changes, this drawing changes too.

### podman.svg

`viewBox="0 0 1290 740"`. The VM holds the account `agent`, and beside it
what `agent` does not run:

| Part | x | y |
|---|---|---|
| The VM | 20–1270 | 76–680 |
| The account `agent`, a frame without a fill, `o-pod` | 40–990 | 112–660 |
| The launcher and `podman` | 60–360, 440–770 | 152–234 |
| Five helpers, 174 px wide, 10 px apart | 60–970 | 292–391 |
| The session container | 60–970 | 427–640 |
| Settings in `/etc`; nftables and Squid | 1010–1250 | 152–251; 292–391 |
| The legend | 20–1270 | 704–716 |

One line runs from `podman` to y 268 and branches to the helpers. Text in
a helper starts 12 px from its left edge.

### podman-ids.svg

`viewBox="0 0 1290 560"`. Users in the container at x 20–500, the VM at
x 760–1270, both y 80–410. The two boxes an arrow joins have the same y:
196–278 for `dev` and `agent`, 304–386 for everyone else and the range.
The image build is a strip below, y 434–540. The range is the example
policy's. When the launcher's `--userns` option changes, this drawing
changes too.

### agentbox.svg

`viewBox="0 0 1290 940"`. Three columns, read from left to right, with an
arrow from each setting to what it becomes and on to where it is used:

| Column | x | y |
|---|---|---|
| The inventory's settings | 20–290 | 134–874 |
| What the role makes, inside the VM | 360–770 | 134–874 |
| The session container, one box beside the first five rows | 840–1250 | 134–666 |
| Linked sessions; the editor container | 840–1250 | 690–772; 792–874 |
| The VM | 340–1270 | 76–894 |
| The legend | 20–1270 | 906–921 |

A row's boxes share their y, and the text in the session container is
centred on the arrow it belongs to. A dashed outline, the class `opt`,
marks a part that is there only if the inventory sets it. When the role
makes something new, or a session gets another mount from it, this drawing
changes too.

## Changing a diagram

- Edit the source in `dev/diagrams/`, then run `dev/flatten-svg.py` and
  commit both files.
- Copy a neighbouring element of the same kind and change its text and
  position. That keeps its classes.
- Check that the text fits: about 6.2 px per character for 12 px text and
  6.6 px for 11 px code.
- A new colour: add it to both palette lines of the source, and a row to
  the table above.
- When the design changes what a part does, the diagram changes in the
  same commit, like any other doc file.

## Checking it

```bash
python3 dev/tests/test-diagrams.py                # each published file is what its source makes
xmllint --noout docs/images/<name>.svg            # well-formed XML
convert docs/images/<name>.svg /tmp/<name>.png    # ImageMagick's own renderer: the strictest
```

Then open it in a browser in both themes. In ImageMagick's render, the
arrowheads and some letter spacing are missing; that is expected. Black
or missing boxes mean the published file was edited by hand, or a rule
for the source was broken.

## Checking it against the code

Before each release test ([dev/releasing.md](releasing.md#how-to-release)),
the diagrams whose code changed since the last release are compared with
it. This lists the changed files:

```bash
git diff --name-only "$(git describe --tags --abbrev=0)" -- roles playbooks examples docs/design.md
```

| Diagram | Depends on |
|---|---|
| `architecture.svg` | in `roles/agentbox/`: `templates/agentbox.j2`, for the options and every mount, and `templates/managed-settings.json.j2`; `roles/egress_proxy/`; `roles/podman/`; the playbooks `provision`, `sandbox` and `git_token`; `playbooks/snapshot.yml` and `roles/virtualbox_vm/tasks/snapshot.yml`; `roles/virtualbox_vm/templates/user-data.j2`; the values in `examples/group_vars/` and `examples/host_vars/` |
| `claude-code-image.svg` | in `roles/agentbox/`: `templates/Containerfile.j2`, `tasks/image.yml`, `tasks/main.yml`, `templates/agentbox.j2`, `defaults/main.yml`; the versions and the allowlist in `examples/group_vars/` |
| `agent-tools.svg` | `docs/design.md`, "Tools the agent writes for itself", as long as it is only planned; `roles/agentbox/templates/managed-settings.json.j2`, for what happens today |
| `provision.svg` | `playbooks/provision.yml`, `playbooks/wait.yml`, `roles/virtualbox_vm/tasks/` but `snapshot.yml` and `destroy.yml` |
| `snapshot.svg` | `playbooks/snapshot.yml`; in `roles/virtualbox_vm/`: `tasks/snapshot.yml`, and the snapshot variables in `defaults/main.yml` |
| `sandbox.svg` | `playbooks/sandbox.yml`; `tasks/` in the roles `vm_updates`, `podman`, `egress_proxy` and `agentbox`, but `git_token.yml` |
| `podman.svg` | `roles/podman/`, `roles/agentbox/templates/agentbox.j2`, `roles/egress_proxy/templates/containers.conf.j2` |
| `podman-ids.svg` | `roles/podman/tasks/main.yml` and `defaults/main.yml`; in `roles/agentbox/`: `templates/agentbox.j2`, `tasks/image.yml`, `defaults/main.yml` |
| `agentbox.svg` | `roles/agentbox/` but `tasks/git_token.yml`; the variables in `examples/group_vars/` |

- Read every statement in the diagram against those files, words such as
  "only", "never" and "all" first: they go wrong when something is added.
- A commit that changes a file in the table does this at once, for the whole
  diagram and not only for the parts it redraws: the line under the title and
  the boxes it leaves alone can have become wrong too.
- Follow each step that can fail to the end of the run: what still runs after
  it, whether the VM is on or off then, and how the run ends. A `rescue` or an
  `ignore_errors` added to a role changes that.
- The text alternative, in the doc that shows the diagram, says the same as
  the diagram and is checked with it.
- A file that a diagram turns out to depend on and that is missing here is
  added to the table. A new diagram gets a row.
