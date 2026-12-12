# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Plans along a polyline, in pure Python: no FreeCAD here, so the tests (tests/test_pathplan.py) run in milliseconds.

The scripts that engrave a text along the wall of a part (cadlib.text) ask this module where each letter goes; they only build the solids."""
import math


class Path:
    """A polyline (a list of (x, y)) measured by its length: the point and the heading at a distance along it, its corners, a part of it."""

    def __init__(self, points):
        self.pts = [(float(x), float(y)) for x, y in points]
        if len(self.pts) < 2:
            raise ValueError("the path needs at least two points")
        self.s = [0.0]
        for a, b in zip(self.pts, self.pts[1:]):
            self.s.append(self.s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.length = self.s[-1]

    def at(self, dist):
        """The point at this distance from the start (clamped to the path)."""
        dist = min(max(dist, 0.0), self.length)
        k = max(i for i in range(len(self.s) - 1) if self.s[i] <= dist) if dist < self.length else len(self.s) - 2
        f = (dist - self.s[k]) / (self.s[k + 1] - self.s[k]) if self.s[k + 1] > self.s[k] else 0.0
        return (self.pts[k][0] + f * (self.pts[k + 1][0] - self.pts[k][0]), self.pts[k][1] + f * (self.pts[k + 1][1] - self.pts[k][1]))

    def heading(self, dist, span):
        """The direction (radians) of the chord from `span` before to `span` after this distance."""
        (x0, y0), (x1, y1) = self.at(dist - span), self.at(dist + span)
        return math.atan2(y1 - y0, x1 - x0)

    def corners(self, angle=20.0, apart=1.0):
        """Distances of the corners: a turn of more than `angle` degrees within half a millimetre (a corner is reported once within `apart` mm)."""
        found = []
        d = 0.5
        while d < self.length - 0.5:
            turn = abs((self.heading(d, 0.25) - self.heading(d - 0.5, 0.25) + math.pi) % (2 * math.pi) - math.pi)
            after = abs((self.heading(d + 0.5, 0.25) - self.heading(d, 0.25) + math.pi) % (2 * math.pi) - math.pi)
            if math.degrees(turn + after) > angle and (not found or d - found[-1] > apart):
                found.append(d)
            d += 0.1
        return found

    def part(self, start, stop):
        """The polyline between two distances."""
        inside = [self.pts[i] for i in range(len(self.pts)) if start < self.s[i] < stop]
        return [self.at(start)] + inside + [self.at(stop)]


def centred_positions(advances, gap, length):
    """Where letters of the given advances (mm) go along a path of `length`, one `gap` apart, the whole centred: the distance of the centre of each one from the
    start. Raises ValueError if the text is longer than the path."""
    used = sum(advances) + gap * (len(advances) - 1)
    if used > length + 1e-9:
        raise ValueError("the text needs %.2f mm, the path is %.2f mm long" % (used, length))
    pos = (length - used) / 2.0
    centres = []
    for advance in advances:
        centres.append(pos + advance / 2.0)
        pos += advance + gap
    return centres


def stretches(length, corners, margin):
    """The stretches of a path cut at its corners, as [(low, high)]: each `margin` short of a corner at its ends (the start and the end of the path are not
    corners and keep no margin)."""
    cuts = [0.0] + list(corners) + [length]
    return [(a + (margin if a > 0 else 0.0), b - (margin if b < length else 0.0)) for a, b in zip(cuts, cuts[1:])]


def side_run(points, side, x_low, x_high, y_min):
    """The run of points of a closed outline that is the flank on `side` ("+Y" or "-Y"): the points with |Y| above `y_min` on that side and X between the
    limits, in reading order seen from outside (X increasing from the front, -Y; X decreasing from the back, +Y). The outline is closed, so a run may wrap
    round the start of the list. Returns the longest run; raises ValueError if there is none."""
    sign = +1.0 if side == "+Y" else -1.0
    keep = [sign * y > y_min and x_low <= x <= x_high for x, y in points]
    runs, run = [], []
    for q, k in zip(list(points) + list(points), keep + keep):
        if k:
            run.append(tuple(q))
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    if not runs:
        raise ValueError("no flank on the %s side between X = %g and %g" % (side, x_low, x_high))
    path = max(runs, key=len)
    if path[0][0] > path[-1][0]:
        path.reverse()                                           # X increasing
    if side == "+Y":
        path.reverse()                                           # read from the back: X decreasing
    return path
