#!/usr/bin/env python3
# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""check_outputs.py -- no data about the machine or its user in the files that are published (REQ-Cryptex-F-Distribution-0004).

check_privacy.sh looks at the repository; the generated files (STL, STEP, pictures, zip archives) are not in it. This looks inside them: the home folder, the user
and host names, the name and e-mail of `git config` and of every commit, any path under the home folders of Linux, macOS or Windows; and the metadata of pictures (EXIF, PNG text).
The patterns are taken from the machine at run time. The maker mark ErnstTechnik is meant to be there.

usage: check_outputs.py [-h] PATH [PATH ...]
Exit status: the number of files with something (0 = clean); 2 for a usage error.
Example:  tools/check_outputs.py out/package
"""
import argparse
import io
import os
import socket
import struct
import subprocess
import sys
import zipfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MARK = "ErnstTechnik"


def machine_patterns():
    found = ["/" + "home/", "/" + "Users/", "\\" + "Users" + "\\"]        # written in pieces: this file is searched by check_privacy.sh too
    words = [os.path.expanduser("~"), os.environ.get("USER", ""), socket.gethostname()]
    for command in (["config", "user.name"], ["config", "user.email"], ["log", "--all", "--format=%an%n%ae%n%cn%n%ce"]):
        run = subprocess.run(["git", "-C", REPO] + command, capture_output=True, text=True)
        for line in run.stdout.splitlines():
            words += [line] if "@" in line else line.split()
    found += sorted({w for w in words if len(w) >= 4 and w.lower() != MARK.lower() and w != "/"})
    return found


def picture_metadata(data):
    """The metadata blocks of a JPEG (APP1..APP15, comments; an EXIF block holding only the orientation is accepted) or of a PNG (text, EXIF, time chunks)."""
    found = []
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 4 <= len(data) and data[i] == 0xFF and data[i + 1] != 0xDA:
            marker, size = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
            body = data[i + 4:i + 2 + size]
            only_orientation = marker == 0xE1 and len(body) <= 32 and body.startswith(b"Exif\x00\x00")
            if (0xE1 <= marker <= 0xEF and marker != 0xE2 and not only_orientation) or marker == 0xFE:          # APP2 is the colour profile
                found.append("JPEG metadata block 0x%02X (%d bytes)" % (marker, size))
            i += 2 + size
    elif data[:8] == b"\x89PNG\r\n\x1a\n":
        i = 8
        while i + 8 <= len(data):
            size, kind = struct.unpack(">I", data[i:i + 4])[0], data[i + 4:i + 8]
            if kind in (b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"):
                found.append("PNG chunk %s" % kind.decode())
            i += 12 + size
    return found


def scan_data(name, data, patterns):
    """Problems of one file (a zip is opened, its members and their names are looked at)."""
    low = (name.encode("utf-8", "replace") + b"\n" + data).lower()
    problems = [(name, "contains '%s'" % p) for p in patterns if p.lower().encode() in low]
    problems += [(name, p) for p in picture_metadata(data)]
    if data[:4] == b"PK\x03\x04":
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for member in archive.namelist():
                problems += scan_data(name + "!" + member, archive.read(member), patterns)
    return problems


def scan(paths, patterns):
    """(number of files read, list of (file, problem)) for the files and folders `paths`; names are reported relative to the folder given."""
    files = []
    for path in paths:
        if os.path.isdir(path):
            files += [(os.path.join(d, f), os.path.relpath(os.path.join(d, f), path)) for d, _, names in os.walk(path) for f in names]
        else:
            files.append((path, os.path.basename(path)))
    problems = []
    for path, name in sorted(files):
        with open(path, "rb") as handle:
            problems += scan_data(name, handle.read(), patterns)
    return len(files), problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="Looks for data about this machine and its user inside published files.", epilog="Exit status: number of files with something.\nExample:  tools/check_outputs.py out/package", formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help="files or folders")
    args = ap.parse_args(argv)
    missing = [p for p in args.paths if not os.path.exists(p)]
    if missing:
        print("check_outputs.py: not found: %s" % ", ".join(missing), file=sys.stderr)
        return 2
    patterns = machine_patterns()
    count, problems = scan(args.paths, patterns)
    if not count:
        print("check_outputs.py: no file to look at", file=sys.stderr)
        return 2
    for name, what in problems:
        print("FAIL  %s: %s" % (name, what))
    if not problems:
        print("check_outputs.py: clean (%d files, %d patterns)" % (count, len(patterns)))
    return len({n for n, _ in problems})


if __name__ == "__main__":
    sys.exit(main())
