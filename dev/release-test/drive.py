#!/usr/bin/env python3
"""Runs a command on a terminal of its own and answers its questions.

    drive.py <log> <answer,answer,...> <command> [argument ...]

The terminal is 120 by 40. Each question that ends in [y/N] or [y/N/d] gets the
next answer, n once there are none left, and a diff shown in less is left with
q. The log is what the terminal got, and a last line with the exit code.
"""
import fcntl
import os
import pty
import re
import struct
import sys
import termios

QUESTION = re.compile(rb"\[y/N(/d)?\] (\(d: show the diff\) )?$")


def main():
    log = open(sys.argv[1], "wb")
    answers = [a for a in sys.argv[2].split(",") if a]
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
        os.environ["TERM"] = "xterm"
        os.execvp(sys.argv[3], sys.argv[3:])
    seen, pages = b"", 0
    while True:
        try:
            data = os.read(fd, 65536)
        except OSError:
            break
        if not data:
            break
        log.write(data)
        log.flush()
        seen += data
        if b"q: back to the question" in seen:
            seen = b""
            pages += 1
            os.write(fd, b"q")
        elif QUESTION.search(seen):
            seen = b""
            os.write(fd, ((answers.pop(0) if answers else "n") + "\n").encode())
    rc = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    log.write(b"\nrc=%d unused=%d pages=%d\n" % (rc, len(answers), pages))


main()
