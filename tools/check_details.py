#!/usr/bin/env python3
# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""check_details.py -- is every detail of the model traced and justified? (requirements/details/README.md)

Reads the section [details.<part>] of model/parameters.toml and the entries of requirements/details/DET-<Part>.md and fails if:
  - a parameter of [details.*] is named by no entry, or by two;
  - an entry names a parameter that does not exist, or one of another part, or has none although it is not Rejected (a rejected detail
    whose parameter was removed writes `Parameters: none (...)`, without backticks);
  - an identifier is repeated, or does not belong to its file, or the numbers skip;
  - the kind or the status is not one of the allowed words, or a field (Why, Requested by, Verified by) is missing;
  - a functional entry cites no requirement, or one that does not exist;
  - an economic entry gives no figure (a number with mm3, g, min, h or %).

usage: check_details.py [-h] [--root DIR] [--list]
  --root DIR   the repository (default: the one this tool is in)
  --list       also print every entry: id, kind, status, parameters
Exit status: the number of problems found (0 = fine); 2 for a usage error or an unreadable file.
Example:  tools/check_details.py --list
"""
import argparse
import os
import re
import sys
import tomllib

KINDS = {"functional", "safety", "manufacturing", "assembly", "ergonomic", "economic", "aesthetic"}
STATUSES = {"Confirmed", "Proposed", "Provisional", "Rejected"}
HEADING = re.compile(r"^## (DET-([A-Za-z]+)-(\d{4})) — (.+)$")
FIELD = re.compile(r"^- \*\*([A-Za-z ]+):\*\* ?(.*)$")
REQ = re.compile(r"REQ-Cryptex-[FD]-[A-Za-z]+-\d{4}")
FIGURE = re.compile(r"\d+([.,]\d+)?\s*(mm3|mm³|g\b|min\b|h\b|%)")


def read_entries(path, part):
    entries, current = [], None
    for number, line in enumerate(open(path, encoding="utf-8"), start=1):
        line = line.rstrip("\n")
        m = HEADING.match(line)
        if m:
            current = {"id": m.group(1), "part": m.group(2), "n": int(m.group(3)), "title": m.group(4), "file": os.path.basename(path), "line": number, "fields": {}}
            entries.append(current)
            continue
        f = FIELD.match(line)
        if f and current is not None:
            current["fields"][f.group(1).strip()] = f.group(2).strip()
    return entries


def main(argv):
    ap = argparse.ArgumentParser(prog="check_details.py", description="Checks that every detail of the model is traced and justified.")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), help="the repository (default: the one this tool is in)")
    ap.add_argument("--list", action="store_true", help="also print every entry")
    args = ap.parse_args(argv)
    root = args.root
    try:
        with open(os.path.join(root, "model", "parameters.toml"), "rb") as handle:
            params = tomllib.load(handle)
        reqs = set()
        fdir = os.path.join(root, "requirements", "functional")
        for name in sorted(os.listdir(fdir)):
            for line in open(os.path.join(fdir, name), encoding="utf-8"):
                m = REQ.match(line[3:]) if line.startswith("## ") else None
                if m:
                    reqs.add(m.group(0))
        ddir = os.path.join(root, "requirements", "details")
        files = sorted(n for n in os.listdir(ddir) if re.match(r"DET-[A-Za-z]+\.md$", n))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print("check_details.py: cannot read the sources: %s" % exc, file=sys.stderr)
        return 2

    problems = []

    def bad(text):
        problems.append(text)
        print("FAIL  " + text)

    declared = {}
    for part, section in (params.get("details") or {}).items():
        for key in section:
            declared["details.%s.%s" % (part, key)] = part
    named = {}
    seen_ids = set()
    for name in files:
        part_in_name = name[4:-3]
        entries = read_entries(os.path.join(ddir, name), part_in_name)
        numbers = [e["n"] for e in entries]
        if numbers != list(range(1, len(numbers) + 1)):
            bad("%s: the numbers of the entries are %s, expected 1..%d in order" % (name, numbers, len(numbers)))
        for e in entries:
            where = "%s (%s:%d)" % (e["id"], e["file"], e["line"])
            if e["part"] != part_in_name:
                bad("%s: identifier of part '%s' in the file of '%s'" % (where, e["part"], part_in_name))
            if e["id"] in seen_ids:
                bad("%s: identifier repeated" % where)
            seen_ids.add(e["id"])
            f = e["fields"]
            for field in ("Parameters", "Kind", "Why", "Requested by", "Status", "Verified by"):
                if not f.get(field):
                    bad("%s: field '%s' is missing or empty" % (where, field))
            if f.get("Parameters", "").lower().startswith("none") and not f.get("Status", "").startswith("Rejected"):
                bad("%s: only a Rejected entry may have no parameter" % where)
            kinds = [k.strip() for k in re.split(r"[,;(]", f.get("Kind", "")) if k.strip()]
            kinds = [k.split()[0] for k in kinds if k.split()[0] in KINDS or k.split()[0].isalpha()]
            first = kinds[0] if kinds else ""
            for k in kinds[:2]:
                if k not in KINDS:
                    bad("%s: kind '%s' is not one of %s" % (where, k, sorted(KINDS)))
            status = f.get("Status", "").split()[0] if f.get("Status") else ""
            if status and status not in STATUSES:
                bad("%s: status '%s' is not one of %s" % (where, status, sorted(STATUSES)))
            if "functional" in kinds:
                cited = REQ.findall(f.get("Realises", ""))
                if not cited:
                    bad("%s: a functional detail must cite the requirement it realises ('Realises')" % where)
                for r in cited:
                    if r not in reqs:
                        bad("%s: cites %s, which does not exist in requirements/functional" % (where, r))
            if "economic" in kinds and not FIGURE.search(f.get("Why", "") + " " + f.get("Verified by", "")):
                bad("%s: an economic detail must give its saving as a figure (mm3, g, min, h or %%)" % where)
            for param in re.findall(r"`([^`]+)`", f.get("Parameters", "")):
                if param not in declared:
                    bad("%s: parameter %s does not exist in [details.*] of model/parameters.toml" % (where, param))
                elif declared[param].lower() != e["part"].lower():
                    bad("%s: parameter %s belongs to another part" % (where, param))
                named.setdefault(param, []).append(e["id"])
            if args.list:
                print("%-14s %-14s %-12s %s" % (e["id"], f.get("Kind", ""), status, f.get("Parameters", "")))
    for param in sorted(declared):
        owners = named.get(param, [])
        if not owners:
            bad("parameter %s has no entry in requirements/details/" % param)
        elif len(owners) > 1:
            bad("parameter %s is named by several entries: %s" % (param, ", ".join(owners)))
    print("check_details.py: %d parameter(s), %d entr%s, %d problem(s)" % (len(declared), len(seen_ids), "y" if len(seen_ids) == 1 else "ies", len(problems)))
    return len(problems)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
