# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""plan.py -- the decisions of the design that need no FreeCAD (REQ-Cryptex-F-Build-0003).

Everything here is pure Python on the parameters (a `cadlib.params` object or any object with the same attributes), so it is tested in a
fraction of a second. FreeCAD only builds and measures (later). Dimensions in mm, angles in degrees.
"""
import itertools
import math
import re

import stroke_font
import random


class PlanError(Exception):
    """A parameter combination that cannot be built; the message says which and why."""


# ---- the symbol set and the code ------------------------------------------------------------------------------------------------
def positions(p):
    n = len(p.wheels.symbols)
    if n < 2:
        raise PlanError("wheels.symbols must hold at least 2 symbols, got %r" % p.wheels.symbols)
    if len(set(p.wheels.symbols)) != n:
        raise PlanError("wheels.symbols repeats a symbol: %r" % p.wheels.symbols)
    return n


def pitch_angle(p):
    return 360.0 / positions(p)


def combinations(p):
    return positions(p) ** p.wheels.count


def reading_from_handle(p):
    """True if `code.value` starts at the ring nearest the handle: the code is written as it is read with the symbols upright, left to right or top to bottom.
    Symbols turned counterclockwise are upright with the base on the left; the others (turned clockwise: base on the right; not turned: base at the bottom) start at the handle."""
    return symbol_turned(p) != "counterclockwise"


def code_indices(p):
    """Index in the symbol set of the symbol of each ring, ring 0 (nearest the base) first; `code.value` is in reading order (reading_from_handle).
    An error if the code does not fit the rings."""
    code, symbols = p.code.value, p.wheels.symbols
    if len(code) != p.wheels.count:
        raise PlanError("code.value has %d symbols for %d rings" % (len(code), p.wheels.count))
    bad = [c for c in code if c not in symbols]
    if bad:
        raise PlanError("code.value uses %r, not in wheels.symbols" % "".join(bad))
    found = [symbols.index(c) for c in code]
    return found[::-1] if reading_from_handle(p) else found


def opens(p, shown):
    """True if and only if the symbols shown on the rings (a string, one per ring, in reading order: see reading_from_handle) are the code (REQ-Cryptex-F-Function-0001)."""
    return len(shown) == p.wheels.count and all(a == b for a, b in zip(shown, p.code.value))


def serration_offsets(p):
    """The offsets (in teeth) at which a code ring can be indexed in its symbol ring: one per position, all distinct, 0 .. n-1.
    Re-indexing by k teeth changes the symbol that opens by k positions (REQ-Cryptex-F-Function-0003)."""
    return list(range(positions(p)))


def symbol_that_opens(p, wheel, offset):
    """The symbol a ring must show to open when its code ring is indexed by `offset` teeth (the code of the wheel moves with the offset)."""
    n = positions(p)
    return p.wheels.symbols[(code_indices(p)[wheel] + offset) % n]


# ---- radial stack and cavity (all derived) --------------------------------------------------------------------------------------
def radial_stack(p):
    """From the outside in: symbol ring, code ring, guide tube (slotted), container. All radii and depths are derived."""
    m, w = p.mechanism, p.wheels
    cavity_r = w.cavity_diameter / 2.0                          # the cavity (inner diameter) and the thicknesses are the inputs: from the cavity outwards ...
    container_out = cavity_r + p.container.wall
    guide_in = container_out + m.slide_clearance
    guide_out = guide_in + p.core.wall
    r_code_in = guide_out + m.rotation_clearance                # ... the ring bore sits on the guide tube with this clearance
    code_wall = w.code_ring_wall                                # ... then the code ring, the symbol ring, and so the outer diameter is derived (plan.outer_diameter), not entered
    r_symbol_in = r_code_in + code_wall
    r_out = outer_diameter(p) / 2.0                             # = r_symbol_in + the wall of the symbol ring
    tip = r_code_in + m.notch_depth - m.notch_clearance         # radius of the tip of the rail, inside the notch
    return {"ring_outer_r": r_out, "symbol_ring_inner_r": r_symbol_in, "code_ring_inner_r": r_code_in, "guide_outer_r": guide_out,
            "guide_inner_r": guide_in, "container_outer_r": container_out, "cavity_r": cavity_r, "cavity_diameter": 2.0 * cavity_r,
            "notch_depth": m.notch_depth, "code_ring_wall": code_wall, "code_wall_left": code_wall - m.notch_depth, "rail_tip_r": tip,
            "rail_height": tip - container_out, "slot_width": m.rail_width + 2.0 * m.notch_clearance, "groove_wall_left": p.core.wall - p.collar.lug_depth,
            "collar_bore_r": guide_out + p.collar.lug_clearance, "relief_r": tip + m.notch_clearance, "relief_width": m.rail_width + 2.0 * m.notch_clearance,
            "collar_wall": collar_radius(p) - (tip + m.notch_clearance)}


def surface(p):
    if p.symbols.surface not in ("round", "polygon"):
        raise PlanError("symbols.surface must be round or polygon, got %r" % p.symbols.surface)
    return p.symbols.surface


def outer_diameter(p):
    """Outer diameter of the rings: a consequence of the cavity diameter, the walls and the clearances."""
    m, w = p.mechanism, p.wheels
    return 2.0 * (w.cavity_diameter / 2.0 + p.container.wall + m.slide_clearance + p.core.wall + m.rotation_clearance + w.code_ring_wall + w.wall)


def ends_radius(p):
    """Radius of the end pieces (base of the guide, handle): the circle the symbol rings are drawn in when they are polygons."""
    return (outer_diameter(p) + p.core.plate_extra) / 2.0


def ring_outer_polygon_r(p):
    """Circumradius of the symbol ring when its symbols stand on a polygon: the circle of the ends."""
    return ends_radius(p)


def ring_flat_r(p):
    """Distance from the axis of a flat of the polygonal symbol ring (the symbols are engraved there)."""
    return ring_outer_polygon_r(p) * math.cos(math.pi / positions(p))


def symbol_surface_r(p):
    """Radius at which the symbols are engraved: the cylinder of the ring, or the flats of the polygon."""
    return ring_flat_r(p) if surface(p) == "polygon" else outer_diameter(p) / 2.0


def collar_radius(p):
    """Radius of the collar: as wide as the round rings, or, with polygonal rings, what is left under the rim of the handle (rim wall `skirt_wall`, clearance `skirt_clearance`)."""
    if surface(p) == "round":
        return outer_diameter(p) / 2.0
    return ends_radius(p) - p.container.skirt_clearance - p.container.skirt_wall


def ring_limit_r(p):
    """Outermost radius the labyrinth may use: the wall of the symbol ring at its flats, or the collar above it, whichever is smaller."""
    if surface(p) == "round":
        return outer_diameter(p) / 2.0
    return min(ring_flat_r(p), collar_radius(p))


def code_wall_at_flat(p):
    """Wall left by a notch of the code ring where it is centred on a flat of the polygon (the notch is on the side of its symbol): the inradius of the
    polygon less the bottom of the notch."""
    s = radial_stack(p)
    return polygon_radius(p) * math.cos(math.pi / positions(p)) - (s["code_ring_inner_r"] + s["notch_depth"])


def notch_width(p):
    return p.mechanism.rail_width + 2.0 * p.mechanism.notch_clearance


def stack_length(p):
    w = p.wheels
    return w.count * w.width + (w.count - 1) * w.gap


def rail_base_length(p):
    """Axial length of the rail at the container wall: its flat tip (`rail_length`) plus two 45-degree end slopes, each as long as the rail is high
    (a rail with a flat underside would print as an overhang)."""
    return p.mechanism.rail_length + 2.0 * radial_stack(p)["rail_height"]


def park_length(p):
    """Axial room between the end plate and the first ring (the fingers sit in their rings when closed: nothing is parked any more)."""
    return p.wheels.gap


def finger_height(p, index):
    """Height (from the top of the end plate) of the centre of the finger of ring `index`: the middle of its code ring, where its groove is."""
    return ring_z0(p, index) + p.wheels.lip_thickness + code_ring_width(p) / 2.0


def finger_offset(p, index):
    """Distance of that finger from the free end of the container, which stands `gap` above the floor of the recess (`ends.depth` under the top of the base) when the container is closed."""
    return finger_height(p, index) + p.ends.depth - p.wheels.gap


def finger_half_base(p):
    """Half width (axial) of the triangular tooth of a finger where it leaves the bar: 45-degree flanks from the tip down to the outer surface of the guide."""
    return p.mechanism.finger_tip / 2.0 + radial_stack(p)["rail_tip_r"] - radial_stack(p)["guide_outer_r"]


def groove_half_width(p, radius):
    """Half width (axial) at `radius` of the circular groove of a code ring: the finger flank moved out by the clearance and the tip clearance (a little shallower than 45 degrees, see `groove_run_factor`)."""
    s = radial_stack(p)
    apex = s["code_ring_inner_r"] + p.mechanism.notch_depth
    return p.mechanism.finger_tip / 2.0 + p.mechanism.notch_clearance + (apex - radius) * p.mechanism.groove_run_factor


def base_height(p):
    """Height of the base of the guide (a recess of `ends.depth` over a floor of `ends.wall`), and of the handle with its rim: both ends look the same from outside."""
    return p.ends.wall + p.ends.depth


def handle_height(p):
    """Height of the handle with its rim (the rim covers the collar)."""
    return p.ends.wall + skirt_length(p)


def guide_height(p):
    """Height of the guide tube above its end plate: the park of the rail, the rings, and the collar."""
    return park_length(p) + stack_length(p) + p.collar.height


def container_length(p):
    """Handle plus a tube as long as the guide tube and the recess of the base: turned over and inserted, its free end is `gap` above the floor of the recess and its handle `gap` above the tube."""
    return guide_height(p) + p.ends.depth + p.ends.wall


def ring_z0(p, index):
    """Height (from the top of the end plate) of the bottom of ring `index` (0 = nearest the plate)."""
    return park_length(p) + index * (p.wheels.width + p.wheels.gap)


def code_ring_width(p):
    """The code ring is as thick as the symbol ring minus the floor (lip) that keeps it in the symbol ring."""
    return p.wheels.width - p.wheels.lip_thickness


def lip_hole_radius(p):
    """Radius of the hole of the floor of the symbol ring: clear of the rail tip."""
    return radial_stack(p)["rail_tip_r"] + p.wheels.lip_clearance


def lip_ledge(p):
    """Radial width of what is left of the floor between its hole and the flat of the polygonal bore (the code ring rests on it)."""
    n = positions(p)
    flat = polygon_radius(p) * math.cos(math.pi / n)
    return flat - lip_hole_radius(p)


def helix_pitch(p):
    """Axial advance per turn of the helix the grooves follow (`rise` over `turn` degrees)."""
    return p.collar.rise * 360.0 / p.collar.turn


def flank_run(p, depth=None):
    """Axial run of a flank for a radial `depth` (default the lug depth): 45 degrees needs run = depth, but the rise tilts the flank by atan(pitch / circumference)
    (about 2 degrees) towards the horizontal, so the flank is made `flank_run_factor` longer to stay within the overhang limit."""
    return (p.collar.lug_depth if depth is None else depth) * p.collar.flank_run_factor


def lug_base(p):
    """Width (axial) of a lug where it leaves the collar bore."""
    return p.collar.lug_tip + 2.0 * flank_run(p)


def groove_bottom(p):
    """Width of the flat bottom of a groove, so that the locked lug can move `lug_axial_play` along the axis on each side. The groove is `lug_clearance` deeper than the
    lug: at one same radius a 45-degree-like flank of the groove is already `lug_clearance x flank_run_factor` further out than the flank of the lug, so that much
    is taken off the width (it was added until 2026-12-12: 1.02 mm of play per side, measured on the print)."""
    return p.collar.lug_tip + 2.0 * (p.collar.lug_axial_play - p.collar.lug_clearance * p.collar.flank_run_factor)


def groove_surface(p):
    """Width (axial) of a groove at the surface of the tube."""
    return groove_bottom(p) + 2.0 * flank_run(p)


def symbol_bore_corner_r(p):
    """Radius of the corners of the polygonal bore of the symbol ring (the thinnest place of its wall)."""
    return polygon_offset_radius(polygon_radius(p), polygon_sides(p), p.mechanism.polygon_clearance)


def labyrinth_radius(p):
    """Radius of the crest of the V ridge of the labyrinth: the middle of the wall of the symbol ring, measured from the corners of its bore."""
    if surface(p) == "round":
        return (symbol_bore_corner_r(p) + radial_stack(p)["ring_outer_r"]) / 2.0
    return symbol_bore_corner_r(p) + p.wheels.labyrinth + 0.2          # polygonal rings: the ridge stands just clear of the corners of the bore, well under the collar


def labyrinth_ridge_half(p):
    """Half width at the base of the ridge: 45-degree flanks as high as the ridge."""
    return p.wheels.labyrinth


def labyrinth_groove_half(p, height=None):
    """Half width (radial) at the surface of the V groove that takes the ridge of the ring below. Its flanks are `groove_run_factor` steeper than 45 degrees (the
    run is the depth divided by the factor), so that they stay under 45 degrees from the vertical on the mesh. `height` is the depth of the groove (default: the
    height of the ridge, so the apex of the groove stands `gap` above the apex of the ridge, the vertical clearance)."""
    return (p.wheels.labyrinth if height is None else height) / p.mechanism.groove_run_factor


def tooth_half_pitch(p):
    """Half the angular pitch of the teeth, in degrees."""
    return 180.0 / p.collar.teeth


def teeth_r_in(p):
    """Inner radius of the sharks' teeth: `teeth_margin` outside the relief of the collar."""
    return radial_stack(p)["relief_r"] + p.collar.teeth_margin


def teeth_r_out(p):
    """Outer radius of the teeth: `teeth_margin` inside the outer radius of the collar."""
    return collar_radius(p) - p.collar.teeth_margin


def code_mark_r(p):
    """Radius of the dimple that marks the first gate on the top of a code ring: halfway between the bottom of the gates and the flats of the polygon."""
    s = radial_stack(p)
    return (s["code_ring_inner_r"] + s["notch_depth"] + polygon_radius(p) * math.cos(math.pi / positions(p))) / 2.0


def arrow_span(p):
    """Axial extent (from the free face of the base, or of the handle) of the reference arrow, head included: `arrow_margin` from the free face and from the shoulder at the other end
    (the base and the handle are the same height). The length is derived, not entered."""
    h = base_height(p)
    return p.marks.arrow_margin, h - p.marks.arrow_margin


def dimple_depth(p):
    """Depth of the dimple of the code rings: a 45-degree cone, so half of its width."""
    return p.marks.dimple_width / 2.0


def tooth_depth(p, radius):
    """Depth of a valley at `radius`. The flanks are planes through the point on the axis at the top of the collar: they contain the radial line of a crest and
    the radial line of the valley floor, so the floor deepens in proportion to the radius: depth = r x sin(half pitch) x tan(flank)."""
    return radius * math.sin(math.radians(tooth_half_pitch(p))) * math.tan(math.radians(p.collar.tooth_flank))


def skirt_radii(p):
    """(inner, outer) radius of the rim of the handle that covers the collar: `skirt_clearance` off the collar, out to the handle's edge."""
    return collar_radius(p) + p.container.skirt_clearance, (outer_diameter(p) + p.container.handle_extra) / 2.0


def collar_finger_length(p):
    """Axial length of the rectangular fingers of the container at the level of the collar, from the underside of the handle: the collar less the gap (the whole layer
    that the closed container leaves above the collar), so the finger stops one gap short of the far face of the collar."""
    return p.collar.height - p.wheels.gap


def collar_finger_play(p):
    """(clearance on each side in mm, play in degrees of the collar turning off its locked angle) of a rectangular finger of the container in a relief of the collar."""
    s = radial_stack(p)
    side = (s["relief_width"] - p.mechanism.rail_width) / 2.0
    return side, math.degrees(2.0 * side / s["guide_outer_r"])


def skirt_length(p):
    """Axial length of the rim under the handle: the whole collar, and the gap between the handle and the collar when closed."""
    return p.collar.height


def teeth_engagement(p):
    """How far the teeth of the handle go into those of the collar when the container is closed, at the inner radius (the shallowest)."""
    return tooth_depth(p, teeth_r_in(p)) - p.wheels.gap


def finger_strips(p):
    """The strips of wall between two neighbouring finger slots of the guide: (start angle, width) in degrees, in the order of the angle, cyclic."""
    angles = sorted(a % 360.0 for a in finger_angles(p))
    return [(a, (angles[(i + 1) % len(angles)] - a) % 360.0 or 360.0) for i, a in enumerate(angles)]


def lug_angles(p):
    """Centres of the lugs, in degrees, in the locked position (collar angle 0 = the first finger): the middle of each of the `lugs` widest strips of wall between the
    finger slots (derived, never entered: the lugs are not evenly spaced, so the collar closes in one orientation only). The entry of a groove is `turn` degrees
    after it (tightening turns clockwise seen from above, the angle decreases). Fewer strips than lugs: the lugs that do not fit are dropped, and the check of the bayonet fails."""
    widest = sorted(finger_strips(p), key=lambda s: (-s[1], s[0]))[:p.collar.lugs]
    return sorted((start + width / 2.0) % 360.0 for start, width in widest)


def groove_extent(p, radius=None):
    """(angle taken by one groove with its entry slot, smallest angle between two lugs): the first must stay under the second less the minimum wall."""
    r = radial_stack(p)["guide_outer_r"] if radius is None else radius
    c_ang = math.degrees(p.collar.lug_clearance / r)
    extent = p.collar.turn + p.collar.entry_arc / 2.0 + p.collar.lug_arc / 2.0 + c_ang
    wall = math.degrees(p.checks.min_wall / r)
    lugs = lug_angles(p)
    room = min(((lugs[(i + 1) % len(lugs)] - a) % 360.0 or 360.0) for i, a in enumerate(lugs)) if len(lugs) > 1 else 360.0
    if len(lugs) < p.collar.lugs:
        room = 0.0
    return extent + wall, room


def total_height(p):
    return base_height(p) + park_length(p) + stack_length(p) + p.collar.height


def arc_pitch(p, radius=None):
    """Arc length of one position at `radius` (default: the outside of a ring)."""
    r = outer_diameter(p) / 2.0 if radius is None else radius
    return 2.0 * math.pi * r / positions(p)


ORIENTATIONS = ("vertical_clockwise", "vertical_counterclockwise", "horizontal_clockwise", "horizontal_counterclockwise")


def symbol_orientation(p):
    o = p.symbols.orientation
    if o not in ORIENTATIONS:
        raise PlanError("symbols.orientation must be one of %s, got %r" % (list(ORIENTATIONS), o))
    return o


def symbol_turned(p):
    """None for upright digits (vertical_*), "clockwise" or "counterclockwise" for digits turned a quarter turn (horizontal_*)."""
    o = symbol_orientation(p)
    return None if o.startswith("vertical") else o.split("_", 1)[1]


def symbol_direction(p):
    """+1 when the symbols follow each other towards the right of a viewer outside the ring (increasing angle seen from the outside), -1 for the other way."""
    return 1 if symbol_orientation(p).endswith("_clockwise") else -1


def symbol_rooms(p):
    """(along the circumference, along the axis): the room one symbol may use, in mm: the side of a flat (polygon) or the arc pitch (round) less the margin, and the ring width less a margin on each side."""
    have = 2.0 * ring_outer_polygon_r(p) * math.sin(math.pi / positions(p)) if surface(p) == "polygon" else arc_pitch(p)
    return have - p.symbols.margin, p.wheels.width - 2.0 * p.symbols.margin


def symbol_height(p):
    """Height of a symbol (ink), a share `symbols.fill` of the largest the room allows: the room along the circumference and along the axis, one of them for the height and the other for
    the width (height x aspect), according to the orientation. Derived, not entered."""
    if not p.symbols.fill > 0:
        raise PlanError("symbols.fill must be > 0, got %r" % p.symbols.fill)
    circ, axial = symbol_rooms(p)
    if symbol_turned(p) is None:                                  # upright: the height runs along the axis, the width along the circumference
        biggest = min(axial, circ / p.symbols.aspect)
    else:                                                         # turned: the height runs along the circumference
        biggest = min(circ, axial / p.symbols.aspect)
    return p.symbols.fill * biggest


def symbol_extent(p):
    """(along the circumference, along the axis) of one symbol in mm: its width and height, exchanged when it is turned a quarter turn."""
    h = symbol_height(p)
    w = h * p.symbols.aspect
    return (w, h) if symbol_turned(p) is None else (h, w)


def symbol_fit(p):
    """(needed, available) length for one symbol: its extent along the circumference plus the margin, against the arc pitch (round) or the width of a flat (polygon)."""
    have = 2.0 * ring_outer_polygon_r(p) * math.sin(math.pi / positions(p)) if surface(p) == "polygon" else arc_pitch(p)
    return symbol_extent(p)[0] + p.symbols.margin, have


def symbol_axial_fit(p):
    """(needed, available) height along the axis for one symbol: its extent along the axis plus a margin on each side, against the ring width."""
    return symbol_extent(p)[1] + 2.0 * p.symbols.margin, p.wheels.width


def polygon_sides(p):
    """One side per symbol: a step of the code ring in the symbol ring is one symbol, so the codes stay aligned."""
    return positions(p)


def polygon_radius(p):
    """Circumradius of the polygon of the code ring: the inner radius of the symbol ring."""
    return radial_stack(p)["symbol_ring_inner_r"]


def polygon_sagitta(p, sides=None):
    """Radial difference between a corner and the middle of a side: what keeps the two rings from slipping."""
    n = polygon_sides(p) if sides is None else sides
    return polygon_radius(p) * (1.0 - math.cos(math.pi / n))


def polygon_side_length(p):
    return 2.0 * polygon_radius(p) * math.sin(math.pi / polygon_sides(p))


def polygon_locks(p):
    """True if the polygon has at least 3 sides and a sagitta of `polygon_min_sagitta_factor` times the clearance."""
    return polygon_sides(p) >= 3 and polygon_sagitta(p) >= p.mechanism.polygon_min_sagitta_factor * p.mechanism.polygon_clearance - 1e-9


def interface_mode(p):
    """The resolved interface: "polygon" or "teeth" (`mechanism.interface`: "auto" chooses the polygon when it locks, teeth otherwise)."""
    setting = p.mechanism.interface
    if setting in ("polygon", "teeth"):
        return setting
    if setting != "auto":
        raise PlanError("mechanism.interface must be polygon, teeth or auto, got %r" % setting)
    return "polygon" if polygon_locks(p) else "teeth"


def polygon_points(circumradius, sides):
    """The corners of a regular polygon, a side centred on the angle 0 (the same convention for both rings, so they mate at 0)."""
    return [(circumradius * math.cos(2.0 * math.pi * (i + 0.5) / sides), circumradius * math.sin(2.0 * math.pi * (i + 0.5) / sides)) for i in range(sides)]


def polygon_offset_radius(circumradius, sides, clearance):
    """Circumradius of the polygon whose sides are `clearance` away from those of the polygon of `circumradius` (the bore of the symbol ring)."""
    return circumradius + clearance / math.cos(math.pi / sides)


def serration_fit(p):
    """(needed, available): 45-degree teeth of height h have a pitch of at least 2h at the serration radius (REQ-Cryptex-F-Fabrication-0001)."""
    return 2.0 * p.mechanism.serration_height, arc_pitch(p, radial_stack(p)["symbol_ring_inner_r"])



def engraved_opening(p):
    """Width at the surface of a V groove with 45-degree flanks and the depth of the engraving (REQ-Cryptex-F-Fabrication-0002)."""
    return 2.0 * p.details.text.depth * math.tan(math.radians(45.0))


def symbol_angle(p, index):
    """Angle (degrees) at which the symbol of position `index` is centred: on the centre of its side of the polygon, from `symbols.start_angle`, following each other in the direction of `symbols.orientation`."""
    return p.symbols.start_angle + symbol_direction(p) * index * pitch_angle(p)


def line_angles(p):
    """Angles (degrees) of the lines between two symbols: halfway between the centres of two neighbouring symbols. The same angles on the rim of the guide plate: a ring is in line with the guide when its lines continue those of the plate."""
    return [symbol_angle(p, 0) + symbol_direction(p) * (k + 0.5) * pitch_angle(p) for k in range(positions(p))]


def glyph_stem(size, stem_ratio):
    """Stem of a glyph of this height: the thinnest stroke that matters for the nozzle and for the depth of a 45-degree groove."""
    return size * stem_ratio


def engraving_depth_limit(stem):
    """Deepest a 45-degree V groove can go in a stroke of this width: the two flanks meet at half the stem."""
    return stem / 2.0


def engraving_steps(depth, step_max):
    """Number of radial steps that stand for the 45-degree flank of a groove of this depth, each at most `step_max` deep."""
    if depth <= 0 or step_max <= 0:
        raise PlanError("engraving_steps needs a depth and a step above 0, got %r and %r" % (depth, step_max))
    return max(1, math.ceil(depth / step_max - 1e-9))


def finger_pattern(p):
    """Positions of the fingers (and so of the gates, shifted by the code): distinct, 1 to positions // 2 of them, not periodic (no turn other than 0 maps the set onto itself)."""
    n, pat = positions(p), list(p.mechanism.finger_pattern)
    if not 1 <= len(pat) <= n // 2:
        raise PlanError("mechanism.finger_pattern needs 1 to %d positions, got %d" % (n // 2, len(pat)))
    if len(set(pat)) != len(pat) or any(not 0 <= v < n for v in pat):
        raise PlanError("mechanism.finger_pattern must hold distinct positions from 0 to %d, got %r" % (n - 1, pat))
    return pat


def pattern_overlaps(p):
    """For each turn s = 1 .. positions-1, how many fingers face a gate if a ring is turned s positions off: the lock opens only if no turn but 0 gives all of them."""
    n, pat = positions(p), finger_pattern(p)
    return [len({(v + s) % n for v in pat} & set(pat)) for s in range(1, n)]


def finger_angles(p):
    """Angles of the fingers (and of the slots of the guide, the reliefs of the collar): the symbol angles of the pattern positions."""
    return [symbol_angle(p, v) for v in finger_pattern(p)]


def notch_positions(p, index):
    """Positions of the gates of ring `index`, in the frame of the ring: the pattern shifted by the symbol of its code."""
    n = positions(p)
    return [(code_indices(p)[index] + v) % n for v in finger_pattern(p)]


def reading_angle(p):
    """Angle of the reading position: where the symbols to align stand, and where the arrows of the guide and of the container point."""
    return symbol_angle(p, 0)


def code_mark_angle(p, index):
    """Angle (in the frame of the ring) of the dimple on the top of code ring `index`: over its first gate, the one of the symbol of its code."""
    return symbol_angle(p, notch_positions(p, index)[0])


def open_turn(p, index):
    """Degrees ring `index` is turned from its zero so that its gates face the fingers: the symbol of its code is then at the reading position (position 0)."""
    return symbol_angle(p, 0) - symbol_angle(p, code_indices(p)[index])


def lug_slot_margin(p):
    """Smallest angle (degrees) between a locked lug (with its clearance) and a slot of the guide: the lug must not stand where a finger passes."""
    r = radial_stack(p)["guide_outer_r"]
    half_slot = math.degrees(math.asin(min(1.0, radial_stack(p)["slot_width"] / 2.0 / r)))
    half_lug = p.collar.lug_arc / 2.0 + math.degrees(p.collar.lug_clearance / r)
    best = 360.0
    for lock in lug_angles(p):
        for a in finger_angles(p):
            d = abs((lock - a + 180.0) % 360.0 - 180.0)
            best = min(best, d - half_slot - half_lug)
    return best


def entry_slot_gap(p):
    """Thinnest wall (mm, at the outer radius of the guide tube) left between the entry slot of a groove (centred `turn` degrees after its lug, `entry_arc` wide) and a slot of a finger,
    or None if there is none (the two openings overlap, or are far apart): a thin wall is cut off the tube by the groove as a loose shard."""
    r = radial_stack(p)["guide_outer_r"]
    half_slot = math.degrees(math.asin(min(1.0, radial_stack(p)["slot_width"] / 2.0 / r)))
    gaps = []
    for lock in lug_angles(p):
        for a in finger_angles(p):
            d = abs((lock + p.collar.turn - a + 180.0) % 360.0 - 180.0)
            gap = d - half_slot - p.collar.entry_arc / 2.0
            if gap > 0:                                                  # an overlap leaves no wall at all
                gaps.append(math.radians(gap) * r)
    return min(gaps) if gaps else None


def section_corner_r(p, apothem):
    """Circumradius of the polygon (one side per symbol) of apothem `apothem` when `core.section` is polygon; the radius itself when round."""
    if p.core.section not in ("round", "polygon"):
        raise PlanError("core.section must be round or polygon, got %r" % p.core.section)
    return apothem / math.cos(math.pi / positions(p)) if p.core.section == "polygon" else apothem


def decoy_spacing(p):
    """How many positions apart two notches must be so that the wall between them keeps `checks.min_wall` (at the ring bore)."""
    need = notch_width(p) + p.checks.min_wall
    return max(1, math.ceil(need / arc_pitch(p, radial_stack(p)["code_ring_inner_r"])))


def decoy_capacity(p):
    """The most decoys a ring can hold besides its real notch."""
    return positions(p) // decoy_spacing(p) - len(finger_pattern(p))


def decoy_length_floor(p):
    """The shortest decoy that still holds its 45-degree end: the slope takes as much axial length as the notch is deep."""
    return p.mechanism.notch_depth


def blocked_fingers(p, decoys_rel):
    """For each turn of a ring by 1 .. positions-1 positions, how many fingers face solid wall when the ring has its gates and decoys at the pattern positions plus
    `decoys_rel` (decoys given relative to the gates, in the frame where the gates are the pattern). 0 means all the fingers could enter: the lock leaks."""
    n, pat = positions(p), finger_pattern(p)
    notches = set(pat) | set(decoys_rel)
    return [len({(v + s) % n for v in pat} - notches) for s in range(1, n)]


def decoy_sets(p, count):
    """The sets of `count` decoys (relative to the gates) that keep at least one finger on solid wall for every wrong turn, each decoy `decoy_spacing` positions from a gate
    and from the others, best first (fewest turns with a single finger blocked)."""
    n, sep = positions(p), decoy_spacing(p)
    pat = finger_pattern(p)
    free = [i for i in range(n) if all(min((i - g) % n, (g - i) % n) >= sep for g in pat)]
    out = []
    for combo in itertools.combinations(free, count):
        if any(min((a - b) % n, (b - a) % n) < sep for a, b in itertools.combinations(combo, 2)):
            continue
        blocked = blocked_fingers(p, combo)
        if min(blocked) >= 1:
            out.append((blocked.count(1), combo))
    out.sort()
    return out


def decoys(p):
    """Decoy notches of each ring: per ring a list of (position index, axial length in mm), short along the axis. Each ring gets its own set of decoys,
    chosen (seed) among the sets that never let all the fingers in (decoy_sets), the best ones first and different from ring to ring while there are enough.
    A ring that cannot hold them raises PlanError."""
    n = positions(p)
    if p.mechanism.decoy == "none":
        return [[] for _ in range(p.wheels.count)]
    if p.mechanism.decoy != "axial":
        raise PlanError("mechanism.decoy must be none or axial, got %r" % p.mechanism.decoy)
    count = p.mechanism.decoy_per_wheel
    if count > decoy_capacity(p):
        raise PlanError("a ring of %d positions holds %d decoys at most (a notch needs %d positions), %d asked" % (n, decoy_capacity(p), decoy_spacing(p), count))
    if count == 0:
        return [[] for _ in range(p.wheels.count)]
    sets = decoy_sets(p, count)
    if not sets:
        raise PlanError("no set of %d decoys keeps a finger blocked on every wrong turn for the pattern %r of %d positions" % (count, finger_pattern(p), n))
    rng = random.Random(p.mechanism.decoy_seed)
    best = sets[0][0]
    pool = [c for k, c in sets if k <= best + 1]
    pool += [c for k, c in sets if k > best + 1][: max(0, p.wheels.count - len(pool))]
    lo, hi = p.mechanism.decoy_min_length_fraction * code_ring_width(p), p.mechanism.decoy_max_length_fraction * code_ring_width(p)
    order = pool[:]
    rng.shuffle(order)
    out = []
    for index in range(p.wheels.count):
        rel = order[index % len(order)]
        code = code_indices(p)[index]
        out.append([((code + r) % n, round(rng.uniform(lo, hi), 2)) for r in rel])
    return out



# ---- the overhang rule (no supports) ---------------------------------------------------------------------------------------------
def overhang_angle(tri):
    """Angle from the vertical of a downward-facing triangle (a list of 3 (x, y, z)): 0 for a vertical wall, 90 for a horizontal ceiling,
    None if it does not face down. The print direction is +Z."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
    ux, uy, uz = bx - ax, by - ay, bz - az
    vx, vy, vz = cx - ax, cy - ay, cz - az
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    length = math.sqrt(nx * nx + ny * ny + nz * nz)
    if length == 0.0:
        return None
    nz /= length
    if nz >= 0.0:
        return None
    return math.degrees(math.asin(min(1.0, -nz)))


def overhang_violations(tris, max_angle=45.0, tolerance=0.5, bed_z=None):
    """The triangles steeper than `max_angle` (+ `tolerance` degrees) from the vertical, except those lying on the bed (z = bed_z, default the lowest z)."""
    if bed_z is None:
        bed_z = min(z for tri in tris for (_, _, z) in tri) if tris else 0.0
    bad = []
    for tri in tris:
        a = overhang_angle(tri)
        if a is None or a <= max_angle + tolerance:
            continue
        if all(abs(z - bed_z) < 1e-6 for (_, _, z) in tri):
            continue
        bad.append((a, tri))
    return bad


# ---- the maker mark and the version, engraved under the base of the guide ----
MARK_LETTER_GAP = 0.2                       # free space between two letters, over their height
MARK_SPACE = 0.3                            # width of a space, over the height
MARK_LINE_GAP = 0.4                         # free space between two lines, over the height
MARK_MARGIN = 2.0                           # mm kept free inside the rim of the base


def mark_lines(p, version):
    """The lines of the mark: `release.sign` and the maker name cut at its capitals ('ErnstTechnik' gives © ERNST, TECHNIK), then the version without its 'v'; capitals only
    (the stroke font has no others).
    `details.text.engrave_maker` and `engrave_version` switch each part off."""
    lines = []
    if p.details.text.engrave_maker:
        lines += [w.upper() for w in re.findall(r"[A-Z][a-z0-9]*|[a-z0-9]+", p.release.maker)]
        if lines and p.release.sign:
            lines[0] = "%s %s" % (p.release.sign, lines[0])
    if p.details.text.engrave_version and version:
        lines.append(version.strip().lstrip("vV"))
    return lines


def mark_layout(p, font, version):
    """Centre lines of every letter of the mark, in the frame of the reader (x to the right, y up, centred on the axis): (list of (character, lines), radius of the smallest
    circle round the axis that holds the ink). The reader looks at the underside of the base."""
    h, w = p.details.text.height, engraved_opening(p)
    words = mark_lines(p, version)
    pitch = h * (1.0 + MARK_LINE_GAP)
    out, reach = [], 0.0
    for row, word in enumerate(words):
        placed, x = [], 0.0
        for c in word:
            if c == " ":
                x += MARK_SPACE * h
                continue
            g = stroke_font.strokes(stroke_font.glyph(font, c), h, w)
            x0, _, x1, _ = stroke_font.ink_box(g, w)
            placed.append((c, g, x - x0))
            x += x1 - x0 + MARK_LETTER_GAP * h
        total, y = x - MARK_LETTER_GAP * h, (len(words) - 1) * pitch / 2.0 - row * pitch
        out += [(c, [[(u + dx - total / 2.0, v - h / 2.0 + y) for u, v in line] for line in g]) for c, g, dx in placed]
        reach = max(reach, math.hypot(total / 2.0, abs(y) + h / 2.0))
    return out, reach


def mark_point(p, x, y):
    """(x, y) of the reader of the underside (see `mark_layout`) as (x, y) of the part: seen from below (mirrored), the top of the letters towards the reference arrow."""
    a = math.radians(reading_angle(p) + 90.0)
    return x * math.cos(a) + y * math.sin(a), x * math.sin(a) - y * math.cos(a)

