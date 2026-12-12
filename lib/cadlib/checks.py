# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks on shapes. Each one records PASS, WARN or FAIL with the figure it measured; nothing is asserted from memory.

    report = Report()
    solid(report, "Base", shape)
    no_overlap(report, "PartA", a, "PartB", b)
    print(report.text()); sys.exit(report.failures())
"""
from cadlib.geometry import tight_box


class Report:
    def __init__(self):
        self.rows = []

    def add(self, status, name, detail=""):
        self.rows.append((status, name, detail))

    def passed(self, name, detail=""):
        self.add("PASS", name, detail)

    def warn(self, name, detail=""):
        self.add("WARN", name, detail)

    def fail(self, name, detail=""):
        self.add("FAIL", name, detail)

    def verdict(self, ok, name, detail="", otherwise="FAIL"):
        self.add("PASS" if ok else otherwise, name, detail)
        return ok

    def failures(self):
        return sum(1 for status, _, _ in self.rows if status == "FAIL")

    def warnings(self):
        return sum(1 for status, _, _ in self.rows if status == "WARN")

    def text(self):
        width = max([len(name) for _, name, _ in self.rows] + [10])
        lines = ["CHECK %-4s %-*s  %s" % (status, width, name, detail) for status, name, detail in self.rows]
        lines.append("SUMMARY %d checks, %d FAIL, %d WARN" % (len(self.rows), self.failures(), self.warnings()))
        return "\n".join(lines)

    def as_list(self):
        return [{"status": s, "name": n, "detail": d} for s, n, d in self.rows]


def solid(report, name, shape):
    ok = (not shape.isNull()) and shape.isValid() and len(shape.Solids) == 1
    report.verdict(ok, "%s is one valid solid" % name, "solids=%d volume=%.1f mm3" % (len(shape.Solids), shape.Volume))
    return ok


def bbox_within(report, name, shape, limits):
    """limits = (x, y, z) in mm: the part, in any of its two horizontal orientations, must fit."""
    box = tight_box(shape)
    dims = (box.XLength, box.YLength, box.ZLength)
    fits = (dims[2] <= limits[2] + 1e-6) and ((dims[0] <= limits[0] and dims[1] <= limits[1]) or (dims[0] <= limits[1] and dims[1] <= limits[0]))
    report.verdict(fits, "%s fits the print volume" % name, "%.1f x %.1f x %.1f mm (limits %g x %g x %g)" % (dims + tuple(limits)))


def no_overlap(report, name_a, a, name_b, b, tolerance=1e-3, otherwise="FAIL"):
    volume = a.common(b).Volume
    report.verdict(volume <= tolerance, "no interference %s / %s" % (name_a, name_b), "common volume %.4f mm3" % volume, otherwise)
    return volume


def distance_at_least(report, name, a, b, minimum, detail_extra=""):
    distance = a.distToShape(b)[0]
    report.verdict(distance >= minimum - 1e-6, name, "min distance %.3f mm (required >= %.3f) %s" % (distance, minimum, detail_extra))
    return distance


def distance_equals(report, name, a, b, expected, tolerance=1e-3):
    distance = a.distToShape(b)[0]
    report.verdict(abs(distance - expected) <= tolerance, name, "min distance %.3f mm (expected %.3f)" % (distance, expected))
    return distance
