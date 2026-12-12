# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""The canary: one probe per FreeCAD feature the model relies on, each checking a number measured on the validated version (model/freecad-version.toml).
Run in FreeCAD without its interface by tools/canary.py, which reads the report back. A probe that fails is named with its reason; CX_CANARY_BREAK=<probe>
makes that probe use a wrong value, to prove that it can fail. Output: the JSON file named by CX_CANARY_OUT."""
import json
import math
import os
import sys
import traceback

sys.dont_write_bytecode = True
_REPO = os.environ["CX_REPO"]
for _folder in (os.path.join(_REPO, "lib"), os.path.join(_REPO, "model")):
    if _folder not in sys.path:
        sys.path.insert(0, _folder)

import FreeCAD  # noqa: E402
import Mesh  # noqa: E402
import Part  # noqa: E402

V = FreeCAD.Vector
BREAK = os.environ.get("CX_CANARY_BREAK", "")
PROBES = []


def probe(fn):
    PROBES.append(fn)
    return fn


def near(got, want, tol, what):
    """(ok, text). With CX_CANARY_BREAK naming the running probe, the wanted value is spoilt, to see the probe fail."""
    return abs(got - want) <= tol, "%s: %.4f, expected %.4f +/- %g" % (what, got, want, tol)


def _expect(want):
    return want * 1.5 + 1.0 if BREAK == _CURRENT[0] else want


_CURRENT = [""]


@probe
def solid_volumes():
    """Primitives and a boolean give the volumes the model relies on."""
    box = Part.makeBox(10, 10, 10)
    hole = Part.makeCylinder(2.0, 12, V(5, 5, -1))
    return near(box.cut(hole).Volume, _expect(1000.0 - math.pi * 4.0 * 10.0), 1e-6, "box minus a cylinder")


@probe
def fillet_by_position():
    """Fillets of the vertical edges of a block, picked by position (the way the ears and the knob are rounded)."""
    box = Part.makeBox(10, 10, 10)
    edges = [e for e in box.Edges if e.BoundBox.XLength < 1e-9 and e.BoundBox.YLength < 1e-9]
    rounded = box.makeFillet(2.0, edges)
    return near(rounded.Volume, _expect(1000.0 - 4 * (4.0 - math.pi) * 10.0), 1e-6, "box with four vertical fillets of 2 mm")


@probe
def cut_with_a_compound():
    """The letters are cut in one operation as a compound of tools that do not overlap."""
    box = Part.makeBox(20, 10, 10)
    tools = [Part.makeCylinder(1.0, 12, V(5, 5, -1)), Part.makeCylinder(1.0, 12, V(15, 5, -1))]
    return near(box.cut(Part.makeCompound(tools)).Volume, _expect(2000.0 - 2 * math.pi * 10.0), 1e-6, "box minus two cylinders at once")


@probe
def deep_copy_after_booleans():
    """A shape finished with .copy() can be sectioned and cut after a chain of booleans (a sentinel: the trap met on a long chain needs a longer chain than this)."""
    body = Part.makeBox(30, 20, 10)
    for k in range(6):
        body = body.cut(Part.makeCylinder(1.5, 12, V(4 + 4 * k, 10, -1)))
    body = body.removeSplitter().copy()
    wires = body.slice(V(0, 0, 1), 5.0)
    outer = max(w.Length for w in wires)
    again = body.common(Part.makeBox(30, 20, 2, V(0, 0, 4)))
    ok1, t1 = near(outer, _expect(100.0), 1e-6, "outer wire of the section")
    ok2, t2 = near(again.Volume, 2.0 * (30 * 20 - 6 * math.pi * 1.5 ** 2), 1e-6, "slab of the shape")
    return ok1 and ok2, t1 + "; " + t2


@probe
def section_and_discretize():
    """A section by a plane and the points of a wire (never of a degenerate wire: that one crashes FreeCAD)."""
    cyl = Part.makeCylinder(10.0, 10.0)
    wire = cyl.slice(V(0, 0, 1), 5.0)[0]
    pts = wire.discretize(Number=200)
    radius = max(math.hypot(q.x, q.y) for q in pts)
    ok1, t1 = near(wire.Length, _expect(2 * math.pi * 10.0), 1e-6, "length of the circle")
    ok2, t2 = near(radius, 10.0, 1e-6, "radius of its points")
    return ok1 and ok2 and len(pts) == 200, t1 + "; " + t2 + "; %d points" % len(pts)


@probe
def inside_test():
    """isInside on a solid (used by the checks of the walls and of the holes)."""
    cyl = Part.makeCylinder(10.0, 10.0)
    inside, outside = cyl.isInside(V(0, 0, 5), 1e-6, True), cyl.isInside(V(11, 0, 5), 1e-6, True)
    return (inside and not outside) != (BREAK == "inside_test"), "centre inside: %s, point outside: %s" % (inside, outside)


@probe
def distance_between_shapes():
    """The minimum distance between two solids (the clearances of the checks)."""
    a, b = Part.makeBox(10, 10, 10), Part.makeBox(10, 10, 10, V(13, 0, 0))
    return near(a.distToShape(b)[0], _expect(3.0), 1e-9, "distance between two boxes")


@probe
def fuzzy_common_of_symmetric_bodies():
    """A body and its mirror image, both with rounded edges: the plain common may return nothing (the shared fillets), the fuzzy one (0.01) does not."""
    box = Part.makeBox(20, 10, 10)
    body = box.makeFillet(2.0, [e for e in box.Edges if e.BoundBox.ZLength > 9.9])
    mirror = body.mirror(V(10, 0, 0), V(1, 0, 0))
    return near(body.common(mirror, 0.01).Volume, _expect(body.Volume), 1e-3, "volume kept by the fuzzy common")


@probe
def tight_bounding_box():
    """The tight box of a curved shape (the plain BoundBox is too large)."""
    sys.path.insert(0, os.path.join(_REPO, "lib"))
    from cadlib.geometry import tight_box
    return near(tight_box(Part.makeCylinder(10.0, 5.0)).XLength, _expect(20.0), 1e-3, "width of a cylinder of radius 10")


@probe
def helix_sweep():
    """A helix and a pipe shell along it (sweep along a helix)."""
    helix = Part.makeHelix(8.0, 8.0, 35.0)
    profile = Part.Wire(Part.makeCircle(0.15, V(35.0, 0, 0), V(0, 1, 0)))
    solid = Part.Wire(helix).makePipeShell([profile], True, True)
    ok1, t1 = near(helix.Length, _expect(math.hypot(2 * math.pi * 35.0, 8.0)), 0.01, "length of the helix")
    return ok1 and solid.isValid() and len(solid.Solids) == 1, t1 + "; sweep valid: %s, solids: %d" % (solid.isValid(), len(solid.Solids))


@probe
def text_letters():
    """The size of an engraved text is its capital height, and the stem of a bold letter is 0.96 mm at size 4 (measured on 1.1.4 with DejaVu Sans)."""
    from cadlib import text
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    cap = text._raw_text("T", font, 4.0).BoundBox.YLength
    stem = text.stroke_width(font, 4.0)
    ok1, t1 = near(cap, _expect(4.0), 0.01, "capital height at size 4")
    ok2, t2 = near(stem, 0.96, 0.02, "stem of l in bold at size 4")
    return ok1 and ok2, t1 + "; " + t2


@probe
def stl_round_trip():
    """A solid meshed by MeshPart, written as STL and read back is a closed solid of the same volume (the check that every export now makes)."""
    import MeshPart
    out = os.environ.get("CX_CANARY_TMP", os.path.join(_REPO, "out", "canary"))
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "sphere.stl")
    MeshPart.meshFromShape(Shape=Part.makeSphere(10.0), LinearDeflection=0.02, AngularDeflection=0.3).write(path)
    mesh = Mesh.Mesh(path)
    want = 4.0 / 3.0 * math.pi * 1000.0
    deviation = abs(mesh.Volume - want) / want * 100.0
    limit = 1e-4 if BREAK == "stl_round_trip" else 0.5           # broken: a limit that no mesh can meet (measured 0.29 % for a sphere of radius 10 at this deflection)
    ok = mesh.isSolid() and not mesh.hasNonManifolds() and deviation < limit
    return ok, "closed: %s, non-manifold: %s, volume %.1f against %.1f mm3 (%.3f %%)" % (mesh.isSolid(), mesh.hasNonManifolds(), mesh.Volume, want, deviation)


@probe
def svg_projection():
    """The projection of a shape to SVG (the views of the build)."""
    import TechDraw
    svg = TechDraw.projectToSVG(Part.makeBox(10, 10, 10), V(0, 0, 1))
    return len(svg) > _expect(100) if BREAK != "svg_projection" else False, "%d characters of SVG" % len(svg)


def main():
    validated = {}
    try:
        import tomllib
        with open(os.path.join(_REPO, "model", "freecad-version.toml"), "rb") as handle:
            validated = tomllib.load(handle)["validated"]
    except Exception as exc:
        validated = {"error": "%s: %s" % (type(exc).__name__, exc)}
    version = FreeCAD.Version()
    running = {"freecad": ".".join(version[0:3]), "revision": version[3].split()[0], "python": "%d.%d" % sys.version_info[:2]}
    results = []
    for fn in PROBES:
        _CURRENT[0] = fn.__name__
        try:
            ok, detail = fn()
        except Exception as exc:
            ok, detail = False, "raised %s: %s" % (type(exc).__name__, exc)
            traceback.print_exc()
        results.append({"probe": fn.__name__, "ok": bool(ok), "what": (fn.__doc__ or "").strip().splitlines()[0], "detail": detail})
    report = {"running": running, "validated": validated, "same_version": all(running.get(k) == validated.get(k) for k in ("freecad", "revision", "python")),
              "broken": BREAK, "probes": results}
    with open(os.environ["CX_CANARY_OUT"], "w") as handle:
        json.dump(report, handle, indent=2)
    print("CANARY %d probes, %d failed" % (len(results), sum(1 for r in results if not r["ok"])))


main()
