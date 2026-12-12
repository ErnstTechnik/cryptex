# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the library on shapes it builds itself, run with every build (the library has no test of its own otherwise):
engraving on a flat face and round a cylinder removes material where it should, and refuses a text that does not fit."""
import os

import Part

from cadlib import text
from cadlib.geometry import GeometryError, V

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def run(report, font=None):
    font = font or FONT
    if not os.path.isfile(font):
        report.fail("cadlib text self-test", "font not found: %s" % font)
        return
    # a flat face at Y = -10 looking towards -Y, a text reading along +X (reader at -Y)
    block = Part.makeBox(30, 20, 12, V(-15, -10, 0))
    cutter = text.plane_cutter("8,5", font, 4.0, 0.6, (0, -10, 6), (1, 0, 0), (0, 0, 1), 20.0, 8.0)
    removed = block.Volume - block.cut(cutter).Volume
    box = cutter.BoundBox
    report.verdict(removed > 0.5 and box.YMin < -10.0 < box.YMax and abs(box.XMin + box.XMax) < 1.0,
                   "cadlib plane engraving cuts the flat face", "removes %.2f mm3, text centred within %.2f mm" % (removed, abs(box.XMin + box.XMax)))
    for what, kwargs in (("too wide", {"max_width": 2.0}), ("too high", {"max_height": 0.5})):
        try:
            text.plane_cutter("8,5", font, 4.0, 0.6, (0, -10, 6), (1, 0, 0), (0, 0, 1), **kwargs)
            report.fail("cadlib plane engraving refuses a text that is %s" % what, "no error raised")
        except GeometryError:
            report.passed("cadlib plane engraving refuses a text that is %s" % what)
    fitted = text.plane_cutter("8,5", font, 4.0, 0.6, (0, -10, 6), (1, 0, 0), (0, 0, 1), max_width=20.0, max_height=3.0, fit_min_size=1.0)
    ink = fitted.BoundBox
    report.verdict(ink.ZLength <= 3.0 + 1e-6, "cadlib plane engraving shrinks a text to fit when allowed", "ink height %.2f mm for a limit of 3.00" % ink.ZLength)
    try:
        text.plane_cutter("8,5", font, 4.0, 0.6, (0, -10, 6), (1, 0, 0), (0, 0, 1), max_width=20.0, max_height=1.0, fit_min_size=3.0)
        report.fail("cadlib plane engraving refuses a text that would become too small", "no error raised")
    except GeometryError:
        report.passed("cadlib plane engraving refuses a text that would become too small")
    # round a cylinder: a ring of letters, centred on 180 degrees
    cylinder = Part.makeCylinder(18.0, 10.0)
    letters = text.cylinder_cutter("M6", font, 4.0, 0.6, 18.0, 180.0, 5.0)
    cut = cylinder
    for letter in letters:
        cut = cut.cut(letter)
    removed = cylinder.Volume - cut.Volume
    centre_x = sum(l.BoundBox.Center.x for l in letters) / len(letters)
    report.verdict(len(letters) == 2 and removed > 0.5 and centre_x < -15.0 and cut.isValid(), "cadlib cylinder engraving cuts the round face",
                   "%d letters remove %.2f mm3, centred on the -X side (x = %.1f)" % (len(letters), removed, centre_x))
    try:
        text.cylinder_cutter("M6", font, 4.0, 0.6, 18.0, 180.0, 5.0, max_height=1.0)
        report.fail("cadlib cylinder engraving refuses a text that is too high", "no error raised")
    except GeometryError:
        report.passed("cadlib cylinder engraving refuses a text that is too high")
    try:
        text.cylinder_cutter("A very long text indeed", font, 4.0, 0.6, 5.0, 0.0, 5.0)
        report.fail("cadlib cylinder engraving refuses a text that wraps too far", "no error raised")
    except GeometryError:
        report.passed("cadlib cylinder engraving refuses a text that wraps too far")
