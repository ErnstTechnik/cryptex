#!/usr/bin/env python3
# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""report_dimensions.py -- writes the table of all the dimensions, configured and derived, without FreeCAD.

usage: report_dimensions.py [-h] [--params FILE] [--set SECTION.KEY=VALUE ...] [--out DIR]
Writes Dimensions.md and dimensions.json in DIR (default: out/cryptex). The build (tools/build.py) writes the same files.
Exit status: 0; 2 for a bad parameter file or an unbuildable combination.
Example:  tools/report_dimensions.py --params model/parameters_usr.toml --out out/mine
"""
import argparse
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path[:0] = [os.path.join(ROOT, "lib"), os.path.join(ROOT, "model")]
import plan                      # noqa: E402
import report                    # noqa: E402
from cadlib import params as cparams   # noqa: E402


def write(path, overrides, out):
    """Writes Dimensions.md and dimensions.json for the parameter file `path` (with `overrides`) into `out`; returns the Markdown path."""
    p = cparams.load(path, overrides)
    rows = report.dimensions(p, report.tags(path))
    os.makedirs(out, exist_ok=True)
    md = os.path.join(out, "Dimensions.md")
    with open(md, "w", encoding="utf-8") as handle:
        handle.write(report.markdown(rows))
    with open(os.path.join(out, "dimensions.json"), "w", encoding="utf-8") as handle:
        json.dump(report.as_json(rows), handle, indent=1)
    return md


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--params", default=None, metavar="FILE", help="the parameter file (default: $CX_PARAMS, else model/parameters.toml)")
    ap.add_argument("--set", action="append", default=[], metavar="SECTION.KEY=VALUE", help="override a parameter (a TOML value)")
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "cryptex"), help="where Dimensions.md and dimensions.json go")
    args = ap.parse_args(argv)
    overrides = dict(item.split("=", 1) for item in args.set if "=" in item)
    try:
        print(write(args.params or cparams.default_path(ROOT), overrides, args.out))
    except (cparams.ParameterError, plan.PlanError) as exc:
        print("report_dimensions.py: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
