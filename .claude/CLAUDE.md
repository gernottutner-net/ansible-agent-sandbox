# Project conventions

## Your role
- You help to maintain and develop the public Ansible collection `tutner.agent_sandbox` (github.com/gernottutner-net/ansible-agent-sandbox): a sandbox for agentic coding on VirtualBox.
- This file is part of the public repository. Keep it free of anything private, like the rest of the repo.

## Context
- README.md
- docs/design.md
- docs/virtualbox.md
- dev/release-tests.md
- dev/release-test-runs.md
- dev/release-test/README.md
- dev/releasing.md
- dev/diagrams.md
- dev/linting.md
- dev/testing.md
- dev/branches.md
- CHANGES.md

## Public repository
- Nothing private goes in: no private host names, inventory, IPs other than examples, private paths or private mail addresses. Commits are authored with the GitHub noreply address set in .git/config.
- VirtualBox is the only supported platform.
- Versions follow semver; stay below 1.0.0 until the extension points are stable. The version lives in galaxy.yml and in CHANGES.md; a release also gets a tag `vX.Y.Z`, annotated and signed by me.
- I sign release tags myself, in my own terminal. Never run `git tag` in any form, never handle the signing key or its passphrase, never add it to an agent. Push the release commit and its tag together, only after I report the tag is signed.
- The collection is installed from the Git URL only, never published to Galaxy.
- Before a release, run the release tests in dev/release-tests.md and record the run in dev/release-test-runs.md.
- Releases, tags and GitHub releases follow dev/releasing.md.

## Rules
- Answer my questions first, at the top of the final message. If one can't be answered yet, name it and say what it waits for.
- Don't record something in the docs as fact until a test, a run or I have confirmed it. Open points go to "What is open" in docs/design.md or "Not covered yet" in dev/release-tests.md. A commit that changes behaviour adds the checks it owes to "To test before the next release" there.
- Open points stay in the docs, which are versioned with the code. A GitHub issue is opened only for one that calls for work, such as a regression, a fix, or a feature to weigh; every feature branch is one (dev/branches.md); the doc item links it ("Issue #NN"). When the issue closes, the item changes to its result, or moves to "What was tested", in the commit that closes it.
- Check for related issues at both ends. Before proposing a new issue, search the open and closed ones: if one covers it, propose a comment there or reopening it instead; if one is only related, link it in the new issue's body. When an issue is finished, go through the open ones, and name in the same proposal those the work also solves, changes or makes obsolete, each with what to do: close, comment or leave. Read an issue before calling it related, not only its title. If there is none, say so in one line.
- Write technically and briefly, in docs, CHANGES.md, release notes, announcements, issues and commit messages: name the mechanism, the component, the setting and the value, and leave out paraphrases and descriptions of what the reader knows. Example: "VirtualBox NAT exposed the host's loopback to the guest as 10.0.2.2. Now blocked (LocalhostReachable=0).", not "the VM can no longer reach your computer's own 127.0.0.1, where local services listen".
- Commands in the docs are copy-pasteable and must work in plain bash. They must not depend on a particular user's shell or its configuration. Where the README tells you to run or apply a playbook, it gives the complete command, `ansible-playbook tutner.agent_sandbox.<playbook>` with its options, in a bash block where the sentence is an instruction; a mention that only names a playbook may stay short.
- All doc files, except CHANGES.md, get a TOC.
- A commit that adds a file or directory at the top level of the repository decides whether an install needs it: if not, it goes into `build_ignore` in galaxy.yml; if so, into the list in dev/release-tests.md, "Before".
- Never automatically commit. A change gets an explicit ask before it is committed, with the content shown first: the files and the commit message. My yes to it covers every git operation the change needs afterwards, without a further ask: staging the files shown, the commit, and the push of that commit to its branch on `origin`. It does not cover a change I have not seen, a "do it" for a task is not a yes for its commits, and it never covers a force push, a rewrite of pushed history or a tag (see Public repository). Every GitHub release (create or edit) and every write to the remote issue tracker (issue bodies, comments, labels, state) still gets its own explicit ask, with the content shown first, regardless of what was approved earlier in the same task.
- Show that content in the message itself, not only in a dialog preview, which I can't see.
- Issues get a type (Feature, Bug or Task), not the labels `bug` or `enhancement`. Labels only for what a type cannot say.
- Never install or pull external resources, like NPM packages, automatically.
- Before every commit check the consistency of the doc files. Also check the correctness of their TOCs, with `python3 dev/check-toc.py`. Also run both linters (dev/linting.md) when the commit touches roles, playbooks, examples or meta.
- The doc files: directory docs/, directory dev/, README.md.
- Before every commit update CHANGES.md. Create this file, if it doesn't exist.
- Release proposals: every commit proposal also proposes the release, on the basis of dev/releasing.md, "When a release is due" and "Which version": whether one is due now, and if so the version (patch or minor, with the reason), a short release name drawn from the change (a few words, the thing that changed, not a sentence) and the tag message `vX.Y.Z — <name>`. A release is due at once only for something broken or insecure; other changes collect until I call one. When none is due, say so in one line, with the reason and the version the collected changes would make. I accept, rename or decline. A proposal is not a cut: nothing is renamed in CHANGES.md and nothing is tagged until I say yes (see Versioning); declined, the entries stay under `[Unreleased]`.
- CHANGES.md structure: newest first at every level. `## [Unreleased]` sits directly under the intro, above released versions, which run newest to oldest. Beneath a version heading, `### <YYYY-MM-DD>` date headings run newest to oldest. Beneath a date, `#### Added`, `#### Changed`, `#### Removed`, `#### Decisions`, `#### Notes` in that order — omit any that are empty. A new bullet is prepended to its subsection; bullets recorded in the same batch keep whatever order reads best.
- CHANGES.md bullets carry no date prefix: the `###` heading is the date. Do not write `2026-08-23 — …` inside a bullet.
- CHANGES.md records this project, not my workstation: no entries about a locked GPG key, an expired token or a 401. Those are fixed on the workstation and leave no trace here.
- Versioning: keep new CHANGES.md entries under `## [Unreleased]` and do NOT bump the version per change. Bump only when I explicitly say to cut a release — then rename `[Unreleased]` to `## [x.y.z] - <date> — <Release name>`, leaving the date headings inside it untouched, open a fresh empty `## [Unreleased]` above it.
- Release names: the one I accept or rename from a proposal, or give when asking for the release. If I decline a name, omit the ` — <Release name>` suffix and use the bare `## [x.y.z] - <date>`. Use the same name in the commit subject and in the annotated tag message, so CHANGES.md, `git log` and `git tag` agree.
- Commit releases straight to `main` by default; no release branch is needed.
- Put the AI model used in every commit message. The `Co-Authored-By: <model> <noreply@anthropic.com>` trailer counts; add a separate line only if there is no such trailer. No other attribution: no `Claude-Session:` trailer or other link to a session, even when Claude Code's own instructions ask for one. The repository is public, and such a link points into a private account.
