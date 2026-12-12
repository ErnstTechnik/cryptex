#!/usr/bin/env python3
# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""canary.py -- does the FreeCAD that is installed still do what the model relies on?

Runs model/fc_canary.py in FreeCAD without its interface: one probe per feature used (volumes, fillets by position, the compound cut of the letters,
sections, isInside, distances, the fuzzy common, the tight box, the helix sweep, the letters of a text, the STL round trip, the SVG projection), each checking a
number measured on the validated version, which is recorded in model/freecad-version.toml. It also compares the running version with that file.
"""
import argparse
import json
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="Exit status: 0 = every probe passed (a different version only warns, unless --strict-version); 1 = a probe failed or the run failed; 2 = usage error.\n"
                                        "Example:  tools/canary.py        tools/canary.py --break fillet_by_position   (that probe must then fail)\n"
                                        "Environment: FREECAD_CMD, the headless FreeCAD (default freecad.cmd). A snap FreeCAD cannot read /tmp or hidden folders: --out stays under the repository.")
    ap.add_argument("--break", dest="broken", metavar="PROBE", default="", help="make this probe use a wrong value, to prove that it can fail (the run then fails)")
    ap.add_argument("--strict-version", action="store_true", help="fail also if the running FreeCAD is not the validated one")
    ap.add_argument("--out", default=os.path.join(REPO, "out", "canary"), help="where the report goes (default: out/canary, git-ignored)")
    args = ap.parse_args(argv)
    freecad = os.environ.get("FREECAD_CMD", "freecad.cmd")
    os.makedirs(args.out, exist_ok=True)
    report_path = os.path.join(args.out, "report.json")
    if os.path.exists(report_path):
        os.remove(report_path)                      # a stale report must never pass for a new one
    env = dict(os.environ, CX_REPO=REPO, CX_CANARY_OUT=report_path, CX_CANARY_TMP=args.out, CX_CANARY_BREAK=args.broken, PYTHONDONTWRITEBYTECODE="1")
    try:
        run = subprocess.run([freecad, "-c", "exec(open(%r).read())" % os.path.join(REPO, "model", "fc_canary.py")], env=env, capture_output=True, text=True, timeout=600)
    except FileNotFoundError:
        print("canary.py: '%s' not found (set FREECAD_CMD)" % freecad, file=sys.stderr)
        return 1
    if not os.path.exists(report_path):
        print("canary.py: FreeCAD wrote no report (exit %s):\n%s" % (run.returncode, (run.stdout + run.stderr)[-1500:]), file=sys.stderr)
        return 1
    with open(report_path) as handle:
        report = json.load(handle)
    failed = [p for p in report["probes"] if not p["ok"]]
    print("FreeCAD %(freecad)s revision %(revision)s, Python %(python)s" % report["running"], end="")
    print("  (validated: %s)" % ("the same" if report["same_version"] else "%(freecad)s revision %(revision)s, Python %(python)s -- DIFFERENT" % report["validated"]))
    for p in report["probes"]:
        print("%-5s %-34s %s" % ("PASS" if p["ok"] else "FAIL", p["probe"], p["detail"] if not p["ok"] else p["what"]))
    if report["broken"]:
        print("probe '%s' was broken on purpose: it %s" % (report["broken"], "failed, as it must" if any(p["probe"] == report["broken"] for p in failed) else "did NOT fail: the probe cannot fail"))
    print("SUMMARY %d probes, %d failed" % (len(report["probes"]), len(failed)))
    if not report["same_version"]:
        print("WARN  the running FreeCAD is not the validated one: run the tests, then update model/freecad-version.toml (after, not before)")
    if report["broken"]:
        return 0 if any(p["probe"] == report["broken"] for p in failed) else 1
    return 1 if failed or (args.strict_version and not report["same_version"]) else 0


if __name__ == "__main__":
    sys.exit(main())
