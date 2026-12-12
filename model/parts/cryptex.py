# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""cryptex.py -- the parts of the complete cryptex, built with FreeCAD Part from the parameters and the plan.

Axis along Z, the bottom of each part on Z = 0, which is its print orientation (no support: nothing steeper than 45 degrees). Parts: the guide (end plate, slotted
tube, three L-shaped bayonet grooves near its open end), the container (cup with a rail, handle plate), one code ring per wheel (polygon outside, one through notch and some
decoys), the symbol ring (round outside, polygonal bore, floor that keeps the code ring in), the collar (bayonet lugs inside, a relief for the rail). No symbols yet. Every solid is finished
with .copy(). Heights from the top of the end plate come from `plan` (ring_z0, guide_height, container_length)."""
import math
import FreeCAD
import Part
from FreeCAD import Vector

import plan
from parts import geometry


def _cyl(r, h, z0=0.0):
    return Part.makeCylinder(r, h, Vector(0, 0, z0), Vector(0, 0, 1))


def _helix_arc(profile_rz, radius, pitch, angle, start_angle, z_start):
    """The solid swept by a profile (closed polygon of (r, z) points in the plane through the axis, z relative to the start) along `angle` degrees of a right-hand
    helix of the given radius and pitch, starting at `start_angle` and `z_start`."""
    helix = Part.Wire(Part.makeHelix(pitch, pitch * angle / 360.0, radius))
    pts = [Vector(r, 0, z) for r, z in profile_rz]
    sweep = helix.makePipeShell([Part.makePolygon(pts + [pts[0]])], True, True)
    solid = Part.Solid(sweep) if sweep.ShapeType == "Shell" else sweep
    solid = solid.copy()
    solid.rotate(Vector(0, 0, 0), Vector(0, 0, 1), start_angle)
    solid.translate(Vector(0, 0, z_start))
    return solid


def collar_bottom(p):
    """Height (from the top of the end plate) of the bottom of the collar: above the top ring, one gap."""
    return plan.park_length(p) + plan.stack_length(p) + p.wheels.gap


def collar_height(p):
    return p.collar.height - p.wheels.gap


def lug_height_in_collar(p):
    """Height of the centre of the lugs above the bottom of the collar."""
    return collar_height(p) / 2.0


def build_guide(p):
    """The guide: end plate, slotted tube, and near the open end three L-shaped grooves for the lugs of the collar: an axial entry slot from the top, then a groove
    that follows a gentle helix (`rise` over `turn` degrees) down to a fixed end. The groove has 45-degree flanks (a little shallower, see plan.flank_run)."""
    s = plan.radial_stack(p)
    ph, h = plan.base_height(p), plan.guide_height(p)
    r_t, r_i = s["guide_outer_r"], s["guide_inner_r"]
    plate = _cyl((plan.outer_diameter(p) + p.core.plate_extra) / 2.0, ph)
    body = plate.fuse(_cyl(r_t, ph + h))
    floor = ph - p.ends.depth                                              # the bore goes down into the base: the container sinks into this recess
    bore = _cyl(r_i, ph + h - floor, floor) if p.core.section == "round" else _prism(plan.polygon_points(plan.section_corner_r(p, r_i), plan.polygon_sides(p)), ph + h - floor, floor)
    body = body.cut(bore)
    body = body.cut(line_cutters(p, plate.BoundBox.XMax, -0.5, ph + 0.5))             # the same lines on the rim of the base
    for c in arrow_cutters(p, plan.reading_angle(p), plate.BoundBox.XMax):    # the reference arrow on the rim of the base
        body = body.cut(c)
    body = engrave_mark(p, body)
    slot = Part.makeBox(r_t + 1.0 - (r_i - 1.0), s["slot_width"], ph + h + 1.0 - floor, Vector(r_i - 1.0, -s["slot_width"] / 2.0, floor))
    for a in plan.finger_angles(p):                                        # one slot per finger of the pattern, down to the floor of the recess (the bars of the container go that deep)
        body = body.cut(_rot(slot, a))
    if p.wheels.labyrinth > 0:
        body = body.fuse(labyrinth_ridge(p, ph))                           # the V ridge on the plate, under the groove of the first ring
    c, d, k = p.collar.lug_clearance, p.collar.lug_depth, p.collar.flank_run_factor
    gb, gs = plan.groove_bottom(p), plan.groove_surface(p)
    e = 0.3
    profile = [(r_t + e, -gs / 2.0 - e * k), (r_t - d, -gb / 2.0), (r_t - d, gb / 2.0), (r_t + e, gs / 2.0 + e * k)]
    pitch = plan.helix_pitch(p)
    c_ang = math.degrees(c / r_t)
    half_lug = p.collar.lug_arc / 2.0 + c_ang
    z_lock = ph + collar_bottom(p) + lug_height_in_collar(p)             # height of the centre line of a groove at the locked end
    cutters = []
    for lock in plan.lug_angles(p):
        start = lock - half_lug
        groove = _helix_arc(profile, r_t, pitch, p.collar.turn + half_lug + 5.0, start, z_lock - half_lug * pitch / 360.0)
        entry = lock + p.collar.turn
        z_entry = z_lock + p.collar.rise
        top = ph + h + 1.0
        # the entry slide ends at the bottom with the ramp (the lower flank of the groove), not with a flat floor: a revolved profile whose floor is that flank,
        # limited to the entry sector (turned away from the seam), 0.02 mm deeper than the groove bottom (same radius: the cut did nothing)
        r_lo, r_hi = r_t - d - 0.02, r_t + 1.5
        z_lo = z_entry - gb / 2.0 - (r_hi - (r_t - d)) * k                # the lower flank of the groove, extended outwards
        prof = [(r_lo, z_entry - gb / 2.0 - 0.02 * k), (r_hi, z_lo), (r_hi, top), (r_lo, top)]
        sector = Part.makeCylinder(r_hi + 0.5, top - z_lo + 1.0, Vector(0, 0, z_lo - 1.0), Vector(0, 0, 1), p.collar.entry_arc)
        slide = _rot(_revolved(prof), 90.0).common(sector)
        cutters += [groove, _rot(slide, entry - p.collar.entry_arc / 2.0)]
    for c in cutters:
        body = body.cut(c)
    body = body.removeSplitter()
    if len(body.Solids) > 1:                                               # the cuts of two grooves may leave a shard of a few thousandths of a mm3 (6 rings, 2026-12-06): dropped, never a real piece
        big = max(body.Solids, key=lambda s: s.Volume)
        if all(s.Volume < 1.0 for s in body.Solids if not s.isSame(big)):
            body = big
    return body.copy()


def read_version():
    """The text of the file VERSION."""
    import os
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "VERSION"), encoding="utf-8") as handle:
        return handle.read().strip()


def engrave_mark(p, body):
    """The maker mark and the version in V grooves (opening `plan.engraved_opening`) in the underside of the base, the face on the bed (z = 0): no support, the flanks
    are at 45 degrees. One cut per letter, nudged by microns on failure (as `geometry.cut_runs`)."""
    import os
    import stroke_font
    font = stroke_font.load(os.path.join(stroke_font.ROOT, p.symbols.stroke_font_path))
    opening = plan.engraved_opening(p)
    for ch, lines in plan.mark_layout(p, font, read_version())[0]:
        # the cutter has its depth towards -z: turned by 180 degrees about X it goes up into the part, which mirrors y as a view from below does; then turned so that
        # the top of the letters points to the reference arrow (plan.mark_point says the same for the checks)
        cutters = geometry.groove_cutters(lines, opening)
        for attempt in range(4):
            tools = []
            for c in cutters:
                c = c.copy()
                c.translate(Vector(0.001 * attempt, 0.0007 * attempt, 0))
                c.rotate(Vector(0, 0, 0), Vector(1, 0, 0), 180)
                c.rotate(Vector(0, 0, 0), Vector(0, 0, 1), plan.reading_angle(p) + 90.0)
                tools.append(c)
            result = body.cut(tools)
            if not result.isNull() and result.isValid():
                break
        else:
            raise ValueError("the letter %r of the mark could not be cut after 4 tries" % ch)
        body = result
    return body


def _v_stroke(p, x0, y0, x1, y1):
    """A V groove (45-degree flanks, opening `symbols.line_width`) along the segment (x0, y0)-(x1, y1) of the plane z = 0, going into the part (z > 0): the cutter."""
    o = p.symbols.line_width
    length = math.hypot(x1 - x0, y1 - y0)
    tri = [Vector(0, -(o / 2.0 + 0.3), -0.3), Vector(0, o / 2.0 + 0.3, -0.3), Vector(0, 0, o / 2.0)]
    prism = Part.Face(Part.makePolygon(tri + [tri[0]])).extrude(Vector(length, 0, 0))
    prism.rotate(Vector(0, 0, 0), Vector(0, 0, 1), math.degrees(math.atan2(y1 - y0, x1 - x0)))
    prism.translate(Vector(x0, y0, 0))
    return prism


def arrow_cutters(p, angle, radius):
    """The strokes of the reference arrow (shaft and two barbs) on the cylinder of `radius` (the rim of the base or of the handle, whose free face is z = 0), at `angle` degrees:
    the shaft runs along the axis between the two margins (`plan.arrow_span`), and the head points towards the rings (+z). Drawn on the plane (x, y) = (height, tangent) with the depth
    going in, then stood up against the cylinder."""
    m = p.marks
    if p.symbols.line_width <= 0:
        return []
    z0, z1 = plan.arrow_span(p)
    h, a = m.arrow_head, math.radians(m.arrow_head_angle)
    runs = [[(z0, 0.0), (z1, 0.0)], [(z1, 0.0), (z1 - h * math.cos(a), h * math.sin(a))], [(z1, 0.0), (z1 - h * math.cos(a), -h * math.sin(a))]]
    stand = FreeCAD.Matrix(0, 0, 1, radius, 0, -1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1)        # (x, y, z) -> (radius + z, -y, x): z points out of the surface
    cutters = []
    for run in runs:
        c = geometry.run_cutter(run, p.symbols.line_width)                           # a V prism with a 45-degree hip at each end: no flat end face to hang in the air
        c.Placement = FreeCAD.Placement(stand)
        cutters.append(_rot(c, angle))
    return cutters


def _revolved(points_rz):
    """A closed polygon given as (r, z) points, revolved all round the axis."""
    pts = [Vector(r, 0, z) for r, z in points_rz]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).revolve(Vector(0, 0, 0), Vector(0, 0, 1), 360)


def labyrinth_ridge(p, z):
    """The V ridge on the top of a symbol ring (or the plate) whose top is at height `z`: 45-degree flanks, `labyrinth` high, on the middle of the wall."""
    r, h, e = plan.labyrinth_radius(p), p.wheels.labyrinth, 0.3
    return _revolved([(r - h, z - e), (r + h, z - e), (r + h, z), (r, z + h), (r - h, z)])


def labyrinth_groove(p, z):
    """The V groove under a ring whose bottom is at height `z`: as deep as the ridge is high, flanks a little steeper than 45 degrees (see
    plan.labyrinth_groove_half), to cut out of the bottom face."""
    r, h, e = plan.labyrinth_radius(p), p.wheels.labyrinth, 0.3
    k = p.mechanism.groove_run_factor
    return _revolved([(r - (h + e) / k, z - e), (r + (h + e) / k, z - e), (r, z + h)])


def line_cutters(p, radius, z0, z1):
    """The V grooves (45-degree flanks) of the lines between two symbols, on a cylinder of the given radius, from `z0` to `z1`: vertical, so no overhang."""
    o = p.symbols.line_width
    if o <= 0:
        return []
    tri = [Vector(radius + 0.3, -(o / 2.0 + 0.3), z0), Vector(radius + 0.3, o / 2.0 + 0.3, z0), Vector(radius - o / 2.0, 0, z0)]
    prism = Part.Face(Part.makePolygon(tri + [tri[0]])).extrude(Vector(0, 0, z1 - z0))
    return [_rot(prism, a) for a in plan.line_angles(p)]


def _teeth_wedges(p, z_top, z_lo, z_hi, shrink=0.0):
    """The valleys of the sharks' teeth as solids: for each valley (angles 0, pitch, 2 pitch ...) the region above the two flank planes, between the teeth radii
    and `z_lo` .. `z_hi` (`shrink` narrows that ring on both sides). The flanks are planes through the point (0, 0, z_top) on the axis, containing the radial crest line (at z_top) and the radial floor line,
    which deepens with the radius (plan.tooth_depth). Used as cutters in the collar, and, shifted, as the material of the teeth of the handle."""
    n = p.collar.teeth
    half = plan.tooth_half_pitch(p)
    kappa = math.sin(math.radians(half)) * math.tan(math.radians(p.collar.tooth_flank))
    ring = _cyl(plan.teeth_r_out(p) - shrink, z_hi - z_lo, z_lo).cut(_cyl(plan.teeth_r_in(p) + shrink, z_hi - z_lo, z_lo))
    wedges = []
    for k in range(n):
        theta = 360.0 * k / n
        u_f = Vector(math.cos(math.radians(theta)), math.sin(math.radians(theta)), -kappa)
        piece = ring
        for side in (-1.0, 1.0):
            t = math.radians(theta + side * half)
            normal = Vector(math.cos(t), math.sin(t), 0.0).cross(u_f)
            if normal.z < 0:
                normal = normal * -1.0
            normal.normalize()
            box = Part.makeBox(120.0, 120.0, 60.0, Vector(-60.0, -60.0, 0.0))
            box.Placement = FreeCAD.Placement(Vector(0, 0, z_top), FreeCAD.Rotation(Vector(0, 0, 1), normal))
            piece = piece.common(box)
        wedges.append(piece)
    return wedges


def collar_fingers(p):
    """The rectangular fingers of the container at the level of the collar (built in the print frame of the container, handle at z = 0): the bar of every slot is thickened
    to the tip radius of the fingers, `rail_width` wide, from the plate of the handle over the length of the collar less the gap; they stand in the reliefs of the collar,
    so a collar cannot turn off its locked angle while the container is closed (the sharks' teeth do the same, more weakly)."""
    s = plan.radial_stack(p)
    w, e = p.mechanism.rail_width, 0.5
    ht = p.ends.wall
    x0 = s["guide_outer_r"] - 0.3                                       # sunk 0.3 mm into the bar
    box = Part.makeBox(s["rail_tip_r"] - x0, w, plan.collar_finger_length(p) + e, Vector(x0, -w / 2.0, ht - e))
    return [_rot(box, -a) for a in plan.finger_angles(p)]


def build_container(p):
    """The cup of the container: handle plate, tube open at the free end, one triangular finger per ring (45-degree flanks, flat tip `finger_tip`) at the height of
    the groove of its ring when the container is closed; under the handle a rim (skirt) that covers the collar and sharks' teeth that mesh with those of the collar."""
    s = plan.radial_stack(p)
    r_c = s["container_outer_r"]
    r_in = s["cavity_r"]
    ht, length = p.ends.wall, plan.container_length(p)
    handle = _cyl((plan.outer_diameter(p) + p.container.handle_extra) / 2.0, ht)
    outside = _cyl(r_c, length) if p.core.section == "round" else _prism(plan.polygon_points(plan.section_corner_r(p, r_c), plan.polygon_sides(p)), length)
    body = handle.fuse(outside.cut(_cyl(r_in, length - ht, ht)))
    w = p.mechanism.rail_width
    tip, e, f = s["rail_tip_r"], 0.5, p.mechanism.finger_tip / 2.0
    fingers = []
    for i in range(p.wheels.count):
        zc = length - plan.finger_offset(p, i)
        half = plan.finger_half_base(p)                                  # the tooth: 45-degree flanks from the tip down to the outer surface of the guide
        g = s["guide_outer_r"]
        pts = [Vector(g - 0.3, -w / 2.0, zc - half - 0.3), Vector(tip, -w / 2.0, zc - f), Vector(tip, -w / 2.0, zc + f), Vector(g - 0.3, -w / 2.0, zc + half + 0.3)]   # sunk 0.3 mm into the bar, the flank keeps its 45 degrees
        finger = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(Vector(0, w, 0))
        for a in plan.finger_angles(p):
            fingers.append(_rot(finger, -a))                           # built in the print frame, then turned over (mirror about X): the angle changes sign
    bar = Part.makeBox(s["guide_outer_r"] - (r_c - e), w, length - ht + e, Vector(r_c - e, -w / 2.0, ht - e))   # the bar: the whole length of the tube, flush with the outer surface of the guide, in the slot
    for a in plan.finger_angles(p):
        fingers.append(_rot(bar, -a))
    fingers += collar_fingers(p)
    # the rim that covers the collar, and the teeth that mesh with those of the collar (built closed, handle above the collar, then turned over into the print position)
    s_in, s_out = plan.skirt_radii(p)
    fingers.append(_cyl(s_out, plan.skirt_length(p) + 0.5, ht - 0.5).cut(_cyl(s_in, plan.skirt_length(p) + 0.5, ht - 0.5)))
    v = p.wheels.gap
    teeth = _teeth_wedges(p, v, v - plan.tooth_depth(p, plan.teeth_r_out(p)) - 0.5, v + 0.5, p.collar.teeth_clearance)
    for t in teeth:
        t.rotate(Vector(0, 0, 0), Vector(1, 0, 0), 180.0)
        t.translate(Vector(0, 0, ht + v))
    fingers += teeth
    body = body.fuse(fingers)
    body = body.cut(line_cutters(p, handle.BoundBox.XMax, -0.5, ht + plan.skirt_length(p) + 0.5))      # the same lines as on the guide, on the rim of the handle
    for c in arrow_cutters(p, -plan.reading_angle(p), handle.BoundBox.XMax):          # the reference arrow on the rim of the handle (built in the print frame: the angle changes sign)
        body = body.cut(c)
    return body.removeSplitter().copy()


def _prism(points, height, z0=0.0):
    return geometry.prism(points, height, z0)


def _rot(shape, deg):
    return geometry.rot(shape, deg)


def build_code_ring(p, index):
    """Code ring `index` (0 = nearest the end plate): polygon outside (one side per symbol), bore on the guide tube, one through notch at the angle of its code
    symbol, and the decoys: notches short along the axis, from the entry face (on the bed) up to a 45-degree roof."""
    s = plan.radial_stack(p)
    w = plan.code_ring_width(p)
    n = plan.polygon_sides(p)
    r_b = s["code_ring_inner_r"]
    ring = _prism(plan.polygon_points(plan.polygon_radius(p), n), w).cut(_cyl(r_b, w))
    nw, d = plan.notch_width(p), s["notch_depth"]
    notch = Part.makeBox(d + 1.0, nw, w + 1.0, Vector(r_b - 1.0, -nw / 2.0, -0.5))
    for pos in plan.notch_positions(p, index):                         # one gate per finger: the pattern shifted by the code
        ring = ring.cut(_rot(notch, plan.symbol_angle(p, pos)))
    # the circular groove of the finger at the middle of the ring: a V (45-degree flanks) all round, so that the ring turns freely while the finger holds the container
    zc, apex = w / 2.0, r_b + d
    gp = [Vector(r_b - 0.5, 0, zc - plan.groove_half_width(p, r_b - 0.5)), Vector(apex, 0, zc - plan.groove_half_width(p, apex)), Vector(apex, 0, zc + plan.groove_half_width(p, apex)), Vector(r_b - 0.5, 0, zc + plan.groove_half_width(p, r_b - 0.5))]
    ring = ring.cut(Part.Face(Part.makePolygon(gp + [gp[0]])).revolve(Vector(0, 0, 0), Vector(0, 0, 1), 360))
    dd = plan.dimple_depth(p)
    dimple = Part.makeCone(0.0, dd + 0.3, dd + 0.3, Vector(plan.code_mark_r(p), 0, w - dd), Vector(0, 0, 1))   # 45-degree cone (width `marks.dimple_width` at the surface, the 0.3 continues it above the top face for a clean cut): the mark over the first gate
    ring = ring.cut(_rot(dimple, plan.code_mark_angle(p, index)))
    for pos, length in (plan.decoys(p)[index] if p.mechanism.decoy_cut else []):
        pts = [Vector(r_b - 1.0, -nw / 2.0, -0.5), Vector(r_b + d, -nw / 2.0, -0.5), Vector(r_b + d, -nw / 2.0, length - d), Vector(r_b - 1.0, -nw / 2.0, length + 1.0)]   # the 45-degree roof goes on inside the bore: no flat sliver is left at the edges of the notch
        decoy = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(Vector(0, nw, 0))
        ring = ring.cut(_rot(decoy, plan.symbol_angle(p, pos)))
    return ring.removeSplitter().copy()


def build_symbol_ring(p, symbols=True):
    """The symbol ring: round outside or (symbols.surface) a regular polygon with one flat per symbol, in the circle of the ends; polygonal bore `polygon_clearance` larger than
    the code ring; a floor (lip) at the bottom with a round hole clear of the finger tip, so that the code ring rests in it; the V ridge and groove of the labyrinth; the
    symbols engraved (round stroke font) on the cylinder or on the flats. The lines between the symbols are cut only on a round ring (on a polygon the corners are the lines)."""
    w, lip = p.wheels.width, p.wheels.lip_thickness
    n = plan.polygon_sides(p)
    r_bore = plan.polygon_offset_radius(plan.polygon_radius(p), n, p.mechanism.polygon_clearance)
    if plan.surface(p) == "polygon":
        outside = _prism(plan.polygon_points(plan.ring_outer_polygon_r(p), n), w)
    else:
        outside = _cyl(plan.outer_diameter(p) / 2.0, w)
    ring = outside.cut(_prism(plan.polygon_points(r_bore, n), w - lip, lip))
    ring = ring.cut(_cyl(plan.lip_hole_radius(p), lip + 1.0, -0.5))
    if p.wheels.labyrinth > 0:
        ring = ring.cut(labyrinth_groove(p, 0.0)).fuse(labyrinth_ridge(p, w))
    if plan.surface(p) == "round":
        ring = ring.cut(line_cutters(p, plan.outer_diameter(p) / 2.0, p.wheels.lip_thickness, w + 0.5))        # the lines between the symbols, from the floor up to the top
    ring = ring.removeSplitter().copy()
    return engrave_symbols(p, ring) if symbols else ring


def engrave_symbols(p, ring):
    """Every symbol of `wheels.symbols` engraved on the ring: round stroke font, ink `plan.symbol_height` high, stroke `symbols.stroke_width` wide (V groove, depth half of it), centred on its
    flat or on its place on the cylinder, in the middle of the ring's height."""
    import os
    import stroke_font
    font = stroke_font.load(os.path.join(stroke_font.ROOT, p.symbols.stroke_font_path))
    r_surf = plan.symbol_surface_r(p)
    opening = p.symbols.stroke_width
    for k, ch in enumerate(p.wheels.symbols):
        lines = stroke_font.strokes(stroke_font.glyph(font, ch), plan.symbol_height(p), opening)
        turn = plan.symbol_turned(p)
        if turn is not None:
            lines = stroke_font.turned(lines, clockwise=(turn == "clockwise"))
        lines, iw, _ = stroke_font.centred(lines, opening)
        sag = 0.0 if plan.surface(p) == "polygon" else (iw / 2.0) ** 2 / (2.0 * r_surf)      # a flat has no sagitta; on the cylinder the surface falls away at the sides of a glyph
        ring = geometry.cut_runs(ring, geometry.groove_cutters(lines, opening), plan.symbol_angle(p, k), r_surf, p.wheels.width / 2.0, sag / 2.0)
    return ring.copy()


def build_collar(p):
    """The collar: a ring with a bore on the guide tube, three lugs inside (they follow the helix of the grooves) and a relief for the rail, aligned with the slot
    of the guide when the collar is locked. Lug positions are in the locked angle (plan.lug_angles)."""
    s = plan.radial_stack(p)
    h = collar_height(p)
    r_out = plan.collar_radius(p)
    r_b = s["collar_bore_r"]
    body = _cyl(r_out, h).cut(_cyl(r_b, h))
    relief = Part.makeBox(s["relief_r"] - (r_b - 1.0), s["relief_width"], h + 1.0, Vector(r_b - 1.0, -s["relief_width"] / 2.0, -0.5))
    for a in plan.finger_angles(p):
        body = body.cut(_rot(relief, a))
    d, k = p.collar.lug_depth, p.collar.flank_run_factor
    base, tip = plan.lug_base(p), p.collar.lug_tip
    e = 0.3
    profile = [(r_b + e, -base / 2.0 - e * k), (r_b - d, -tip / 2.0), (r_b - d, tip / 2.0), (r_b + e, base / 2.0 + e * k)]
    pitch = plan.helix_pitch(p)
    half = p.collar.lug_arc / 2.0
    lugs = [_helix_arc(profile, r_b, pitch, p.collar.lug_arc, lock - half, lug_height_in_collar(p) - half * pitch / 360.0) for lock in plan.lug_angles(p)]
    body = body.fuse(lugs)
    if p.wheels.labyrinth > 0:
        body = body.cut(labyrinth_groove(p, 0.0))                          # the V groove that takes the ridge of the top ring
    body = body.cut(_teeth_wedges(p, h, h - plan.tooth_depth(p, plan.teeth_r_out(p)) - 0.5, h + 0.5))
    return body.removeSplitter().copy()
