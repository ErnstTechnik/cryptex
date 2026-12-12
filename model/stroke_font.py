# Copyright (C) 2026 the Dominos contributors and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""stroke_font.py -- the round stroke font (model/fonts/round.toml) as centre lines. Pure Python, no FreeCAD (REQ-Cryptex-F-Build-0003).

A glyph is the path of a round brush of constant width: the engraving is a 45-degree V groove (a cone at each point, a V prism along each segment)
whose opening at the surface is the stroke width and whose depth is half of it. The reading of the file and the layout of a stroke come from the Dominos
project (DN-011); this is a shorter rewrite."""
import math
import os
import tomllib

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
EXTRA = 0.1                 # mm: the flanks of a groove go on this far above the surface (the cutter is that much taller than the depth)
MIN_STEP = 0.03              # mm: two points of a centre line closer than this are one point
ARC_STEP = 6.0              # degrees between two points of an arc (the cutters are one cone and one prism per point: coarser than Dominos')


class FontError(Exception):
    """A glyph is missing or a stroke does not fit its glyph."""


def load(path):
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def glyph(font, char):
    if char not in font:
        raise FontError("the symbol %r is not drawn in the stroke font" % char)
    return font[char]


def _angles(a0, a1):
    """Angles of the points of an arc, evenly spaced and no further apart than ARC_STEP. The extremes of the ellipse are NOT added: a short segment between two
    long ones makes the inner edge of a wide groove fold back (the height is off by under 0.01 mm)."""
    n = max(2, math.ceil(abs(a1 - a0) / ARC_STEP) + 1)
    return [a0 + (a1 - a0) * i / (n - 1) for i in range(n)]


def strokes(g, cap, width):
    """The centre lines of a glyph of cap height `cap` (the height of the ink, groove edge to groove edge) drawn with a stroke `width` wide:
    [[(x, y), ...], ...], the ink box from (0, 0). A stroke must be thinner than the glyph is high."""
    if not 0 < width < cap:
        raise FontError("the stroke (%.2f mm) must be thinner than the glyphs are high (%.2f mm)" % (width, cap))
    outer = max(g["width"] * cap, width)

    def xy(u, v):
        return width / 2.0 + u * (outer - width), width / 2.0 + v * (cap - width)

    lines = []
    for stroke in g["strokes"]:
        pts = []
        for item in stroke:
            if isinstance(item, dict):
                cu, cv, ru, rv, a0, a1 = item["arc"]
                pts += [xy(cu + ru * math.cos(math.radians(a)), cv + rv * math.sin(math.radians(a))) for a in _angles(a0, a1)]
            else:
                pts.append(xy(*item))
        clean = [pts[0]]
        for q in pts[1:]:
            if math.dist(q, clean[-1]) > MIN_STEP:                         # a point closer than this is a numeric twin (the arc extremes added to the regular steps)
                clean.append(q)
        lines.append(clean)
    return lines


def ink_box(lines, width):
    """(xmin, ymin, xmax, ymax) of what is drawn: the centre lines grown by half the stroke."""
    xs = [x for line in lines for x, _ in line]
    ys = [y for line in lines for _, y in line]
    h = width / 2.0
    return min(xs) - h, min(ys) - h, max(xs) + h, max(ys) + h


def centred(lines, width):
    """The centre lines moved so that the ink box is centred on the origin. Returns (lines, ink width, ink height)."""
    x0, y0, x1, y1 = ink_box(lines, width)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    return [[(x - cx, y - cy) for x, y in line] for line in lines], x1 - x0, y1 - y0


def runs(lines, max_turn=30.0):
    """The strokes cut into runs that turn by at most `max_turn` degrees at each inner point (a sharper corner ends a run and starts the next, so no
    mitre spikes), and a closed stroke cut in two halves. Each run is a list of at least 2 points."""
    out = []
    for line in lines:
        pts = list(line)
        if len(pts) > 2 and math.dist(pts[0], pts[-1]) < 1e-6:        # a closed stroke
            half = len(pts) // 2
            out += runs([pts[:half + 1], pts[half:]], max_turn)
            continue
        cur = [pts[0]]
        for i in range(1, len(pts) - 1):
            cur.append(pts[i])
            a = (pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
            b = (pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
            turn = abs(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])))
            if turn > max_turn:
                out.append(cur)
                cur = [pts[i]]
        cur.append(pts[-1])
        out.append(cur)
    return [r for r in out if len(r) >= 2]


def tightest_radius(lines):
    """Smallest radius of curvature (mm) along the centre lines, over the points that turn by 0.5 degrees or more (corners of runs are not counted:
    they are cut as separate runs, see `runs`)."""
    best = float("inf")
    for line in lines:
        for a, b, c in zip(line, line[1:], line[2:]):
            u = (b[0] - a[0], b[1] - a[1])
            v = (c[0] - b[0], c[1] - b[1])
            turn = abs(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]))
            if math.degrees(turn) < 0.5 or math.degrees(turn) > 30.0:
                continue
            best = min(best, (math.hypot(*u) + math.hypot(*v)) / 2.0 / turn)
    return best


def turned(lines, clockwise=True):
    """The centre lines turned a quarter turn: clockwise, the top of the glyph points to +x (the right of the viewer); counterclockwise, to -x."""
    return [[(y, -x) if clockwise else (-y, x) for x, y in line] for line in lines]


def round_stroke_problems(font, symbols, pairs, nozzle):
    """For each (ink height, stroke width) of `pairs` and each symbol: a stroke thinner than the nozzle, or a curve tighter than the inner offset of the groove needs.
    Returns (list of problems, radius of the tightest curve met or None)."""
    bad, worst = [], None
    for h, w in pairs:
        if w < nozzle - 1e-9:
            bad.append("stroke %.2f < nozzle %.2f" % (w, nozzle))
        for ch in symbols:
            try:
                r = tightest_radius(strokes(glyph(font, ch), h, w))
            except FontError as exc:
                bad.append(str(exc))
                continue
            need = (w / 2.0 + EXTRA) * 1.15
            if r < need:
                bad.append("height %.1f stroke %.2f: the %s curves with radius %.2f < %.2f" % (h, w, ch, r, need))
            worst = r if worst is None else min(worst, r)
    return bad, worst
