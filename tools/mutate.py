#!/usr/bin/env python3
# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""mutate.py -- can the checks fail? (REQ-Cryptex-F-Build-0002)

Breaks the design in a copy (a parameter pushed past what a check allows, or a piece of the code replaced) and requires that the named
check changes to the expected status, or that the named unit test fails. A check that cannot fail proves nothing. The unmodified copy is
checked first: a mutation counts only for a check whose status it CHANGED (a failing baseline would hide it).

usage: mutate.py [-h] [--list] [--only ID [ID ...]] [--file TOML]
Mutations are in tools/mutations.toml (id, why, check, expect, set = [section.key=value ...] | patch = [{file, old, new}] , tests = true | bench = true).
Exit status: the number of mutations NOT noticed (0 = all noticed); 2 for a usage error or a bad baseline.
Example:  tools/mutate.py --only slim-engraving
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
COPY = ("lib", "model", "bench", "tests", "tools", "VERSION")


def checks_report(root, sets, bench=False):
    cmd = [sys.executable, os.path.join(root, "model", "checks.py"), "--json", "--root", root] + (["--bench"] if bench else [])
    for s in sets:
        cmd += ["--set", s]
    run = subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    try:
        return {r["name"]: r for r in json.loads(run.stdout)}, run
    except json.JSONDecodeError:
        return None, run


def make_copy(dest, patches):
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    for name in COPY:
        src = os.path.join(REPO, name)
        if not os.path.exists(src):
            continue
        (shutil.copytree(src, os.path.join(dest, name), ignore=shutil.ignore_patterns("__pycache__")) if os.path.isdir(src) else shutil.copy(src, dest))
    for patch in patches:
        path = os.path.join(dest, patch["file"])
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        if text.count(patch["old"]) != 1:
            return "the text to replace occurs %d times in %s (it must occur once)" % (text.count(patch["old"]), patch["file"])
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(patch["old"], patch["new"]))
    return None


def main(argv=None):
    os.environ.pop("CX_PARAMS", None)                                # the mutations break the reference file (model/parameters.toml) in a copy: never somebody's own file
    ap = argparse.ArgumentParser(description="Breaks the design in a copy and requires the checks to notice.", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="Exit status: the number of mutations not noticed; 2 for a usage error or a bad baseline.\nExample:  tools/mutate.py --only slim-engraving")
    ap.add_argument("--list", action="store_true", help="list the mutations and exit")
    ap.add_argument("--only", nargs="+", metavar="ID", help="run only these mutations")
    ap.set_defaults(bench=False)
    if os.path.exists(os.path.join(REPO, "bench", "parameters_bench.toml")):
        ap.add_argument("--bench", action="store_true", help="the mutations of the benches (bench/mutations_bench.toml), judged with `model/checks.py --bench`")
    ap.add_argument("--file", default=None, help="the list of mutations (default: tools/mutations.toml, or bench/mutations_bench.toml with --bench)")
    args = ap.parse_args(argv)
    args.file = args.file or os.path.join(REPO, "bench", "mutations_bench.toml") if args.bench else args.file or os.path.join(REPO, "tools", "mutations.toml")
    with open(args.file, "rb") as handle:
        mutations = tomllib.load(handle).get("mutation", [])
    ids = [m["id"] for m in mutations]
    if len(set(ids)) != len(ids):
        print("mutate.py: repeated id in %s" % args.file, file=sys.stderr)
        return 2
    if args.list:
        for m in mutations:
            print("%-26s %-5s %s" % (m["id"], m.get("expect", "FAIL"), m["why"]))
        return 0
    wanted = [m for m in mutations if not args.only or m["id"] in args.only]
    if args.only and len(wanted) != len(args.only):
        print("mutate.py: unknown id in %s" % args.only, file=sys.stderr)
        return 2
    base, run = checks_report(REPO, [], args.bench)
    if base is None:
        print("mutate.py: the unmodified design does not build its report:\n%s" % (run.stdout + run.stderr)[-800:], file=sys.stderr)
        return 2
    if any(r["status"] == "FAIL" for r in base.values()):
        print("mutate.py: the baseline has a FAIL (%s): fix it first, or no mutation can be judged" % [n for n, r in base.items() if r["status"] == "FAIL"], file=sys.stderr)
        return 2
    missed = 0
    out = os.path.join(REPO, "out", "mutants")
    for m in wanted:
        expect = m.get("expect", "FAIL")
        dest = os.path.join(out, m["id"])
        problem = make_copy(dest, m.get("patch", []))
        if problem:
            print("BAD     %-26s %s" % (m["id"], problem))
            missed += 1
            continue
        if m.get("bench"):                                # the build of a bench in FreeCAD, in the copy (bench = true: 001, bench = "005": that one): a FAIL line must match `check`
            which = m["bench"] if isinstance(m["bench"], str) else "001"
            cmd = [sys.executable, os.path.join(dest, "tools", "build.py"), "--bench", which, "--out", os.path.join(dest, "out", "bench" + which)]
            for item in m.get("set", []):
                cmd += ["--set", item]
            run = subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            failing = re.findall(r"^FAIL\s+(.+?) --", run.stdout, re.M)
            ok = any(re.search(m["check"], f) for f in failing)
            print("%-7s %-26s FreeCAD build, failing checks: %s" % ("noticed" if ok else "MISSED", m["id"], failing[:3] or "none (%s)" % (run.stderr or run.stdout)[-120:].strip()))
        elif m.get("tests"):
            run = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=dest, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            failing = re.findall(r"^(test_\w+) .*(?:FAIL|ERROR)$", run.stderr, re.M)
            ok = run.returncode != 0 and any(re.search(m["check"], f) for f in failing)
            print("%-7s %-26s test failing: %s" % ("noticed" if ok else "MISSED", m["id"], failing[:3] or "none"))
        else:
            report, run = checks_report(dest, m.get("set", []), args.bench)
            if report is None:
                print("BAD     %-26s the mutated design stops instead of reporting: %s" % (m["id"], (run.stdout + run.stderr)[-200:].strip()))
                missed += 1
                continue
            hit = [r for n, r in report.items() if re.search(m["check"], n)]
            ok = bool(hit) and all(r["status"] == expect and base.get(r["name"], {}).get("status") != expect for r in hit)
            print("%-7s %-26s %s -> %s" % ("noticed" if ok else "MISSED", m["id"], [base.get(r["name"], {}).get("status") for r in hit], [r["status"] for r in hit] or "no check matches"))
        missed += 0 if ok else 1
    print("SUMMARY %d mutations, %d not noticed" % (len(wanted), missed))
    return missed


if __name__ == "__main__":
    sys.exit(main())
