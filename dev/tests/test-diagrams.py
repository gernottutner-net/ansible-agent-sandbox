#!/usr/bin/env python3
"""Tests that each diagram's published file is what its source makes.

    python3 dev/tests/test-diagrams.py

Runs dev/flatten-svg.py on every source in dev/diagrams/, into a temporary
directory, and compares the result with the file in docs/images/. It does not
read what a diagram says. See dev/diagrams.md, "Checking it".
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCES = f"{ROOT}/dev/diagrams"
PUBLISHED = f"{ROOT}/docs/images"


def svgs(directory):
    return {name for name in os.listdir(directory) if name.endswith(".svg")}


def read(path):
    with open(path, "rb") as file:
        return file.read()


def main():
    sources, published = svgs(SOURCES), svgs(PUBLISHED)
    assert sources, f"no diagram in {SOURCES}"
    problems = [f"docs/images/{name} has no source in dev/diagrams/" for name in published - sources]
    problems += [f"dev/diagrams/{name} has no published file in docs/images/" for name in sources - published]
    with tempfile.TemporaryDirectory() as tmp:
        for name in sources & published:
            subprocess.run(
                [sys.executable, f"{ROOT}/dev/flatten-svg.py", f"{SOURCES}/{name}", f"{tmp}/{name}"], check=True)
            if read(f"{tmp}/{name}") != read(f"{PUBLISHED}/{name}"):
                problems.append(f"docs/images/{name} differs from its source: "
                                f"dev/flatten-svg.py dev/diagrams/{name} docs/images/{name}")
    if problems:
        sys.exit("\n".join(sorted(problems)))
    print("ok")


if __name__ == "__main__":
    main()
