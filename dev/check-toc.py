#!/usr/bin/env python3
"""Checks the links between the doc files, and their tables of contents.

    python3 dev/check-toc.py

Reads README.md, docs/*.md and all .md files under dev/. Reports a link to a heading or a
file that does not exist, and a heading of level 2 or 3 that no link in its
own file names, so that is missing from the table of contents. Exit code 1
if it found something. See dev/linting.md, "Links and tables of contents".
"""
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def slug(heading):
    """The anchor GitHub gives a heading."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).replace("`", "")
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def scan(path):
    """The headings of a file, as (level, anchor), and its links; code blocks left out."""
    headings, links, seen, code = [], [], {}, False
    with open(path, encoding="utf-8") as f:
        for line in f:
            if re.match(r"\s*```", line):
                code = not code
                continue
            if code:
                continue
            m = re.match(r"(#+) (.*)", line)
            if m:
                anchor = slug(m[2])
                n = seen.get(anchor, 0)
                seen[anchor] = n + 1
                headings.append((len(m[1]), f"{anchor}-{n}" if n else anchor))
            links += re.findall(r"\]\(([^)\s]+)\)", line)
    return headings, links


def main():
    os.chdir(ROOT)
    files = ["README.md"] + sorted(glob.glob("docs/*.md") + glob.glob("dev/**/*.md", recursive=True))
    docs = {f: scan(f) for f in files}
    problems = []
    for f, (headings, links) in docs.items():
        for link in links:
            if re.match(r"[a-z]+:", link):
                continue
            path, _, anchor = link.partition("#")
            target = os.path.normpath(os.path.join(os.path.dirname(f), path)) if path else f
            if not os.path.exists(target):
                problems.append(f"{f}: no such file: {link}")
            elif anchor and target.endswith(".md"):
                known = docs[target][0] if target in docs else scan(target)[0]
                if anchor not in [a for _, a in known]:
                    problems.append(f"{f}: no such heading: {link}")
        for level, anchor in headings:
            if level in (2, 3) and anchor not in ("contents", "table-of-contents") and "#" + anchor not in links:
                problems.append(f"{f}: not in the table of contents: #{anchor}")
    print("\n".join(problems + [f"{len(files)} files, {len(problems)} problems"]))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
