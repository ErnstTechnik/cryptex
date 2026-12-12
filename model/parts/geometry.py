# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""geometry.py -- the small solids and operations shared by the parts of the cryptex and by the test pieces: a cylinder, a rotation about the axis, a prism, a glyph placed
on a surface, and the V groove cutters of the engraved strokes (the symbols, the lines and the arrow)."""
import math
import Part
from FreeCAD import Vector

import stroke_font
from cadlib import text

EXTRA = stroke_font.EXTRA   # the flanks go on this far above the surface, so that no face lies on it


def cyl(r, h, z0=0.0):
    return Part.makeCylinder(r, h, Vector(0, 0, z0), Vector(0, 0, 1))


def rot(shape, deg):
    shape = shape.copy()
    shape.rotate(Vector(0, 0, 0), Vector(0, 0, 1), deg)
    return shape


def prism(points, height, z0=0.0):
    pts = [Vector(x, y, z0) for x, y in points]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(Vector(0, 0, height))


def sweep_pieces(shape, length):
    """The volume a solid sweeps when it is pushed `length` along +z, as pieces whose union it is: the solid itself and, for each face that looks towards +z (a leading face), that face
    extruded by `length`. Exact for a translation (a curved face counts if any sampled point of it looks that way). A piece is kept apart: a boolean per piece and obstacle (with its
    bounding box tested first) is far quicker than fusing them."""
    pieces = [shape]
    for f in shape.Faces:
        u0, u1, v0, v1 = f.ParameterRange
        for a in (0.2, 0.5, 0.8):
            for b in (0.2, 0.5, 0.8):
                try:
                    leading = f.normalAt(u0 + (u1 - u0) * a, v0 + (v1 - v0) * b).z > 1e-6
                except Exception:
                    leading = False
                if leading:
                    pieces.append(f.extrude(Vector(0, 0, length)))
                    break
            else:
                continue
            break
    return pieces


def first_touch(pieces, obstacles, volume=1e-6):
    """(name, z of the lowest point of the overlap) for the first obstacle (name, shape) that overlaps a piece by more than `volume` mm3, or None."""
    for name, obstacle in obstacles:
        for piece in pieces:
            if not piece.BoundBox.intersect(obstacle.BoundBox):
                continue
            common = piece.common(obstacle)
            if common.Volume > volume:
                return name, common.BoundBox.ZMin
    return None


def place(solid, theta_deg, radius, z_centre):
    t = math.radians(theta_deg)
    solid = solid.transformGeometry(text._placement_matrix((-math.sin(t), math.cos(t), 0.0), (0.0, 0.0, 1.0)))
    solid.translate(Vector(radius * math.cos(t), radius * math.sin(t), z_centre))
    return solid


def face(*pts):
    return Part.Face(Part.makePolygon(list(pts) + [pts[0]]))


def quad(a, b, c, d):
    """A quadrilateral as two triangles: a quad that is a hair off planar makes an invalid face, two triangles never do."""
    return [face(a, b, c), face(a, c, d)]


def run_cutter(run, opening):
    """One closed solid for a run of points (a V prism with mitred joints and a 45-degree hip at each end): every face is planar, so the cutter needs no
    boolean to be made. The flank stands at 45 degrees on every segment, the opening at z = 0 is `opening`, the depth `opening / 2`."""
    d = opening / 2.0
    top = d + EXTRA
    n = len(run) - 1
    t = []
    for (x0, y0), (x1, y1) in zip(run, run[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        t.append(((x1 - x0) / length, (y1 - y0) / length))
    norm = [(-ty, tx) for tx, ty in t]
    off = []
    for j in range(n + 1):
        if j == 0 or j == n:
            nx, ny = norm[0] if j == 0 else norm[-1]
            off.append((nx * top, ny * top))
        else:
            mx, my = norm[j - 1][0] + norm[j][0], norm[j - 1][1] + norm[j][1]
            ml = math.hypot(mx, my)
            mx, my = mx / ml, my / ml
            s = 1.0 / (mx * norm[j][0] + my * norm[j][1])
            off.append((mx * top * s, my * top * s))
    apex = [Vector(x, y, -d) for x, y in run]
    left = [Vector(x + ox, y + oy, EXTRA) for (x, y), (ox, oy) in zip(run, off)]
    right = [Vector(x - ox, y - oy, EXTRA) for (x, y), (ox, oy) in zip(run, off)]
    faces = []
    for i in range(n):
        faces += quad(apex[i], left[i], left[i + 1], apex[i + 1]) + quad(apex[i], apex[i + 1], right[i + 1], right[i]) + quad(left[i], right[i], right[i + 1], left[i + 1])
    t0 = Vector(run[0][0] - t[0][0] * top, run[0][1] - t[0][1] * top, EXTRA)
    t1 = Vector(run[-1][0] + t[-1][0] * top, run[-1][1] + t[-1][1] * top, EXTRA)
    faces += [face(apex[0], right[0], t0), face(apex[0], t0, left[0]), face(left[0], t0, right[0])]
    faces += [face(apex[n], left[n], t1), face(apex[n], t1, right[n]), face(left[n], right[n], t1)]
    shell = Part.Shell(faces)
    shell.sewShape()                    # the faces were made one by one: sewing gives them one consistent orientation (without it a long run came out inside out)
    solid = Part.Solid(shell)
    solid.fix(1e-7, 1e-7, 1e-7)
    if solid.Volume < 0:
        solid.reverse()
    estimate = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(run, run[1:])) * top * top + 2.0 * top ** 3 / 3.0
    if not solid.isValid() or abs(solid.Volume - estimate) > 0.25 * estimate:
        raise ValueError("the groove cutter of a run is not a sound solid: volume %.3f mm3, about %.3f expected" % (solid.Volume, estimate))
    return solid


def groove_cutters(lines, opening):
    """The solids to subtract, one per run of the strokes (cut one after the other: fusing them first gives an invalid solid where two runs meet at a corner)."""
    return [run_cutter(r, opening) for r in stroke_font.runs(lines)]


def cut_runs(ring, cutters, angle, r_out, z_centre, sink):
    """Cut the runs of one glyph out of the ring with one multi-tool cut. Two runs meet at a corner with flanks that can coincide, and a boolean then
    sometimes returns a null shape: the cutters are nudged by a hair (1 to 3 microns, sideways) and the cut is tried again."""
    last = None
    for attempt in range(4):
        tools = []
        for c in cutters:
            c = c.copy()
            c.translate(Vector(0.001 * attempt, 0.0007 * attempt, -sink))
            tools.append(place(c, angle, r_out, z_centre))
        try:
            result = ring.cut(tools)
            if not result.isNull() and result.isValid():
                return result
        except Exception as exc:                  # a null shape from OCC
            last = exc
    raise ValueError("the groove of a symbol could not be cut after 4 tries (%s)" % last)
