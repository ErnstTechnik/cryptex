# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""fc_cryptex.py -- run INSIDE FreeCAD (freecad.cmd) by tools/build.py: builds the complete cryptex, checks each part,
exports STL (MeshPart, read back) and STEP, tries the lock in the functional position (open, blocked, decoy) and writes a JSON report.
Every check is an independent task. CX_STAGE: "all" (default) builds the parts and runs every task in turn in this process; "build" builds the parts, saves them
(out/_parts/*.brep) and lists the tasks (tasks.json); "task" (CX_TASK = its number) loads the saved parts and runs that one task, writing .task<N>.json.
tools/build.py runs "build", then the tasks in parallel, one FreeCAD process each, and merges the results in the order of the tasks.
CX_FAST=1: the symbol ring is not engraved (the engraving takes about a minute of the build); the checks of the engraving are replaced by a warning.
Environment: CX_REPO, CX_OUT, CX_SET, CX_STAGE, CX_TASK, CX_FAST."""
import glob
import math
import json
import os
import sys
import time
import traceback

REPO = os.environ["CX_REPO"]
OUT = os.environ["CX_OUT"]
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(REPO, "model")]
report = {"checks": [], "parts": [], "error": "", "timing": []}


def add(status, name, detail):
    report["checks"].append({"status": status, "name": name, "detail": detail})


KEYS = ("checks", "parts", "fit_steps", "files")


def _delta(before):
    """What a task added to the report since `before` (lengths by key)."""
    return {k: report.get(k, [])[before.get(k, 0):] for k in KEYS if len(report.get(k, [])) > before.get(k, 0)}


def work(fn):
    """Runs one task; what it added to the report is returned (and stays in the report)."""
    before = {k: len(report.get(k, [])) for k in KEYS}
    t0 = time.time()
    try:
        fn()
        res = {"add": _delta(before)}
    except Exception:
        res = {"error": traceback.format_exc()}
    res["seconds"] = round(time.time() - t0, 1)
    return res


def finish():
    with open(os.path.join(OUT, "report.json"), "w") as handle:
        json.dump(report, handle, indent=1)
    sys.stdout.flush()
    os._exit(0)




try:
    import FreeCAD
    import Mesh
    import MeshPart
    import Part
    from FreeCAD import Vector
    from cadlib import params
    import plan
    from parts import cryptex, geometry

    T0 = time.time()
    p = params.load(params.default_path(REPO), json.loads(os.environ.get("CX_SET", "{}")))
    os.makedirs(OUT, exist_ok=True)
    STAGE = os.environ.get("CX_STAGE", "all")
    FAST = os.environ.get("CX_FAST") == "1"
    s = plan.radial_stack(p)
    n_w = p.wheels.count
    names = ["Guide", "Container", "Symbol_ring", "Collar"] + ["Code_%d" % (i + 1) for i in range(n_w)]
    pdir = os.path.join(OUT, "_parts")
    if STAGE in ("task", "build"):                                             # the parts were made by one process each (CX_STAGE=make), see tools/build.py
        parts = {n: Part.read(os.path.join(pdir, n + ".brep")) for n in names}
        plain_symbol_ring = Part.read(os.path.join(pdir, "Plain_symbol_ring.brep"))
    else:
        fast = os.environ.get("CX_FAST") == "1"

        def engraved_ring():
            """The symbol ring with its symbols (a minute to build): kept in out/cache with the parameters its construction read, rebuilt only when one of them or a file that builds it changed."""
            from cadlib import cache
            sources = cache.digest(REPO, ["model/plan.py", "model/stroke_font.py", "model/parts/", "lib/cadlib/", "model/fonts/", "VERSION"])
            folder = os.path.join(REPO, "out", "cache")
            why = "no stored ring"
            stored = sorted(glob.glob(os.path.join(folder, "symbol_ring*.json")), key=os.path.getmtime, reverse=True)       # several designs: one stored ring each (the six newest are kept)
            for old in stored[6:]:
                os.remove(old)
                os.remove(old[:-5] + ".brep")
            for meta_path in stored[:6]:
                with open(meta_path) as handle:
                    fresh, why = cache.is_fresh(json.load(handle), p, sources)
                if fresh and os.path.exists(meta_path[:-5] + ".brep"):
                    os.utime(meta_path)
                    return Part.read(meta_path[:-5] + ".brep")
            stop = params.record_reads()
            ring = cryptex.build_symbol_ring(p)
            reads = stop()
            os.makedirs(folder, exist_ok=True)
            meta_path = os.path.join(folder, "symbol_ring_%d.json" % int(time.time() * 1000))
            brep = meta_path[:-5] + ".brep"
            ring.exportBrep(brep)
            with open(meta_path, "w") as handle:
                json.dump(cache.make_meta(reads, p, sources), handle)
            report["timing"].append({"task": "symbol ring: built (%s)" % why, "seconds": round(time.time() - T0, 1)})
            return ring

        builders = {"Guide": lambda: cryptex.build_guide(p), "Container": lambda: cryptex.build_container(p), "Collar": lambda: cryptex.build_collar(p),
                    "Symbol_ring": lambda: cryptex.build_symbol_ring(p, symbols=False) if fast else engraved_ring(),
                    "Plain_symbol_ring": lambda: cryptex.build_symbol_ring(p, symbols=False)}     # the ring without its engraving: the distance tests use it (thousands of faces make them take hours)
        for i in range(n_w):
            builders["Code_%d" % (i + 1)] = lambda i=i: cryptex.build_code_ring(p, i)
        if STAGE == "make":                                                    # one part, in its own process (the parts are independent): saved for the other stages
            part = os.environ["CX_PART"]
            os.makedirs(pdir, exist_ok=True)
            builders[part]().exportBrep(os.path.join(pdir, part + ".brep"))
            with open(os.path.join(pdir, ".make_" + part + ".json"), "w") as handle:
                json.dump({"task": "make " + part, "seconds": round(time.time() - T0, 1)}, handle)
            sys.stdout.flush()
            os._exit(0)
        parts = {n: builders[n]() for n in names}
        plain_symbol_ring = builders["Plain_symbol_ring"]()
        report["timing"].append({"task": "build the parts", "seconds": round(time.time() - T0, 1)})
    tasks = []

    # ---- each part: valid solid, bed, STL read back, STEP, overhangs
    def part_task(name):
        shape = parts[name]
        ok = shape.isValid() and len(shape.Solids) == 1
        add("PASS" if ok else "FAIL", "%s is one valid solid" % name, "valid %s, %d solid(s), volume %.1f mm3" % (shape.isValid(), len(shape.Solids), shape.Volume))
        box = shape.optimalBoundingBox() if hasattr(shape, "optimalBoundingBox") else shape.BoundBox
        fits = box.XLength <= p.printer.bed_x and box.YLength <= p.printer.bed_y and box.ZLength <= p.printer.bed_z and abs(box.ZMin) < 1e-6
        add("PASS" if fits else "FAIL", "%s fits the bed with its bottom on Z = 0" % name, "%.1f x %.1f x %.1f mm, zmin %.3f" % (box.XLength, box.YLength, box.ZLength, box.ZMin))
        path = os.path.join(OUT, name + ".stl")
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=p.release.stl_linear_deflection, AngularDeflection=p.release.stl_angular_deflection)
        mesh.write(path)
        back = Mesh.Mesh(path)
        rel = abs(back.Volume - shape.Volume) / shape.Volume
        okm = back.isSolid() and not back.hasNonManifolds() and rel <= p.release.stl_volume_tolerance
        add("PASS" if okm else "FAIL", "STL of %s is a closed solid of the right volume" % name, "closed %s, non-manifold %s, volume off by %.3f %%" % (back.isSolid(), back.hasNonManifolds(), 100 * rel))
        shape.exportStep(os.path.join(OUT, name + ".step"))
        tris = [[tuple(v) for v in (f.Points[0], f.Points[1], f.Points[2])] for f in back.Facets]
        bad = plan.overhang_violations(tris, p.printability.max_overhang_angle, bed_z=0.0)
        if name == "Symbol_ring" and FAST:
            add("WARN", "Symbol_ring: the engraving is not checked", "fast mode: the symbols are not engraved (no overhang test inside the symbols, no removed-volume test)")
        elif name == "Symbol_ring":
            # the engraving: the hips of the grooves at the corners of the digits may reach `symbol_overhang_max` (on faces of a fraction of a mm2); nothing else may pass 45 degrees
            import math
            r_s, zc, hh = plan.symbol_surface_r(p), p.wheels.width / 2.0, plan.symbol_height(p)
            inside = [(a, tr) for a, tr in bad if min(math.hypot(v[0], v[1]) for v in tr) >= r_s - p.symbols.stroke_width / 2.0 - 0.1 and min(v[2] for v in tr) >= zc - hh / 2.0 - 0.4 and max(v[2] for v in tr) <= zc + hh / 2.0 + 0.4]
            outside = [x for x in bad if x not in inside]
            too_steep = [a for a, _ in inside if a > p.printability.symbol_overhang_max]
            add("PASS" if not outside else "FAIL", "%s has no overhang beyond %g degrees outside the symbols" % (name, p.printability.max_overhang_angle), "%d triangle(s) steeper outside the symbols" % len(outside))
            add("PASS" if not too_steep else "FAIL", "%s: overhangs inside the symbols stay below %g degrees" % (name, p.printability.symbol_overhang_max), "%d triangle(s) beyond 45 degrees at corners of the digits, worst %.1f degrees" % (len(inside), max((a for a, _ in inside), default=0.0)))
            gone = plain_symbol_ring.Volume - shape.Volume
            add("PASS" if gone >= plan.positions(p) else "FAIL", "%s: every symbol removes material" % name, "%.2f mm3 removed by %d symbols (at least %d expected)" % (gone, plan.positions(p), plan.positions(p)))
        elif name in ("Guide", "Container"):
            # the reference arrow on the rim is a mark like a symbol: the hips of its diagonal strokes may reach `symbol_overhang_max` (small faces); nothing else may pass 45 degrees
            import math
            r_e = plan.ends_radius(p)
            centre = plan.reading_angle(p) * (1.0 if name == "Guide" else -1.0)
            reach = p.symbols.line_width / 2.0 + 0.1                       # the 45-degree hip at the end of a stroke goes half the opening beyond it

            def in_arrow(tr):
                ang = [(math.degrees(math.atan2(v[1], v[0])) - centre + 180.0) % 360.0 - 180.0 for v in tr]
                return min(math.hypot(v[0], v[1]) for v in tr) >= r_e - p.symbols.line_width / 2.0 - 0.1 and max(abs(a) for a in ang) <= 10.0 and min(v[2] for v in tr) >= plan.arrow_span(p)[0] - reach and max(v[2] for v in tr) <= plan.arrow_span(p)[1] + reach
            if name == "Guide":                                            # the mark under the base is judged by itself, like the arrow
                import stroke_font
                font = stroke_font.load(os.path.join(stroke_font.ROOT, p.symbols.stroke_font_path))
                glyphs, m_reach = plan.mark_layout(p, font, cryptex.read_version())
                o = plan.engraved_opening(p)
                marked = [(a, tr) for a, tr in bad if max(v[2] for v in tr) <= o / 2.0 + 0.1 and max(math.hypot(v[0], v[1]) for v in tr) <= m_reach + o]
                bad = [x for x in bad if x not in marked]
                if not glyphs:
                    add("WARN", "Guide: the mark is engraved", "switched off (details.text.engrave_maker and engrave_version)")
                else:
                    steep = [a for a, _ in marked if a > p.printability.symbol_overhang_max]
                    add("PASS" if not steep else "FAIL", "Guide: the mark stays below %g degrees" % p.printability.symbol_overhang_max, "%d small triangle(s) beyond 45 degrees at corners of the letters, worst %.1f degrees" % (len(marked), max((a for a, _ in marked), default=0.0)))
                    missing, n = [], 0
                    for ch, lines in glyphs:                               # in the middle of every segment: empty half way down the groove, solid below it
                        for line in lines:
                            for (x0, y0), (x1, y1) in zip(line, line[1:]):
                                x, y = plan.mark_point(p, (x0 + x1) / 2.0, (y0 + y1) / 2.0)
                                n += 1
                                if shape.isInside(FreeCAD.Vector(x, y, o / 4.0), 1e-6, False) or not shape.isInside(FreeCAD.Vector(x, y, o / 2.0 + 0.3), 1e-6, False):
                                    missing.append(ch)
                    add("PASS" if not missing else "FAIL", "Guide: the mark is engraved", "%d points on the strokes of '%s', %d not in a groove %s" % (n, "".join(c for c, _ in glyphs), len(missing), sorted(set(missing))))
            inside = [(a, tr) for a, tr in bad if in_arrow(tr)]
            outside = [x for x in bad if x not in inside]
            too_steep = [a for a, _ in inside if a > p.printability.symbol_overhang_max]
            add("PASS" if not outside else "FAIL", "%s has no overhang beyond %g degrees" % (name, p.printability.max_overhang_angle), "%d triangle(s) steeper outside the arrow, worst %.1f degrees" % (len(outside), max((a for a, _ in outside), default=0.0)))
            add("PASS" if not too_steep else "FAIL", "%s: the arrow stays below %g degrees" % (name, p.printability.symbol_overhang_max), "%d small triangle(s) beyond 45 degrees at the hips of the arrow strokes, worst %.1f degrees" % (len(inside), max((a for a, _ in inside), default=0.0)))
        else:
            worst = max((a for a, _ in bad), default=0.0)
            add("PASS" if not bad else "FAIL", "%s has no overhang beyond %g degrees" % (name, p.printability.max_overhang_angle), "%d triangle(s) steeper, worst %.1f degrees" % (len(bad), worst))
        report["parts"].append({"name": name, "volume": round(shape.Volume, 1), "triangles": back.CountFacets})

    for name in parts:
        tasks.append(("part " + name, lambda name=name: part_task(name)))

    # ---- functional position: z from the bottom of the end plate; the container turned over (handle up), parked (free end `gap` above the plate) ----
    ph = plan.base_height(p)
    ht = p.ends.wall
    handle_z = ph + plan.guide_height(p) + p.wheels.gap + ht

    def container_at(dz):
        shape = parts["Container"].copy()
        shape.Placement = FreeCAD.Placement(Vector(0, 0, handle_z + dz), FreeCAD.Rotation(Vector(1, 0, 0), 180.0))
        return shape

    def turned(shape, deg, z):
        shape = shape.copy()
        shape.Placement = FreeCAD.Placement(Vector(0, 0, z), FreeCAD.Rotation(Vector(0, 0, 1), deg))
        return shape

    real = plan.code_indices(p)
    decoys = plan.decoys(p)
    lip = p.wheels.lip_thickness

    def rings(turn, engraved=False):
        """Symbol and code rings placed in the guide; turn[i] = degrees ring i is turned."""
        out = []
        for i in range(n_w):
            z = ph + plan.ring_z0(p, i)
            out.append(turned(parts["Symbol_ring"] if engraved else plain_symbol_ring, turn[i], z))
            out.append(turned(parts["Code_%d" % (i + 1)], turn[i], z + lip))
        return out

    open_turn = [plan.open_turn(p, i) for i in range(n_w)]
    top_ring = ph + plan.ring_z0(p, n_w - 1) + p.wheels.width
    z_f0 = ph + plan.finger_height(p, 0)                                          # centre of the lowest finger, closed
    travel = top_ring - z_f0 + plan.finger_half_base(p) + 1.0                    # the lowest finger must clear the top ring
    step = 1.0
    zs = [k * step for k in range(int(travel / step) + 2)]
    guide = parts["Guide"]
    col = parts["Collar"].copy()
    col.Placement = FreeCAD.Placement(Vector(0, 0, ph + cryptex.collar_bottom(p)), FreeCAD.Rotation())

    def collar_turned(deg, dz=0.0):
        return turned(parts["Collar"], deg, ph + cryptex.collar_bottom(p) + dz)

    touched = [""]                                                               # what the last contact was with (for the report)

    def blocked_at(turn, extra=None, dzs=None):
        """Smallest travel at which the container touches a ring, the collar or the guide (None if it passes through the whole travel); `dzs` limits the travel scanned.
        One distance per shape and per step: against a compound of all the shapes, a step takes three times longer (measured)."""
        shapes = rings(turn) + [col, guide] if extra is None else [extra]
        for dz in (zs if dzs is None else dzs):
            c = container_at(dz)
            for k, sh in enumerate(shapes):
                if c.distToShape(sh)[0] < 0.01 and any(container_at(dz + e).distToShape(sh)[0] < 0.01 for e in (-0.013, 0.013)):     # a real contact lasts: the distance of OCC is sometimes 0 at one position only (vertex on vertex, seen at 12 mm with 6 rings)
                    touched[0] = ("the %s ring %d" % ("symbol" if k % 2 == 0 else "code", k // 2 + 1)) if k < 2 * n_w and extra is None else ("the collar" if k == 2 * n_w else "the guide")
                    return dz
        return None

    def groove_task(i):
        d = container_at(0).distToShape(rings(open_turn)[2 * i + 1])[0]
        add("PASS" if abs(d - p.mechanism.notch_clearance) < 0.02 else "FAIL", "The finger of ring %d stands in the groove of its ring, closed" % (i + 1), "smallest distance of the closed container to code ring %d: %.3f mm, expected %.2f mm (tip clearance)" % (i + 1, d, p.mechanism.notch_clearance))

    chunks = [[zs[0]], [zs[len(zs) // 2]], [zs[-1]]]                             # the guard: the free travel is judged on the swept volume (below); these positions are also measured, one distance per shape, which must agree

    def scan_task(j):
        with open(os.path.join(OUT, ".scan%d.json" % j), "w") as handle:
            hit = blocked_at(open_turn, dzs=chunks[j])
            json.dump({"hit": hit, "with": touched[0]}, handle)

    def opens_task():
        hits = []
        for j in range(len(chunks)):
            path = os.path.join(OUT, ".scan%d.json" % j)
            with open(path) as handle:
                res = json.load(handle)
            hits.append((res["hit"], res.get("with", "")) if res["hit"] is not None else None)
            os.remove(path)
        hits = [h for h in hits if h is not None]
        hit = min(hits) if hits else None
        swept = swept_touch(open_turn)                                           # exact: the container pushed along the whole travel, no step to fall between
        bad = swept is not None or hit is not None
        add("PASS" if not bad else "FAIL", "The container travels the full stack with every notch on the slot (opens)",
            "swept volume over %.0f mm of travel: %s; measured at %d positions: %s" % (zs[-1], "free" if swept is None else "touches %s at z = %.1f mm" % swept, len(chunks), "free" if hit is None else "contact at %.0f mm with %s" % hit))

    def swept_touch(turn):
        """What the container touches over its whole travel with the rings turned as `turn` (the swept volume): (name, z) or None."""
        obstacles = [("the %s ring %d" % ("symbol" if k % 2 == 0 else "code", k // 2 + 1), shape) for k, shape in enumerate(rings(turn))] + [("the collar", col), ("the guide", guide)]
        return geometry.first_touch(geometry.sweep_pieces(container_at(0), zs[-1]), obstacles)

    def off_task(i):
        t = list(open_turn)
        t[i] += plan.pitch_angle(p)
        hit = swept_touch(t)
        add("PASS" if hit is not None else "FAIL", "Ring %d one position off blocks the fingers" % (i + 1), "the swept container %s" % ("touches nothing" if hit is None else "touches %s at z = %.1f mm" % hit))

    def decoy_task(i):
        pos, length = decoys[i][0]
        t = list(open_turn)
        t[i] = plan.symbol_angle(p, 0) - plan.symbol_angle(p, pos)
        hit = swept_touch(t)
        add("PASS" if hit is not None else "FAIL", "Ring %d with a decoy on the slot blocks the rail" % (i + 1), "decoy %.2f mm long, the swept container %s" % (length, "touches nothing" if hit is None else "touches %s at z = %.1f mm" % hit))

    for i in range(n_w):
        tasks.append(("closed groove %d" % (i + 1), lambda i=i: groove_task(i)))
    tasks += [("scan of the free travel %d" % (j + 1), lambda j=j: scan_task(j)) for j in range(len(chunks))]
    tasks.append(("opens", opens_task))
    late = {"opens"}                                                              # tasks that read the result of others: run after all the others
    for i in range(n_w):
        tasks.append(("ring %d off" % (i + 1), lambda i=i: off_task(i)))
        if p.mechanism.decoy_cut and decoys[i]:
            tasks.append(("ring %d decoy" % (i + 1), lambda i=i: decoy_task(i)))

    # clearances in the open position: the lowest finger halfway through ring 2 (its gate and the hole of the floor of its symbol ring)
    def mid_task():
        dz_mid = plan.finger_height(p, 1) - plan.finger_height(p, 0)
        c_mid = container_at(dz_mid)
        rg = rings(open_turn)
        d = c_mid.distToShape(rg[3])[0]
        want = min(p.mechanism.notch_clearance, p.mechanism.slide_clearance)
        add("PASS" if abs(d - want) < 0.01 or abs(d) < 0.01 else "FAIL", "A finger clears the gate of a code ring it passes through", "measured %.3f mm, expected %.2f mm (finger 2 stands in its own groove, so the nearest wall is the gate or the groove, 0 would be a contact)" % (d, want))
        d = c_mid.distToShape(rg[2])[0]
        add("PASS" if d > 0.05 else "FAIL", "A finger clears the hole of the floor of the symbol ring it passes through", "measured %.3f mm (hole radius %.2f, finger tip %.2f)" % (d, plan.lip_hole_radius(p), s["rail_tip_r"]))

    def rotation_task():
        d = turned(parts["Code_1"], 0, ph + plan.ring_z0(p, 0) + lip).distToShape(guide)[0]
        add("PASS" if abs(d - p.mechanism.rotation_clearance) < 0.01 else "FAIL", "A code ring turns on the guide with the rotation clearance", "measured %.3f mm, parameter %.2f mm" % (d, p.mechanism.rotation_clearance))

    def polygon_task():
        d = turned(plain_symbol_ring, 0, ph + plan.ring_z0(p, 0)).distToShape(turned(parts["Code_1"], 0, ph + plan.ring_z0(p, 0) + lip + 0.5))[0]
        add("PASS" if abs(d - p.mechanism.polygon_clearance) < 0.01 else "FAIL", "The symbol ring fits its code ring with the polygon clearance", "measured %.3f mm, parameter %.2f mm" % (d, p.mechanism.polygon_clearance))

    def collar_top_task():
        d = min(col.distToShape(sh)[0] for sh in rings(open_turn)[-2:])
        add("PASS" if d >= 0.05 else "FAIL", "The collar clears the top ring", "measured %.3f mm" % d)

    def collar_guide_task():
        d = col.distToShape(guide)[0]
        # across the flanks the gap is the axial play seen perpendicular to them (flank_run_factor axial for 1 radial), less than the radial clearance of the bore
        flank = p.collar.lug_axial_play / math.hypot(1.0, p.collar.flank_run_factor)
        want = min(p.collar.lug_clearance, flank)
        add("PASS" if abs(d - want) < 0.04 else "FAIL", "The locked collar clears the guide (bore, lug tips, groove flanks)",
            "smallest distance %.3f mm, expected %.3f (lug_clearance %.2f, lug_axial_play %.2f across the flanks)" % (d, want, p.collar.lug_clearance, p.collar.lug_axial_play))
        # the axial play of the locked collar, measured: free just inside `lug_axial_play`, in contact just beyond, up and down
        play, tol = p.collar.lug_axial_play, 0.04
        def touches(dz):
            return collar_turned(0.0, dz).common(guide).Volume > 1e-6
        free = not touches(play - tol) and not touches(-(play - tol))
        stopped = touches(play + tol) and touches(-(play + tol))
        add("PASS" if free and stopped else "FAIL", "The locked collar has the stated axial play", "free at +-%.2f mm: %s; stopped at +-%.2f mm: %s" % (play - tol, free, play + tol, stopped))

    def collar_container_task():
        d = col.distToShape(container_at(0))[0]
        add("PASS" if d >= 0.05 else "FAIL", "The collar clears the closed container", "smallest distance %.3f mm; relief radius %.2f, rail tip r %.2f" % (d, s["relief_r"], s["rail_tip_r"]))

    def closed_task():
        # the teeth and the rim of the handle, closed: clear of the collar and the guide
        closed = container_at(0)
        d_col, d_gui = closed.distToShape(col)[0], closed.distToShape(guide)[0]
        want = min(p.container.skirt_clearance, p.wheels.gap)
        add("PASS" if 0.5 * want <= d_col <= p.container.skirt_clearance + 0.02 and d_gui >= 0.05 else "FAIL", "The closed container (teeth meshed, rim over the collar) clears the collar and the guide", "collar %.3f mm, guide %.3f mm; the rim is %.2f mm off the collar, the teeth %.2f mm apart vertically" % (d_col, d_gui, p.container.skirt_clearance, p.wheels.gap))

    def play_task(deg):
        play = p.wheels.gap / plan.tooth_depth(p, plan.teeth_r_out(p)) * plan.tooth_half_pitch(p)
        d = container_at(0).distToShape(collar_turned(deg))[0]
        add("PASS" if d > 0.0 else "FAIL", "A collar turned by %+.1f degree is still free of the teeth (their play)" % deg, "distance %.3f mm (play of the teeth about %.1f degrees)" % (d, play))

    def stop_task(dz, deg):
        d = container_at(dz).distToShape(collar_turned(deg))[0]
        add("PASS" if d < 0.01 else "FAIL", "The container (lifted %.1f mm) stops a collar turned by %+.0f degrees" % (dz, deg), "distance %.3f mm (0 = the teeth are in the way)" % d)

    def finger_stop_task(deg):
        # the rectangular fingers alone (no teeth) stop a collar turned off its locked angle: the play is about a degree, so 3 degrees touch them, 0 does not
        fingers = Part.makeCompound(cryptex.collar_fingers(p))
        fingers.Placement = FreeCAD.Placement(Vector(0, 0, handle_z), FreeCAD.Rotation(Vector(1, 0, 0), 180.0))
        d = fingers.distToShape(collar_turned(deg))[0]
        want_stop = abs(deg) > 0.0
        add("PASS" if (d < 0.01) == want_stop and (want_stop or d >= 0.05) else "FAIL", "The rectangular fingers stop a collar turned by %+.1f degrees" % deg,
            "distance %.3f mm (0 = a finger is in the way; play of the fingers about %.1f degrees)" % (d, plan.collar_finger_play(p)[1]))

    def collar_block_task(deg):
        # the collar turned off its locked angle blocks the rail (the container leaves only when the relief is on the slot)
        hit = blocked_at(None, extra=collar_turned(deg))
        add("PASS" if hit is not None else "FAIL", "A collar turned by %+.0f degrees blocks the container (teeth, then fingers)" % deg, "first contact %s" % ("none" if hit is None else "at %.0f mm of travel" % hit))

    def fit_task():
        # fitting the collar: it comes down the entry slots, then turns by `turn` degrees, going down by `rise`: no contact on the way
        steps = [(p.collar.turn, p.collar.rise + z_above) for z_above in (6.0, 3.0, 1.5)]
        for k in range(0, 7):
            a_ = p.collar.turn * (1.0 - k / 6.0)
            steps.append((a_, p.collar.rise * a_ / p.collar.turn))
        worst = 99.0
        for a_, dz in steps:
            dd = collar_turned(a_, dz).distToShape(guide)[0]
            worst = min(worst, dd)
            report.setdefault("fit_steps", []).append([round(a_, 1), round(dz, 2), round(dd, 3)])
        add("PASS" if worst >= 0.05 else "FAIL", "The collar goes down the entry slots and turns to its locked angle without touching the guide", "%d positions, smallest distance %.3f mm" % (len(steps), worst))

    tasks += [("finger gate and floor hole", mid_task), ("rotation clearance", rotation_task), ("polygon clearance", polygon_task), ("collar top ring", collar_top_task),
              ("collar guide", collar_guide_task), ("collar container", collar_container_task), ("closed container", closed_task)]
    tasks += [("teeth play %+.1f" % deg, lambda deg=deg: play_task(deg)) for deg in (-0.4, 0.4)]
    tasks += [("collar stop %.1f %+.0f" % (dz, deg), lambda dz=dz, deg=deg: stop_task(dz, deg)) for dz in (0.0, 0.4) for deg in (-4.0, 4.0)]
    tasks += [("finger stop %+.1f" % deg, lambda deg=deg: finger_stop_task(deg)) for deg in (-3.0, 0.0, 3.0)]
    tasks += [("collar blocks %+.0f" % deg, lambda deg=deg: collar_block_task(deg)) for deg in (-5.0, 5.0)]
    tasks.append(("collar fitting", fit_task))

    # ---- documents
    def documents():
        doc = FreeCAD.newDocument("Cryptex_Assembly")
        group = doc.addObject("App::Part", "Assembly")
        placed = [("Guide", guide)] + [("Ring_%d" % (k // 2 + 1) + ("_symbol" if k % 2 == 0 else "_code"), sh) for k, sh in enumerate(rings(open_turn, engraved=True))] + [("Container", container_at(0)), ("Collar", col)]
        for name, sh in placed:
            obj = doc.addObject("Part::Feature", name)
            obj.Shape = sh
            group.addObject(obj)
        doc.recompute()
        # colours: the material of each shape (App side) and, written into the file by hand because the interface is not running, the colour of each view provider
        palette = {"Guide": (0.55, 0.58, 0.65), "Ring_": (0.95, 0.78, 0.25), "Container": (0.85, 0.25, 0.22), "Collar": (0.55, 0.38, 0.80)}
        colours = {}
        for obj in group.Group:
            rgb = next(v for k, v in palette.items() if obj.Name.startswith(k))
            if obj.Name.endswith("_code"):
                rgb = (0.22, 0.68, 0.34)
            colours[obj.Name] = rgb
            try:
                obj.ShapeMaterial = FreeCAD.Material(DiffuseColor=rgb + (1.0,))
            except Exception:
                pass
        doc.recompute()
        fcstd = os.path.join(OUT, "Cryptex_Assembly.FCStd")
        doc.saveAs(fcstd)
        import zipfile
        import shutil
        rows = []
        for name, rgb in colours.items():
            packed = (int(rgb[0] * 255) << 24) | (int(rgb[1] * 255) << 16) | (int(rgb[2] * 255) << 8) | 255
            rows.append('<ViewProvider name="%s" expanded="0"><Properties Count="2" TransientCount="0"><Property name="ShapeColor" type="App::PropertyColor"><PropertyColor value="%d"/></Property><Property name="Visibility" type="App::PropertyBool"><Bool value="true"/></Property></Properties></ViewProvider>' % (name, packed))
        # the camera element is required by the reader of the interface (without it: "Reading failed from embedded file: GuiDocument.xml"): a view from the front, above, on the middle of the assembly
        aim = FreeCAD.Rotation(Vector(0.98187435, -0.18909895, -0.012812365), math.degrees(0.96170765))
        centre = Vector(0, 0, plan.total_height(p) / 2.0)
        eye = centre - aim.multVec(Vector(0, 0, -1)) * 300.0
        camera = ("OrthographicCamera {&#10;  viewportMapping ADJUST_CAMERA&#10;  position %.4f %.4f %.4f&#10;  orientation 0.98187435 -0.18909895 -0.012812365  0.96170765&#10;  nearDistance 10&#10;  farDistance 700&#10;"
                  "  aspectRatio 1&#10;  focalDistance 300&#10;  height %.1f&#10;&#10;}&#10;") % (eye.x, eye.y, eye.z, 1.6 * plan.total_height(p))
        gui = ("<?xml version='1.0' encoding='utf-8'?>\n<Document SchemaVersion=\"1\" HasExpansion=\"1\"><Expand /><ViewProviderData Count=\"%d\">%s</ViewProviderData><Camera settings=\"%s\"/></Document>\n"
               % (len(rows), "".join(rows), camera))
        tmp = fcstd + ".tmp"
        with zipfile.ZipFile(fcstd) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
            for item in src.infolist():
                if item.filename != "GuiDocument.xml":
                    dst.writestr(item, src.read(item.filename))
            dst.writestr("GuiDocument.xml", gui)
        shutil.move(tmp, fcstd)
        Part.makeCompound([sh for _, sh in placed]).exportStep(os.path.join(OUT, "Cryptex_Assembly.step"))
        report["files"] = ["Cryptex_Assembly.FCStd", "Cryptex_Assembly.step"]
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, (ax, ax2) = plt.subplots(1, 2, figsize=(17, 10), gridspec_kw={"width_ratios": [1, 1.15]})
            colours = {"Guide": "#888888", "Ring": "#2ca02c", "Container": "#d62728", "Collar": "#9467bd"}
            z_cut = ph + cryptex.collar_bottom(p) + cryptex.lug_height_in_collar(p)
            for name, sh in placed:
                colour = [v for k, v in colours.items() if name.startswith(k)][0]
                for wire in sh.slice(Vector(0, 1, 0), 0.0):
                    pts = wire.discretize(Deflection=0.05)
                    ax.plot([q.x for q in pts], [q.z for q in pts], color=colour, lw=0.8)
                if name in ("Guide", "Collar", "Container"):
                    for wire in sh.slice(Vector(0, 0, 1), z_cut):
                        pts = wire.discretize(Deflection=0.03)
                        ax2.plot([q.x for q in pts], [q.y for q in pts], color=colour, lw=0.8)
            ax.set_aspect("equal")
            ax2.set_aspect("equal")
            ax2.set_title("plan section through the lugs (z = %.1f mm): lugs in the L-grooves, relief on the slot at +X" % z_cut, fontsize=8)
            fig.savefig(os.path.join(OUT, "assembly_section.png"), dpi=100, metadata={"Software": None})      # no text chunk: the picture is published
            report["files"].append("assembly_section.png")
        except Exception as exc:
            add("WARN", "Picture of the functional position", "not made: %s" % exc)


    tasks.append(("documents", documents))
    if STAGE == "build":
        with open(os.path.join(OUT, "tasks.json"), "w") as handle:
            json.dump({"tasks": [label for label, _ in tasks], "late": [label in late for label, _ in tasks], "seconds": round(time.time() - T0, 1)}, handle)
        sys.stdout.flush()
        os._exit(0)
    if STAGE == "task":
        k = int(os.environ["CX_TASK"])
        res = work(tasks[k][1])
        with open(os.path.join(OUT, ".task%d.json" % k), "w") as handle:
            json.dump(res, handle)
        sys.stdout.flush()
        os._exit(0)
    for label, fn in [t for t in tasks if t[0] not in late] + [t for t in tasks if t[0] in late]:
        res = work(fn)
        if "error" in res:
            raise RuntimeError("task %r failed:\n%s" % (label, res["error"]))
        report["timing"].append({"task": label, "seconds": res["seconds"]})
    report["timing"].append({"task": "total", "seconds": round(time.time() - T0, 1)})
except Exception:
    report["error"] = traceback.format_exc()
finish()
