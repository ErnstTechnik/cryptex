#!/usr/bin/env python3
# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""export_public.py -- feeds the public repository from this one (REQ-Cryptex-F-Distribution-0002).

Copies the files that git tracks here, less the internal notes (EXCLUDE), into the destination folder. A file that the destination tracks and that is no longer
exported is removed; anything untracked there is left alone. Nothing is committed and nothing is pushed: the maintainer does that.

usage: export_public.py [-h] [--dest DIR] [--list]
Exit status: 0 = done; 1 = refused (tracked files of this repository are modified, or the destination is not empty and is not a git repository).
Example:  tools/export_public.py --dest ../cryptex
"""
import argparse
import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
# the brief of the assistant, the working list, a trial file, and the history of the trials: test pieces, journal, design notes, dated decisions (docs/Design.md tells it for the public)
EXCLUDE = ("CLAUDE.md", "TODO.md", "model/parameters_2rings.toml", "requirements/Traceability.md", "tests/test_bench.py", "bench/", "docs/bench/", "docs/design-notes/")


def internal(name):
    return any(name == e or (e.endswith("/") and name.startswith(e)) for e in EXCLUDE)


def git_files(root):
    run = subprocess.run(["git", "-C", root, "ls-files", "-z"], capture_output=True, text=True, check=True)
    return [f for f in run.stdout.split("\0") if f]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Copies this repository, less the internal notes, into the public one. Commits and pushes nothing.",
                                 epilog="Exit status: 0 done, 1 refused.\nExample:  tools/export_public.py --dest ../cryptex", formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dest", default=os.path.join(REPO, "..", "cryptex"), help="the folder of the public repository (default: ../cryptex)")
    ap.add_argument("--list", action="store_true", help="only list the files that would be copied")
    args = ap.parse_args(argv)
    files = [f for f in git_files(REPO) if not internal(f)]
    if args.list:
        print("\n".join(files))
        return 0
    if subprocess.run(["git", "-C", REPO, "diff", "--quiet", "HEAD"]).returncode != 0:
        print("export_public.py: tracked files are modified: commit them first, so that what is exported is a known version", file=sys.stderr)
        return 1
    dest = os.path.abspath(args.dest)
    is_repo = os.path.isdir(os.path.join(dest, ".git"))
    if not is_repo and os.path.isdir(dest) and os.listdir(dest):
        print("export_public.py: %s is not empty and is not a git repository: nothing written" % dest, file=sys.stderr)
        return 1
    gone = [f for f in git_files(dest) if f not in files] if is_repo else []
    for f in gone:
        path = os.path.join(dest, f)
        if os.path.isfile(path):
            os.remove(path)
        folder = os.path.dirname(path)
        while folder != dest and os.path.isdir(folder) and not os.listdir(folder):     # no empty folder left behind
            os.rmdir(folder)
            folder = os.path.dirname(folder)
    for f in files:
        target = os.path.join(dest, f)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(os.path.join(REPO, f), target)
    print("export_public.py: %d files copied to %s, %d removed, %d internal files left out" % (len(files), dest, len(gone), len(git_files(REPO)) - len(files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
