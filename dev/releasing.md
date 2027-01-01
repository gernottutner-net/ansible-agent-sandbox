# Releasing

When this collection gets a new version, which number it gets, and how a
release is made: the signed tag, the push, the GitHub release and the
announcement. Users install from Git and pin a tag, so the tag is the
release.

---

## Contents

- [What a tag means](#what-a-tag-means)
- [When a release is due](#when-a-release-is-due)
- [Which version](#which-version)
- [How to release](#how-to-release)
- [The release-signing key](#the-release-signing-key)
- [GitHub releases](#github-releases)
- [Announcing](#announcing)

---

## What a tag means

A tag `vX.Y.Z` is a promise: this commit passed the release tests, the
maintainer signed it, and it can be pinned.

- **A pushed tag is never moved or deleted.** Whoever pinned it must keep
  getting exactly that code, and a signature over a moved tag would vouch
  for something else. A broken release is fixed by a new tag, never by
  moving the old one. Before the push, a tag may still be redone.
- **Signed from `v0.7.1` on.** The tags `v0.1.0` to `v0.7.0` are annotated
  but unsigned, and stay so: signing them now would mean replacing pushed
  tags.
- **Not every commit on `main` is tagged.** `main` is what comes next.
  Changes collect under `[Unreleased]` in CHANGES.md until a release is due.

## When a release is due

- **Something broken or insecure is released at once.** The release takes
  along what has collected on `main`, so the checks owed for that run first.
- **Everything else collects** under `[Unreleased]`, until the maintainer
  calls a release: when a theme is finished, or about once a week. Several
  changes then share one test run, one upgrade and one announcement.
- **Each commit that changes behaviour adds the checks it owes** to
  [dev/release-tests.md, "To test before the next release"](release-tests.md#to-test-before-the-next-release).
  A release is made only when that list is empty.
- **Docs only:** none is due, except for docs that mislead about installing
  or about security ([Which version](#which-version)).

## Which version

Semver, below 1.0.0 until the extension points are stable.

| Change | Version | Examples |
|---|---|---|
| A bug fix, with no change to variables or to behaviour a user would notice | **patch**, 0.1.**1** | a task that fails on a fresh VM; a wrong default path |
| A new feature or variable, a behaviour change, or anything that breaks an existing setup (below 1.0, breaking changes are minor too) | **minor**, 0.**2**.0 | a new extension point; a renamed variable; a new Claude Code version, which rebuilds the image and changes what runs |
| Docs only | **none**: they wait on `main` for the next release | a new explanation; a fixed typo |
| Docs that fix something misleading about installing or about security | **patch** | a wrong install line; a wrong claim about what the sandbox protects |
| Extension points stable, and compatibility promised from then on | **1.0.0** | |

When `[Unreleased]` holds changes of several kinds, the highest one decides:
fixes collected with one new feature make a minor release.

## How to release

1. The changes are in CHANGES.md under `[Unreleased]`.
2. `meta/updates.yml` has an entry for the release, newest first: the
   playbook runs an existing install needs, whether the image recipe
   changed and the new default tag, the new variables, and the controller
   scripts from `examples/` that are new or changed. It says what
   "Action needed on an existing install" says in CHANGES.md; the
   playbook `update_check` reads it. A release with nothing to do still
   gets an entry, with an empty `run`.
3. The diagrams whose code changed since the last release, and their text
   alternatives, have been compared with it, and corrected where they were
   wrong: [dev/diagrams.md](diagrams.md#checking-it-against-the-code). This
   comes before the release tests, since no other change goes to `main`
   after them.
4. The release tests from [dev/release-tests.md](release-tests.md)
   that the changes need have run, once for all of them, on one commit, and
   are recorded in
   [dev/release-test-runs.md](release-test-runs.md): the full run
   for code changes, or the
   [smaller run](release-tests.md#a-smaller-run) where only
   controller scripts changed; the upgrade test from the previous tag where
   a role changed; the known-unknowns session where Claude Code, the managed
   settings or the launcher changed; and the checks under "To test before
   the next release". No other change goes to `main` between that commit and
   the release. If a check fails, the change is fixed, and every step and
   check the fix can affect runs again, or it is reverted and waits for a
   later release. Trying a change on a deployed VM
   before that, as [dev/testing.md](testing.md) describes, does not
   count as a release test.
5. `galaxy.yml` has the new version, and so have the README's pinned
   install examples: the command and `requirements.yml` under "Install",
   the command under "Updating the collection".
6. CHANGES.md: `[Unreleased]` becomes `## [x.y.z] - <date> — <name>`, under
   a fresh empty `[Unreleased]`.
7. One commit on `main`, subject `Release vX.Y.Z — <name>`. Without a
   name, the bare version in the heading, the subject and the tag message.
8. The maintainer signs the tag, by hand in their own terminal, never
   through an agent ([the key](#the-release-signing-key)), and only once the
   commit of step 7 exists: the tag goes on the commit checked out at that
   moment. An agent gives the command only after that commit.
   `SSH_AUTH_SOCK=` leaves the ssh-agent out, so the passphrase is asked
   in the terminal, not in a window of the agent's:
   ```bash
   SSH_AUTH_SOCK= git tag -s vX.Y.Z -m "vX.Y.Z — <name>"
   git verify-tag vX.Y.Z
   ```
   Paste the first command on its own: lines pasted after it could land
   in the passphrase prompt.
   A cancelled passphrase prompt still leaves the tag behind, unsigned,
   and a second `git tag -s` then fails with "already exists". Delete it
   with `git tag -d vX.Y.Z` and sign again; never push an unsigned tag.
9. The tag checked, then `main` and the tag pushed together. The install has
   to name `X.Y.Z`, and the push runs only if the tag is on the last commit of
   `main`:
   ```bash
   ansible-galaxy collection install "git+file://$PWD,vX.Y.Z" -p "$(mktemp -d)"
   ```
   ```bash
   if [ "$(git rev-parse 'vX.Y.Z^{commit}')" = "$(git rev-parse main)" ]
   then git push origin main vX.Y.Z
   else echo "NOT pushed: the tag is not on the last commit of main"
   fi
   ```
   The release tests cannot see a wrong tag, since they raise the version in a
   copy of their own. `v0.28.0` was pushed with its tag one commit too early.
10. The GitHub release created from the tag the same day (below).
11. If `docs/images/README_banner.png` changed, it is uploaded again under
    Settings → General → Social preview.
12. The release announced on Mastodon and X, by hand, once the GitHub
    release is up ([Announcing](#announcing)).

## The release-signing key

One personal SSH key signs the release tags of all the maintainer's
projects. It is separate from the login key, and it signs tags only, not
commits. Set up once, in your own terminal, because the passphrase is
typed there:

```bash
# The key's file: any path you choose, the same for all your projects.
key=~/.ssh/id_ed25519_release_signing

# 1. The key, once for all projects. -C is a label, public once the key is
#    in allowed_signers (without it ssh-keygen writes user@host); -a 100
#    makes every guess at the passphrase costlier.
ssh-keygen -t ed25519 -a 100 -C "release signing" -f "${key:?}"

# 2. Register the .pub file on GitHub as a Signing Key, once:
#    Settings → SSH and GPG keys → New SSH key → Key type: Signing Key.
#    Its fingerprint is then public outside this repository.
cat "${key:?}.pub"
```

Then in each clone of the repository, also once:

```bash
key=~/.ssh/id_ed25519_release_signing

# 3. Signing format and key, for tags only. No commit.gpgsign, no
#    tag.gpgsign: each release is signed explicitly.
git config gpg.format ssh
git config user.signingkey "${key:?}.pub"

# 4. allowed_signers, committed: the commit address, namespaces="git" and
#    the public key, one line. It is in the repository already; a new key
#    adds a line, and a retired key's line stays, so old tags still verify.
printf '%s namespaces="git" %s\n' "$(git config user.email)" "$(cat "${key:?}.pub")" >> allowed_signers
git config gpg.ssh.allowedSignersFile allowed_signers
```

Keep the key out of the ssh-agent, or add it only briefly
(`ssh-add -t 300 "${key:?}"`, with `key` set as above), so agent sessions
cannot sign. Signing does not need the agent: with `SSH_AUTH_SOCK` empty,
as in step 7, `ssh-keygen` reads the key file and asks for its
passphrase in the terminal. A desktop's agent, such as GNOME Keyring's,
asks in a window of its own instead.

How users verify a tag is in the README,
["Verifying a release"](../README.md#verifying-a-release).

## GitHub releases

- **One GitHub release per tag, always.** The Releases page is where people
  look first, and watching a repository for releases notifies only on
  releases, not on tags.
- **Title** `vX.Y.Z — <name>`, the same as the tag message.
- **Notes**, short: what changed for a user, anything that needs action
  (for example "rename `x` to `y` in your group_vars"), the install line
  pinned to the tag, and a link to CHANGES.md at the tag. Links point at
  `blob/vX.Y.Z/…`; relative links do not resolve in release notes.
- **0.x releases are not marked as pre-release.** Semver below 1.0 already
  says the interface may change, and on GitHub a pre-release is never the
  latest. Pre-release is for a real release candidate only, such as
  `v0.2.0-rc.1`, tested by others before the release. Pre-releases for
  work released in steps are open, and need the collection to compare
  its versions as SemVer first: issue #18.
- **"Set as the latest release"** for every regular release.
- **No build artefacts attached.** The collection is installed from Git; a
  `tar.gz` would be a second way in that nobody uses.

## Announcing

- **By hand, from the template below.** At a release every few weeks a
  post takes two minutes and can say what is interesting about this one;
  an automated "vX.Y.Z released" cannot. An agent may draft it; the
  maintainer posts it.
- **"Release Announcement:" or "Bug Fix:" first**, alone on its line and
  followed by an empty line, so the post says at once what it is. "Bug
  Fix:" for a release that only fixes something broken, a patch by
  [Which version](#which-version), such as `v0.9.1`; "Release
  Announcement:" for every other.
- **Then the version and the name, what changed, and the title.** "sacVB"
  with the version and the release name on a line of its own, then the
  headline change and, on Mastodon, one or two concrete points a user
  would care about, from the release notes. The README's title "sacVB: a
  sandbox for agentic coding on VirtualBox" comes after them, for readers
  who do not know the project.
- **Link the repository, not the release page.** The repository page
  carries the social preview banner as its `og:image`, from which X and
  Mastodon build the link card; a release page always carries GitHub's
  generated release card instead (checked with `v0.3.0`). The version is in
  the post's first lines, and the README's install line is pinned to the
  tag.
- **Hashtags, the same set on both:**
  `#Ansible #VirtualBox #Podman #ClaudeCode #AgenticCoding #Sandbox`.
  On Mastodon, with no algorithm, they are how a post is found. CamelCase
  for words joined together, so screen readers say them right.
- **X: the link in the first reply**, not in the post, which is widely
  reported to get less reach with an outside link.
- **X: 280 characters**, a link counts as 23. On X the points shrink to
  one short sentence, so the full set of hashtags fits.
- **The banner as an image, with alt text**, only where a post has no
  link card: `docs/images/README_banner.png`, and its alt text from the
  README.

Mastodon:

```text
Release Announcement:

sacVB vX.Y.Z — <name>

<the headline change, in one line>

- <point 1>
- <point 2>

sacVB: a sandbox for agentic coding on VirtualBox

https://github.com/gernottutner-net/ansible-agent-sandbox

#Ansible #VirtualBox #Podman #ClaudeCode #AgenticCoding #Sandbox
```

X, and the link as the first reply:

```text
Release Announcement:

sacVB vX.Y.Z — <name>

<one short sentence>

sacVB: a sandbox for agentic coding on VirtualBox

#Ansible #VirtualBox #Podman #ClaudeCode #AgenticCoding #Sandbox
```

For a bug-fix release, `Bug Fix:` replaces `Release Announcement:` in
both. Without a release name, the line is `sacVB vX.Y.Z` alone.
