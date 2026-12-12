# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""report.py -- the dimensions of the design in one table, each one marked configured (read from the parameter file) or derived (computed by plan.py).

Pure Python, no FreeCAD: `tools/build.py` writes it with the build (Dimensions.md and dimensions.json), `tools/report_dimensions.py` writes it alone.
A row is (group, name, value, unit, kind, source): kind is "configured" or "derived"; source is the parameter (with its tag [stated] ...) or the formula.
"""
import math
import re

import plan

TAG = re.compile(r"^\s*([A-Za-z_]\w*)\s*=.*?#\s*\[(stated|measured|assumed|kept|TBC)\]")
SECTION = re.compile(r"^\s*\[([\w.]+)\]")


def tags(path):
    """{'section.key': 'stated' | 'measured' | ...}: the provenance tag written in the comment of each parameter of the file."""
    found, section = {}, ""
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            s = SECTION.match(line)
            if s:
                section = s.group(1)
                continue
            t = TAG.match(line)
            if t:
                found["%s.%s" % (section, t.group(1))] = t.group(2)
    return found


def dimensions(p, tag_of=None):
    """The rows of the report for the parameters `p`. `tag_of`: the result of tags() for the file, to show the provenance of the configured values."""
    tag_of = tag_of or {}
    rows = []

    def conf(group, name, key, unit="mm"):
        section, leaf = key.split(".")
        tag = tag_of.get(key)
        rows.append((group, name, getattr(getattr(p, section), leaf), unit, "configured", key + (" [%s]" % tag if tag else "")))

    def der(group, name, value, source, unit="mm"):
        rows.append((group, name, value, unit, "derived", source))

    s = plan.radial_stack(p)
    n = plan.positions(p)
    G = "Overall"
    der(G, "Total height, assembled (to the top of the handle)", plan.base_height(p) + plan.guide_height(p) + p.wheels.gap + p.ends.wall, "base + guide + gap + handle plate")
    der(G, "Height of the guide with its base (plan total height)", plan.total_height(p), "base + park + rings + collar")
    der(G, "Total diameter (ends: base and handle)", 2.0 * plan.ends_radius(p), "outer diameter + core.plate_extra")
    der(G, "Outer diameter of the rings", plan.outer_diameter(p), "cavity + 2 x (container wall + clearances + guide wall + code ring wall + ring wall)")
    conf(G, "Number of rings", "wheels.count", "")
    der(G, "Number of positions (symbols)", n, "len(wheels.symbols)", "")
    der(G, "Combinations", plan.combinations(p), "positions ^ rings", "")

    G = "Inner space (cavity)"
    conf(G, "Inner diameter", "wheels.cavity_diameter")
    der(G, "Inner height", plan.container_length(p) - p.ends.wall, "container length - handle floor")
    der(G, "Inner volume (cylinder)", math.pi * s["cavity_r"] ** 2 * (plan.container_length(p) - p.ends.wall) / 1000.0, "pi r^2 h", "cm3")

    G = "Parts: heights"
    der(G, "Base of the guide", plan.base_height(p), "ends.wall + ends.depth")
    conf(G, "Base floor", "ends.wall")
    conf(G, "Base recess depth", "ends.depth")
    der(G, "Guide tube above its plate", plan.guide_height(p), "park + rings + collar")
    der(G, "Container (with its handle)", plan.container_length(p), "guide + recess + floor")
    der(G, "Handle with its rim", plan.handle_height(p), "ends.wall + rim")

    G = "Rings"
    conf(G, "Ring width (axial)", "wheels.width")
    conf(G, "Gap between rings", "wheels.gap")
    der(G, "Ring pitch", p.wheels.width + p.wheels.gap, "width + gap")
    der(G, "Height of the stack of rings", plan.stack_length(p), "count x width + (count - 1) x gap")
    der(G, "Code ring width (axial)", plan.code_ring_width(p), "width - lip")
    conf(G, "Symbol ring wall", "wheels.wall")
    conf(G, "Code ring wall", "wheels.code_ring_wall")
    conf(G, "Floor (lip) of the symbol ring", "wheels.lip_thickness")
    conf(G, "Labyrinth ridge", "wheels.labyrinth")

    G = "Radial stack (diameters)"
    for name, key in (("Container, inner (cavity)", "cavity_r"), ("Container, outer", "container_outer_r"), ("Guide tube, inner", "guide_inner_r"),
                      ("Guide tube, outer", "guide_outer_r"), ("Code ring, bore", "code_ring_inner_r"), ("Symbol ring, bore (circumradius of the polygon x 2)", "symbol_ring_inner_r"),
                      ("Symbol ring, outer", "ring_outer_r")):
        der(G, name, 2.0 * s[key], "radial_stack: " + key)
    der(G, "Collar", 2.0 * plan.collar_radius(p), "plan.collar_radius")
    conf(G, "Container wall", "container.wall")
    conf(G, "Guide tube wall", "core.wall")
    conf(G, "Rotation clearance (rings)", "mechanism.rotation_clearance")
    conf(G, "Slide clearance (container)", "mechanism.slide_clearance")

    G = "Symbols"
    conf(G, "Symbol size, share of the room on the face (limiting direction)", "symbols.fill", "")
    conf(G, "Aspect (width / height)", "symbols.aspect", "")
    der(G, "Symbol height (ink)", plan.symbol_height(p), "fill x the largest height the face allows (plan.symbol_height)")
    der(G, "Symbol width", plan.symbol_height(p) * p.symbols.aspect, "height x aspect")
    conf(G, "Orientation", "symbols.orientation", "")
    conf(G, "Stroke width (V groove opening)", "symbols.stroke_width")
    der(G, "Stroke depth (45 degrees)", p.symbols.stroke_width / 2.0, "stroke_width / 2")
    conf(G, "Margin between symbols", "symbols.margin")
    need, have = plan.symbol_fit(p)
    der(G, "Room along the circumference: needed", need, "extent + margin")
    der(G, "Room along the circumference: available", have, "side of the flat (polygon) or arc pitch (round)")
    der(G, "Share of the circumferential room used", 100.0 * need / have, "needed / available", "%")
    need, have = plan.symbol_axial_fit(p)
    der(G, "Room along the axis: needed", need, "extent + 2 x margin")
    der(G, "Room along the axis: available", have, "wheels.width")
    der(G, "Share of the axial room used", 100.0 * need / have, "needed / available", "%")

    G = "Faces (polygon)" if plan.surface(p) == "polygon" else "Faces (round)"
    conf(G, "Surface", "symbols.surface", "")
    if plan.surface(p) == "polygon":
        der(G, "Number of faces", plan.polygon_sides(p), "one per symbol", "")
        der(G, "Side of a face", plan.polygon_side_length(p), "2 R sin(pi / n), R = symbol ring bore", "mm")
        der(G, "Side of a flat of the symbol ring (outside)", 2.0 * plan.ring_outer_polygon_r(p) * math.sin(math.pi / n), "2 R sin(pi / n), R = ends radius")
        der(G, "Distance of a flat from the axis", plan.ring_flat_r(p), "R cos(pi / n)")
        der(G, "Sagitta (corner to middle of a side) of the code ring", plan.polygon_sagitta(p), "R (1 - cos(pi / n))")
    else:
        der(G, "Arc pitch of one position", plan.arc_pitch(p), "2 pi r / n")
    der(G, "Angle between two positions", plan.pitch_angle(p), "360 / n", "deg")

    G = "Mechanism and marks"
    conf(G, "Groove depth in the code ring (notch depth)", "mechanism.notch_depth")
    conf(G, "Rail width", "mechanism.rail_width")
    conf(G, "Finger tip", "mechanism.finger_tip")
    conf(G, "Notch clearance", "mechanism.notch_clearance")
    conf(G, "Line width between symbols", "symbols.line_width")
    conf(G, "Arrow margin", "marks.arrow_margin")
    a, b = plan.arrow_span(p)
    der(G, "Arrow length", b - a, "base height - 2 x margin")
    conf(G, "Dimple width", "marks.dimple_width")
    der(G, "Dimple depth", plan.dimple_depth(p), "width / 2")
    conf(G, "Collar height", "collar.height")
    return rows


def _fmt(v):
    return ("%.2f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def markdown(rows, title="Dimensions"):
    """The table as Markdown, one block per group."""
    out = ["# %s" % title, "", "Generated with the build. **configured** = read from the parameter file (with its tag); **derived** = computed from the configured ones. Millimetres unless stated.", ""]
    group = None
    for g, name, value, unit, kind, source in rows:
        if g != group:
            out += ["", "## %s" % g, "", "| Dimension | Value | Kind | Source |", "|---|---:|---|---|"]
            group = g
        out.append("| %s | %s | %s | %s |" % (name, (_fmt(value) + " " + unit).strip(), kind, source))
    return "\n".join(out) + "\n"


def as_json(rows):
    return [dict(zip(("group", "name", "value", "unit", "kind", "source"), r)) for r in rows]
