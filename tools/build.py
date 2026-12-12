#!/usr/bin/env python3
# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""build.py -- builds the cryptex in FreeCAD without its interface and judges the result.

Runs model/fc_cryptex.py: one STL and one STEP per part, the assembly, the print layout and the dimensions, in out/cryptex/. Every part is checked and the report is report.json.
Where the folder bench/ exists (test pieces), --bench 001, 005 or 005r builds one of them instead, in out/bench<NNN>/.

usage: build.py [-h] [--out DIR] [--set SECTION.KEY=VALUE ...] [--params FILE] [--timing] [--jobs N] [--fast]
Exit status: the number of FAIL (0 = fine); 1 if FreeCAD wrote no report; 2 for a usage error.
Environment: FREECAD_CMD (default freecad.cmd). A snap FreeCAD cannot read /tmp or hidden folders: --out stays under the repository.
Example:  tools/build.py --set wheels.count=5
"""
import argparse
import json
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def run_parallel(freecad, code, env, out, jobs):
    """The cryptex bench in parallel: one FreeCAD builds the parts and lists the checks (CX_STAGE=build), then one FreeCAD process per check runs it on the saved parts (CX_STAGE=task),
    `jobs` at a time, and the results are merged in the order of the checks into report.json (the same report as a single process gives, plus the seconds of every task)."""
    import time
    t0 = time.time()
    for name in os.listdir(out):
        if name.startswith((".task", ".scan")) or name == "tasks.json":
            os.remove(os.path.join(out, name))
    names = ["Guide", "Container", "Symbol_ring", "Collar", "Plain_symbol_ring"]
    queue, running = names[:3] + ["Code_%d" % (i + 1) for i in range(int(env["CX_COUNT"]))] + names[3:], {}      # the slowest first (the engraved ring when it is not stored)
    pdir = os.path.join(out, "_parts")
    os.makedirs(pdir, exist_ok=True)
    for name in os.listdir(pdir):
        os.remove(os.path.join(pdir, name))
    while queue or running:
        while queue and len(running) < jobs:
            name = queue.pop(0)
            running[name] = subprocess.Popen([freecad, "-c", code], env=dict(env, CX_STAGE="make", CX_PART=name), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for name in list(running):
            if running[name].poll() is not None:
                running.pop(name).communicate()
        time.sleep(0.2)
    first = subprocess.run([freecad, "-c", code], env=dict(env, CX_STAGE="build"), capture_output=True, text=True, timeout=3600)
    listing = os.path.join(out, "tasks.json")
    if not os.path.exists(listing):
        return first                                                       # no list: the caller reports that FreeCAD wrote no report
    with open(listing) as handle:
        info = json.load(handle)
    labels = info["tasks"]
    late = info.get("late", [False] * len(labels))
    for wave in (False, True):                                             # the tasks that read the result of others run in a second wave
        queue, running = [k for k in range(len(labels)) if late[k] == wave], {}
        while queue or running:
            while queue and len(running) < jobs:
                k = queue.pop(0)
                running[k] = subprocess.Popen([freecad, "-c", code], env=dict(env, CX_STAGE="task", CX_TASK=str(k)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for k in list(running):
                if running[k].poll() is not None:
                    running.pop(k).communicate()
            time.sleep(0.2)
    report = {"checks": [], "parts": [], "error": "", "timing": [{"task": "load the parts and list the checks", "seconds": info["seconds"]}]}
    for name in sorted(os.listdir(pdir)):
        if name.startswith(".make_"):
            with open(os.path.join(pdir, name)) as handle:
                report["timing"].append(json.load(handle))
            os.remove(os.path.join(pdir, name))
    for k, label in enumerate(labels):
        path = os.path.join(out, ".task%d.json" % k)
        if not os.path.exists(path):
            report["error"] = "task %r (number %d) wrote no result" % (label, k)
            break
        with open(path) as handle:
            res = json.load(handle)
        os.remove(path)
        if "error" in res:
            report["error"] = "task %r failed:\n%s" % (label, res["error"])
            break
        for key, items in res["add"].items():
            report.setdefault(key, []).extend(items)
        report["timing"].append({"task": label, "seconds": res["seconds"]})
    report["timing"].append({"task": "total (wall clock)", "seconds": round(time.time() - t0, 1)})
    with open(os.path.join(out, "report.json"), "w") as handle:
        json.dump(report, handle, indent=1)
    return first


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.set_defaults(bench="cryptex")
    if os.path.exists(os.path.join(REPO, "bench", "parameters_bench.toml")):                  # the test pieces are not part of every copy of this repository
        ap.add_argument("--bench", choices=("cryptex", "001", "005", "005r"), help="what to build: cryptex (default), 001 (clearances), 005 (engraved symbols, DejaVu) or 005r (engraved symbols, round stroke font)")
    ap.add_argument("--out", default=None, help="where the files go (default: out/bench<NNN>, git-ignored)")
    ap.add_argument("--set", action="append", default=[], metavar="SECTION.KEY=VALUE", help="override a parameter for this run (a TOML value)")
    ap.add_argument("--params", default=None, metavar="FILE", help="the parameter file (default: $CX_PARAMS, else model/parameters.toml): your own copy, so that the reference file stays untouched")
    ap.add_argument("--timing", action="store_true", help="print the seconds of each task of the cryptex build (slowest first)")
    ap.add_argument("--fast", action="store_true", help="do not engrave the symbols (the engraving is a minute of the build); its checks become a warning")
    ap.add_argument("--jobs", type=int, default=0, help="how many checks run at the same time (default: the number of cores; 1 = one after the other)")
    args = ap.parse_args(argv)
    if args.params:
        if not os.path.isfile(args.params):
            ap.error("parameter file not found: %s" % args.params)
        os.environ["CX_PARAMS"] = os.path.abspath(args.params)
    overrides = {}
    for item in args.set:
        if "=" not in item:
            ap.error("--set needs SECTION.KEY=VALUE, got %r" % item)
        key, value = item.split("=", 1)
        overrides[key] = value
    script = {"001": "bench/fc_bench001.py", "005": "bench/fc_bench005.py", "005r": "bench/fc_bench005r.py", "cryptex": "model/fc_cryptex.py"}[args.bench]
    args.out = args.out or os.path.join(REPO, "out", ("cryptex-fast" if args.fast else "cryptex") if args.bench == "cryptex" else "bench" + args.bench)   # the fast files are not to be printed: their symbol ring is not engraved
    os.makedirs(args.out, exist_ok=True)
    report_path = os.path.join(args.out, "report.json")
    if os.path.exists(report_path):
        os.remove(report_path)                                      # a stale report must never pass for a new one
    sys.path[:0] = [os.path.join(REPO, "lib")]
    from cadlib import params as cparams
    try:
        count = cparams.load(cparams.default_path(REPO), overrides).wheels.count
    except cparams.ParameterError as exc:
        print("build.py: %s" % exc, file=sys.stderr)
        return 2
    env = dict(os.environ, CX_COUNT=str(count), CX_FAST="1" if args.fast else "0", CX_REPO=REPO, CX_OUT=args.out, CX_SET=json.dumps(overrides), PYTHONDONTWRITEBYTECODE="1")
    freecad = os.environ.get("FREECAD_CMD", "freecad.cmd")
    code = "exec(open(%r).read())" % os.path.join(REPO, script)
    try:
        if args.bench == "cryptex" and args.jobs != 1:
            run = run_parallel(freecad, code, env, args.out, args.jobs or (os.cpu_count() or 1))
        else:
            run = subprocess.run([freecad, "-c", code], env=env, capture_output=True, text=True, timeout=3600)
    except FileNotFoundError:
        print("build.py: '%s' not found (set FREECAD_CMD)" % freecad, file=sys.stderr)
        return 1
    if not os.path.exists(report_path):
        print("build.py: FreeCAD wrote no report (exit %s):\n%s" % (run.returncode, (run.stdout + run.stderr)[-1500:]), file=sys.stderr)
        return 1
    with open(report_path) as handle:
        report = json.load(handle)
    if report["error"]:
        print("build.py: the build stopped:\n%s" % report["error"], file=sys.stderr)
        return 1
    for c in report["checks"]:
        print("%-5s %s -- %s" % (c["status"], c["name"], c["detail"]))
    if args.timing:
        for t in sorted(report.get("timing", []), key=lambda t: -t["seconds"]):
            print("TIME  %6.1f s  %s" % (t["seconds"], t["task"]))
    if args.bench == "cryptex":                                                 # the table of the dimensions (configured and derived) goes with the build
        sys.path[:0] = [os.path.join(REPO, "tools")]
        import report_dimensions
        print("Dimensions: %s" % report_dimensions.write(os.environ.get("CX_PARAMS") or os.path.join(REPO, "model", "parameters.toml"), overrides, args.out))
    fails = sum(c["status"] == "FAIL" for c in report["checks"])
    print("SUMMARY %d parts, %d checks, %d FAIL; files in %s" % (len(report["parts"]), len(report["checks"]), fails, args.out))
    return fails


if __name__ == "__main__":
    sys.exit(main())
