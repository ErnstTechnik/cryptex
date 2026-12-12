# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""checks.py -- the checks of the design that need no FreeCAD (REQ-Cryptex-F-Build-0002).

usage: checks.py [-h] [--set SECTION.KEY=VALUE ...] [--json] [--root DIR]
Each check is PASS, WARN or FAIL; every one can fail (tools/mutate.py proves it). Exit status: the number of FAIL (0 = fine); 2 for a usage error.
Example:  model/checks.py --set wheels.count=6 --set wheels.symbols='"ABCDEFGHIJKLMNOPQRSTUVWXYZ"'
"""
import argparse
import json
import math
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path[:0] = [os.path.join(ROOT, "lib"), os.path.join(ROOT, "model")]
from cadlib import params as cparams   # noqa: E402
import plan                            # noqa: E402


def _result(status, name, detail):
    return {"status": status, "name": name, "detail": detail}


def _guard(name, fn):
    try:
        return fn()
    except (plan.PlanError, cparams.ParameterError) as exc:
        return _result("FAIL", name, str(exc))


def run(p, root=ROOT):
    out = []
    add = out.append

    def symbols_and_code():
        n = plan.positions(p)
        plan.code_indices(p)
        return _result("PASS", "Symbols are distinct and the code fits the rings", "%d positions, %d rings, %d combinations" % (n, p.wheels.count, plan.combinations(p)))
    add(_guard("Symbols are distinct and the code fits the rings", symbols_and_code))

    def count_range():
        ok = 3 <= p.wheels.count <= 8
        return _result("PASS" if ok else "FAIL", "Number of rings is between 3 and 8", "wheels.count = %d" % p.wheels.count)
    add(_guard("Number of rings is between 3 and 8", count_range))

    def fit():
        need, have = plan.symbol_fit(p)
        return _result("PASS" if need <= have else "FAIL", "Symbols fit the pitch", "a symbol needs %.2f mm of arc, the pitch gives %.2f mm" % (need, have))
    add(_guard("Symbols fit the pitch", fit))

    def axial_fit():
        need, have = plan.symbol_axial_fit(p)
        return _result("PASS" if need <= have + 1e-9 else "FAIL", "Symbols fit the ring width", "%s symbols: %.2f mm of height needed (with a margin on each side), the ring is %.2f mm wide" % (plan.symbol_orientation(p), need, have))
    add(_guard("Symbols fit the ring width", axial_fit))

    def interface():
        mode = plan.interface_mode(p)
        if p.mechanism.interface == "polygon" and not plan.polygon_locks(p):
            return _result("FAIL", "The code ring is keyed in the symbol ring", "polygon of %d sides: sagitta %.2f mm, needs %.2f mm (%g x the clearance %.2f); use teeth or auto" % (plan.polygon_sides(p), plan.polygon_sagitta(p), p.mechanism.polygon_min_sagitta_factor * p.mechanism.polygon_clearance, p.mechanism.polygon_min_sagitta_factor, p.mechanism.polygon_clearance))
        if mode == "polygon":
            return _result("PASS", "The code ring is keyed in the symbol ring", "polygon, %d sides (one per symbol), side %.1f mm, sagitta %.2f mm" % (plan.polygon_sides(p), plan.polygon_side_length(p), plan.polygon_sagitta(p)))
        need, have = plan.serration_fit(p)
        ok = need <= have + 1e-9
        return _result("PASS" if ok else "FAIL", "The code ring is keyed in the symbol ring", "teeth at 45 degrees (the polygon would have a sagitta of %.2f mm); pitch needed %.2f mm (2 x height), available %.2f mm" % (plan.polygon_sagitta(p), need, have))
    add(_guard("The code ring is keyed in the symbol ring", interface))

    def stroke():
        w = plan.engraved_opening(p)
        ok = w >= p.printer.nozzle - 1e-9
        return _result("PASS" if ok else "FAIL", "Engraved stroke is at least a nozzle wide", "V groove opening %.2f mm, nozzle %.2f mm" % (w, p.printer.nozzle))
    add(_guard("Engraved stroke is at least a nozzle wide", stroke))

    def stem():
        need = p.printer.nozzle
        limit = plan.engraving_depth_limit(plan.glyph_stem(plan.symbol_height(p), p.symbols.stem_ratio))
        st = plan.glyph_stem(plan.symbol_height(p), p.symbols.stem_ratio)
        bad = []
        if st < need - 1e-9:
            bad.append("symbol height %.1f: stem %.2f < nozzle %.2f" % (plan.symbol_height(p), st, need))
        return _result("FAIL" if bad else "PASS", "Engraved symbols keep their stem and depth", "; ".join(bad) or "symbol height %.1f mm: stem %.2f mm (nozzle %.2f), deepest groove %.2f mm" % (plan.symbol_height(p), st, need, limit))
    add(_guard("Engraved symbols keep their stem and depth", stem))

    def round_strokes():
        import stroke_font
        font = stroke_font.load(os.path.join(root, p.symbols.stroke_font_path))
        bad, worst = stroke_font.round_stroke_problems(font, p.wheels.symbols, [(plan.symbol_height(p), p.symbols.stroke_width)], p.printer.nozzle)
        return _result("FAIL" if bad else "PASS", "Round strokes keep their inner offset", "; ".join(bad[:4]) or "symbols %.1f mm high, stroke %.2f mm: tightest curve radius %.2f mm, the groove needs %.2f" % (plan.symbol_height(p), p.symbols.stroke_width, worst if worst is not None else 0.0, (p.symbols.stroke_width / 2.0 + stroke_font.EXTRA) * 1.15))
    add(_guard("Round strokes keep their inner offset", round_strokes))

    def floor_ledge():
        ledge, need = plan.lip_ledge(p), 2.0 * p.printer.nozzle
        ok = ledge >= need - 1e-9 and p.wheels.lip_thickness >= p.checks.min_wall - 1e-9
        return _result("PASS" if ok else "FAIL", "The floor of the symbol ring holds the code ring", "ledge %.2f mm at the flats of the polygon (needs %.2f, two nozzles), floor %.2f mm thick (needs %.2f)" % (ledge, need, p.wheels.lip_thickness, p.checks.min_wall))
    add(_guard("The floor of the symbol ring holds the code ring", floor_ledge))

    def walls():
        s = plan.radial_stack(p)
        bad = []
        for label, v in (("code ring wall (derived from the diameters)", s["code_ring_wall"]), ("code ring wall left by the notch", s["code_wall_left"]), ("code ring wall left by the notch at a flat", plan.code_wall_at_flat(p)), ("guide tube wall left by the grooves", s["groove_wall_left"]), ("collar wall at the rail relief", s["collar_wall"]),
                         ("guide tube wall at a corner of the bore", s["guide_outer_r"] - plan.section_corner_r(p, s["guide_inner_r"])), ("container wall at a corner", plan.section_corner_r(p, s["container_outer_r"]) - s["cavity_r"]), ("container wall", p.container.wall), ("symbol ring wall", p.wheels.wall)):
            if v < p.checks.min_wall - 1e-9:
                bad.append("%s %.2f < %.2f" % (label, v, p.checks.min_wall))
        return _result("FAIL" if bad else "PASS", "Walls keep the minimum thickness", "; ".join(bad) or "code ring wall left %.2f mm, guide tube %.2f (grooves), container %.2f, symbol ring %.2f" % (s["code_wall_left"], s["groove_wall_left"], p.container.wall, p.wheels.wall))
    add(_guard("Walls keep the minimum thickness", walls))

    def cavity():
        s = plan.radial_stack(p)
        ok = s["cavity_diameter"] >= p.core.cavity_min_diameter
        return _result("PASS" if ok else "FAIL", "The cavity holds a small object", "cavity diameter %.1f mm (minimum %.1f), length %.1f mm" % (s["cavity_diameter"], p.core.cavity_min_diameter, plan.stack_length(p)))
    add(_guard("The cavity holds a small object", cavity))

    def layers():
        k = p.wheels.gap / p.printer.layer_height
        ok = abs(k - round(k)) <= 1e-6
        return _result("PASS" if ok else "FAIL", "Axial gap is a whole number of layers", "%g mm = %.2f layers of %.2f mm" % (p.wheels.gap, k, p.printer.layer_height))
    add(_guard("Axial gap is a whole number of layers", layers))

    def bed():
        h = plan.total_height(p)
        d = plan.outer_diameter(p) + max(p.core.plate_extra, p.container.handle_extra)
        ok = h <= p.printer.bed_z and d <= min(p.printer.bed_x, p.printer.bed_y)
        return _result("PASS" if ok else "FAIL", "The parts fit the print volume", "stack height %.1f mm (bed %.0f), widest part %.1f mm" % (h, p.printer.bed_z, d))
    add(_guard("The parts fit the print volume", bed))

    def decoys():
        d = plan.decoys(p)
        n = plan.positions(p)
        sep = plan.decoy_spacing(p)
        clash = [w for w, lst in enumerate(d) if any(min((i - g) % n, (g - i) % n) < sep for i, _ in lst for g in plan.notch_positions(p, w))]
        return _result("FAIL" if clash else "PASS", "Decoy notches keep their distance from the real notch", "rings with a clash: %s" % clash if clash else "%d decoys per ring, spacing %d position(s), capacity %d" % (len(d[0]) if d else 0, sep, plan.decoy_capacity(p)))
    add(_guard("Decoy notches keep their distance from the real notch", decoys))

    def decoys_leak():
        n, d = plan.positions(p), plan.decoys(p)
        worst, bad = len(plan.finger_pattern(p)), []
        for w, lst in enumerate(d):
            rel = [(pos - plan.code_indices(p)[w]) % n for pos, _ in lst]
            m = min(plan.blocked_fingers(p, rel))
            worst = min(worst, m)
            if m < 1:
                bad.append(w)
        return _result("FAIL" if bad else "PASS", "Gates and decoys never let all the fingers in", "rings that leak: %s" % bad if bad else "on every wrong turn of every ring at least %d finger(s) face solid wall; decoy sets by ring (relative to the gates): %s" % (worst, [sorted((pos - plan.code_indices(p)[w]) % n for pos, _ in lst) for w, lst in enumerate(d)]))
    add(_guard("Gates and decoys never let all the fingers in", decoys_leak))

    def ends():
        base, handle = plan.base_height(p), plan.handle_height(p)
        ok = abs(base - handle) < 1e-9 and p.ends.wall >= p.checks.min_wall and abs(p.core.plate_extra - p.container.handle_extra) < 1e-9
        return _result("PASS" if ok else "FAIL", "The two ends have the same height", "base of the guide %.2f mm (floor %.2f + recess %.2f), handle with its rim %.2f mm (plate %.2f + rim %.2f); the rim is as long as the collar is high" % (base, p.ends.wall, p.ends.depth, handle, p.ends.wall, plan.skirt_length(p)))
    add(_guard("The two ends have the same height", ends))

    def arrow():
        z0, z1 = plan.arrow_span(p)
        m = p.marks
        length = z1 - z0
        back = m.arrow_head * math.cos(math.radians(m.arrow_head_angle))
        need = back + p.symbols.line_width
        ok = length >= need and p.symbols.line_width >= p.printer.nozzle - 1e-9
        return _result("PASS" if ok else "FAIL", "The reference arrow fits between its margins", "margin %.2f mm each side of a %.2f mm high end: arrow %.2f mm long, its barbs go back %.2f mm, needs at least %.2f mm" % (m.arrow_margin, plan.base_height(p), length, back, need))
    add(_guard("The reference arrow fits between its margins", arrow))

    def dimple():
        w = p.marks.dimple_width
        s = plan.radial_stack(p)
        room = (plan.polygon_radius(p) * math.cos(math.pi / plan.positions(p)) - s["code_ring_inner_r"] - s["notch_depth"]) / 2.0
        ok = w >= p.printer.nozzle - 1e-9 and w / 2.0 + p.checks.min_gap <= room
        return _result("PASS" if ok else "FAIL", "The dimple is a nozzle wide and fits on the code ring", "dimple %.2f mm wide, %.2f mm deep (nozzle %.2f mm); half-width of the top face between the gate and the flat: %.2f mm" % (w, plan.dimple_depth(p), p.printer.nozzle, room))
    add(_guard("The dimple is a nozzle wide and fits on the code ring", dimple))

    def pattern():
        ov = plan.pattern_overlaps(p)
        bad = [s + 1 for s, v in enumerate(ov) if v >= len(plan.finger_pattern(p)) and len(ov) > 0]
        margin = plan.lug_slot_margin(p)
        ok = not bad and margin >= 2.0
        return _result("PASS" if ok else "FAIL", "The finger pattern opens at one position only", "fingers at positions %s of %d; fingers facing a gate when a ring is off by 1..%d: %s (all %d would open); smallest angle between a locked lug and a slot %.1f degrees (needs 2)" % (plan.finger_pattern(p), plan.positions(p), len(ov), ov, len(plan.finger_pattern(p)), margin))
    add(_guard("The finger pattern opens at one position only", pattern))

    def entry_wall():
        gap = plan.entry_slot_gap(p)
        if gap is None:
            return _result("PASS", "The entry slots keep a wall from the finger slots", "no wall between an entry slot and a finger slot (they overlap or are far apart)")
        return _result("PASS" if gap >= p.checks.min_wall - 1e-9 else "FAIL", "The entry slots keep a wall from the finger slots",
                       "thinnest wall between an entry slot of the collar and a slot of a finger of the guide: %.2f mm (at least min_wall %.2f mm: a thinner one is cut off the tube as a loose shard; change mechanism.finger_pattern or collar.turn" % (gap, p.checks.min_wall))
    add(_guard("The entry slots keep a wall from the finger slots", entry_wall))

    def collar_fingers():
        side, play = plan.collar_finger_play(p)
        s = plan.radial_stack(p)
        radial = s["relief_r"] - s["rail_tip_r"]
        ok = side >= p.checks.min_gap - 1e-9 and radial >= p.checks.min_gap - 1e-9 and plan.collar_finger_length(p) > 0.0 and play < p.collar.turn / 2.0
        return _result("PASS" if ok else "FAIL", "The fingers of the container fit the reliefs of the collar",
                       "clearance %.2f mm on each side and %.2f mm at the tip (at least min_gap %.2f mm); the collar can turn %.1f degrees off its locked angle while the container is closed; finger %.1f mm long"
                       % (side, radial, p.checks.min_gap, play, plan.collar_finger_length(p)))
    add(_guard("The fingers of the container fit the reliefs of the collar", collar_fingers))

    def decoy_end():
        if p.mechanism.decoy == "none":
            return _result("PASS", "A decoy is long enough to end in a 45-degree slope", "no decoy")
        floor = plan.decoy_length_floor(p)
        shortest = p.mechanism.decoy_min_length_fraction * plan.code_ring_width(p)
        ok = shortest >= floor and p.mechanism.decoy_max_length_fraction * plan.code_ring_width(p) < plan.code_ring_width(p)
        return _result("PASS" if ok else "FAIL", "A decoy is long enough to end in a 45-degree slope", "shortest %.2f mm, needs at least %.2f mm (the slope takes the depth of the notch); longest below the ring width: %s" % (shortest, floor, p.mechanism.decoy_max_length_fraction < 1.0))
    add(_guard("A decoy is long enough to end in a 45-degree slope", decoy_end))

    def bayonet():
        used, room = plan.groove_extent(p)
        base = plan.lug_base(p)
        ok = used <= room + 1e-9 and p.collar.lug_tip >= p.printer.nozzle and base + 1.2 <= p.collar.height - p.wheels.gap and plan.groove_bottom(p) >= p.printer.nozzle
        return _result("PASS" if ok else "FAIL", "Bayonet grooves fit between the lugs and the collar", "a groove with its entry slot and a wall takes %.1f degrees of the %.1f between two lugs; lug tip %.2f mm (nozzle %.2f); lug base %.2f mm in a collar %.2f mm high" % (used, room, p.collar.lug_tip, p.printer.nozzle, base, p.collar.height - p.wheels.gap))
    add(_guard("Bayonet grooves fit between the lugs and the collar", bayonet))

    def teeth():
        s = plan.radial_stack(p)
        r_in, r_out = plan.teeth_r_in(p), plan.teeth_r_out(p)
        deep = plan.tooth_depth(p, r_out)
        s_in, s_out = plan.skirt_radii(p)
        collar_h = p.collar.height - p.wheels.gap
        eng = plan.teeth_engagement(p)
        bad = []
        if r_in < s["relief_r"] + 0.5:
            bad.append("teeth start at r %.2f, too close to the relief (r %.2f)" % (r_in, s["relief_r"]))
        if r_out > plan.collar_radius(p) - 0.3:
            bad.append("teeth end at r %.2f, too near the edge of the collar" % r_out)
        if collar_h - deep < p.checks.min_wall:
            bad.append("valleys %.2f mm deep in a collar %.2f mm high" % (deep, collar_h))
        if eng < 0.5:
            bad.append("teeth engage only %.2f mm" % eng)
        if s_out - s_in < p.checks.min_wall:
            bad.append("skirt wall %.2f mm" % (s_out - s_in))
        return _result("FAIL" if bad else "PASS", "The teeth and the skirt of the handle fit the collar", "; ".join(bad) or "valleys %.2f to %.2f mm deep, engagement %.2f mm, play %.1f degrees; skirt wall %.2f mm" % (plan.tooth_depth(p, r_in), deep, eng, p.wheels.gap / plan.tooth_depth(p, r_out) * plan.tooth_half_pitch(p), s_out - s_in))
    add(_guard("The teeth and the skirt of the handle fit the collar", teeth))

    def fingers():
        pitch = p.wheels.width + p.wheels.gap
        base = 2.0 * plan.finger_half_base(p)
        opening = 2.0 * plan.groove_half_width(p, plan.radial_stack(p)["code_ring_inner_r"])
        ok = base <= pitch - p.checks.min_wall and opening <= plan.code_ring_width(p) - 2.0 * p.checks.min_wall and p.mechanism.finger_tip >= p.printer.nozzle
        return _result("PASS" if ok else "FAIL", "The fingers fit between each other and in their grooves", "finger base %.2f mm in a ring pitch of %.2f (less a wall %.2f); groove opening %.2f mm in a code ring %.2f mm thick (two walls %.2f); tip %.2f mm (nozzle %.2f)" % (base, pitch, p.checks.min_wall, opening, plan.code_ring_width(p), 2.0 * p.checks.min_wall, p.mechanism.finger_tip, p.printer.nozzle))
    add(_guard("The fingers fit between each other and in their grooves", fingers))

    def labyrinth():
        h = p.wheels.labyrinth
        if h == 0:
            return _result("PASS", "The labyrinth between the rings fits the wall of the symbol ring", "no labyrinth")
        s = plan.radial_stack(p)
        wall = plan.ring_limit_r(p) - plan.symbol_bore_corner_r(p)
        lip = plan.ring_limit_r(p) - (plan.labyrinth_radius(p) + plan.labyrinth_groove_half(p))        # what is left of the collar (or ring) outside the groove
        base = 2.0 * plan.labyrinth_groove_half(p)
        ridge_at_bottom = h - p.wheels.gap                       # half width of the ridge at the level of the bottom of the next ring
        ok = base <= wall + 1e-9 and lip >= 0.4 - 1e-9 and h <= p.wheels.lip_thickness + 1e-9 and p.wheels.gap > 0 and plan.labyrinth_groove_half(p) >= ridge_at_bottom + 0.15
        return _result("PASS" if ok else "FAIL", "The labyrinth between the rings fits the wall of the symbol ring", "ridge %.2f mm high, groove %.2f mm wide at the surface (the ridge is %.2f mm wide there) in a wall %.2f mm thick, %.2f mm of rim left outside the groove (needs 0.4); the apex of the groove stays within the floor (%.2f mm); gap %.2f mm" % (h, base, 2.0 * ridge_at_bottom, wall, lip, p.wheels.lip_thickness, p.wheels.gap))
    add(_guard("The labyrinth between the rings fits the wall of the symbol ring", labyrinth))

    def indexing():
        ok = p.mechanism.indexing in ("none", "detent", "ratchet")
        thin = p.mechanism.detent_arm_thickness >= 2 * p.printer.nozzle - 1e-9
        status = "FAIL" if not ok or (p.mechanism.indexing != "none" and not thin) else "PASS"
        return _result(status, "Indexing is known and its flexure is printable", "indexing %r, flexure %.2f mm (at least %.2f)" % (p.mechanism.indexing, p.mechanism.detent_arm_thickness, 2 * p.printer.nozzle))
    add(_guard("Indexing is known and its flexure is printable", indexing))

    def overhang_rule():
        limit = p.printability.max_overhang_angle
        ceiling = [((0, 0, 5), (0, 1, 5), (1, 0, 5))]            # horizontal, faces down: 90 degrees from the vertical
        slope45 = [((0, 0, 5), (0, 1, 5), (1, 0, 6))]            # faces down at 45 degrees
        slope60 = [((0, 0, 5), (0, 1, 5), (1.732, 0, 6))]        # faces down at 60 degrees from the vertical
        flagged = [len(plan.overhang_violations(t, limit, bed_z=0.0)) for t in (ceiling, slope45, slope60)]
        loose = len(plan.overhang_violations(ceiling, 90.0, bed_z=0.0))
        ok = flagged == [1, 0, 1] and loose == 0
        return _result("PASS" if ok else "FAIL", "Overhang rule flags a ceiling and a 60-degree face, not a 45-degree one", "flags (ceiling, 45, 60) = %s at a limit of %g degrees; loose limit lets the ceiling pass: %s" % (flagged, limit, loose == 0))
    add(_guard("Overhang rule flags a ceiling and a 60-degree face, not a 45-degree one", overhang_rule))

    def bridge():
        ok = p.printability.bridge_max == 0.0 and p.printability.max_overhang_angle <= 45.0
        return _result("PASS" if ok else "WARN", "No-support rule is the stated one (45 degrees, no bridge)", "max_overhang_angle %g, bridge_max %g" % (p.printability.max_overhang_angle, p.printability.bridge_max))
    add(_guard("No-support rule is the stated one (45 degrees, no bridge)", bridge))

    def version():
        import stroke_font
        name = "The mark and the version fit under the base"
        path = os.path.join(root, "VERSION")
        try:
            with open(path, encoding="utf-8") as handle:
                text = handle.read().strip()
        except OSError:
            return _result("FAIL", name, "VERSION is missing")
        if not (re.fullmatch(r"v?\d+(\.\d+)*", text) and p.release.maker):
            return _result("FAIL", name, "VERSION '%s' is not a version, or release.maker is empty" % text)
        if not plan.mark_lines(p, text):
            return _result("WARN", name, "the mark is switched off (details.text.engrave_maker and engrave_version)")
        font = stroke_font.load(os.path.join(root, p.symbols.stroke_font_path))
        h, w = p.details.text.height, plan.engraved_opening(p)
        bad, _ = stroke_font.round_stroke_problems(font, "".join(plan.mark_lines(p, text)).replace(" ", ""), [(h, w)], p.printer.nozzle)
        if bad:
            return _result("FAIL", name, "; ".join(bad[:4]))
        reach = plan.mark_layout(p, font, text)[1]
        room = (plan.outer_diameter(p) + p.core.plate_extra) / 2.0 - plan.MARK_MARGIN
        left = p.ends.wall - p.details.text.depth
        ok = reach <= room and left >= p.checks.min_wall
        return _result("PASS" if ok else "FAIL", name, "%s: within radius %.1f mm (room %.1f), %.2f mm of floor left" % (" / ".join(plan.mark_lines(p, text)), reach, room, left))
    add(_guard("The mark and the version fit under the base", version))

    tbc = []
    try:
        with open(p._source, encoding="utf-8") as handle:
            for line in handle:
                m = re.match(r"^([A-Za-z_]+)\s*=.*\[TBC\]", line)
                if m:
                    tbc.append(m.group(1))
    except OSError:
        pass
    add(_result("WARN" if tbc else "PASS", "No parameter waits for a measure", "[TBC]: %s" % ", ".join(tbc) if tbc else "none"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Checks of the Cryptex design that need no FreeCAD.", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="Exit status: the number of FAIL (0 = fine); 2 for a usage error.\nExample:  model/checks.py --set wheels.count=6")
    ap.add_argument("--set", action="append", default=[], metavar="SECTION.KEY=VALUE", help="override a parameter for this run (a TOML value)")
    ap.add_argument("--params", default=None, metavar="FILE", help="the parameter file (default: $CX_PARAMS, else model/parameters.toml of the repository)")
    ap.set_defaults(bench=False)
    if os.path.exists(os.path.join(ROOT, "bench", "parameters_bench.toml")):
        ap.add_argument("--bench", action="store_true", help="also load the parameters of the benches (bench/parameters_bench.toml) and run their checks (bench/checks_bench.py)")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--root", default=ROOT, help="the repository (default: this one)")
    args = ap.parse_args(argv)
    overrides = {}
    for item in args.set:
        if "=" not in item:
            ap.error("--set needs SECTION.KEY=VALUE, got %r" % item)
        key, value = item.split("=", 1)
        overrides[key] = value
    try:
        p = cparams.load(args.params or cparams.default_path(args.root), overrides, extra=[cparams.bench_path(args.root)] if args.bench else ())
    except cparams.ParameterError as exc:
        print("checks.py: %s" % exc, file=sys.stderr)
        return 2
    report = run(p, args.root)
    if args.bench:
        sys.path.insert(0, os.path.join(args.root, "bench"))
        import checks_bench
        report += checks_bench.run(p, args.root)
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        for r in report:
            print("%-5s %s -- %s" % (r["status"], r["name"], r["detail"]))
        print("SUMMARY %d checks, %d FAIL, %d WARN" % (len(report), sum(r["status"] == "FAIL" for r in report), sum(r["status"] == "WARN" for r in report)))
    return sum(r["status"] == "FAIL" for r in report)


if __name__ == "__main__":
    sys.exit(main())
