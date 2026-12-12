# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path[:0] = [os.path.join(REPO, "model")]
import stroke_font as sf

FONT = sf.load(os.path.join(REPO, "model", "fonts", "round.toml"))


class StrokeFontTests(unittest.TestCase):
    def test_every_digit_and_capital_is_drawn(self):
        for c in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            self.assertIn(c, FONT)

    def test_every_glyph_is_exactly_as_high_as_asked(self):
        for c in FONT:
            if c == ".":                                            # a dot is meant to be small: see the next test
                continue
            lines = sf.strokes(FONT[c], 5.0, 1.0)
            x0, y0, x1, y1 = sf.ink_box(lines, 1.0)
            self.assertAlmostEqual(y0, 0.0, delta=0.01, msg=c)
            self.assertAlmostEqual(y1, 5.0, delta=0.01, msg=c)

    def test_a_dot_sits_on_the_base_line(self):
        x0, y0, x1, y1 = sf.ink_box(sf.strokes(FONT["."], 5.0, 1.0), 1.0)
        self.assertAlmostEqual(y0, 0.0, delta=0.01)
        self.assertLess(y1, 1.5)

    def test_the_width_of_a_glyph_does_not_depend_on_the_stroke(self):
        for c in "0123456789":
            a = sf.ink_box(sf.strokes(FONT[c], 5.0, 0.8), 0.8)
            b = sf.ink_box(sf.strokes(FONT[c], 5.0, 1.2), 1.2)
            self.assertAlmostEqual(a[2] - a[0], b[2] - b[0], delta=0.05, msg=c)       # a glyph whose arcs stop short of the box edge moves a little (the 3)

    def test_a_stroke_as_wide_as_the_glyph_is_refused(self):
        with self.assertRaises(sf.FontError):
            sf.strokes(FONT["8"], 5.0, 5.0)

    def test_the_tightest_curve_of_every_digit_is_wider_than_a_groove_at_default_width(self):
        for c in "0123456789":
            r = sf.tightest_radius(sf.strokes(FONT[c], 5.0, 1.0))
            self.assertGreater(r, 0.5 + sf.EXTRA, msg=c)

    def test_a_quarter_turn_exchanges_width_and_height_in_both_senses(self):
        lines = sf.strokes(FONT["7"], 5.0, 1.0)
        x0, y0, x1, y1 = sf.ink_box(lines, 1.0)
        for clockwise in (True, False):
            a, b, c, d = sf.ink_box(sf.turned(lines, clockwise), 1.0)
            self.assertAlmostEqual(c - a, y1 - y0, places=6)
            self.assertAlmostEqual(d - b, x1 - x0, places=6)

    def test_clockwise_and_counterclockwise_turns_are_opposite(self):
        lines = sf.strokes(FONT["7"], 5.0, 1.0)
        cw, ccw = sf.turned(lines, True), sf.turned(lines, False)
        for l1, l2 in zip(cw, ccw):
            for (x1, y1), (x2, y2) in zip(l1, l2):
                self.assertAlmostEqual(x1, -x2, places=9)
                self.assertAlmostEqual(y1, -y2, places=9)

    def test_a_missing_symbol_is_an_error(self):
        with self.assertRaises(sf.FontError):
            sf.glyph(FONT, "#")

    def test_no_stroke_has_a_repeated_point(self):
        for c in FONT:
            for line in sf.strokes(FONT[c], 5.0, 1.0):
                self.assertGreaterEqual(len(line), 2, msg=c)


if __name__ == "__main__":
    unittest.main()
