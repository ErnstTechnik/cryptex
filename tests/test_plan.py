import os
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(REPO, "model")]
from cadlib import params  # noqa: E402
import plan  # noqa: E402
import stroke_font  # noqa: E402

PATH = os.path.join(REPO, "model", "parameters.toml")


def load(**over):
    return params.load(PATH, {k.replace("__", "."): v for k, v in over.items()})


class CodeTests(unittest.TestCase):
    def test_positions_and_combinations(self):
        p = load()
        self.assertEqual(plan.positions(p), 10)
        self.assertEqual(plan.combinations(p), 10 ** 4)
        self.assertAlmostEqual(plan.pitch_angle(p), 36.0)

    def test_other_symbol_set_and_count(self):
        p = load(wheels__symbols='"ABCDEFGH"', wheels__count="5", code__value='"ABCDE"')
        self.assertEqual(plan.positions(p), 8)
        self.assertEqual(plan.combinations(p), 8 ** 5)
        self.assertAlmostEqual(plan.pitch_angle(p), 45.0)

    def test_the_code_is_written_as_it_is_read(self):
        # ring 0 is the one nearest the base; upright symbols have the base on the right (horizontal_clockwise), at the bottom (vertical_*), or on the left (horizontal_counterclockwise)
        for orientation, rings in (("horizontal_clockwise", [4, 3, 2, 1]), ("vertical_clockwise", [4, 3, 2, 1]), ("vertical_counterclockwise", [4, 3, 2, 1]), ("horizontal_counterclockwise", [1, 2, 3, 4])):
            self.assertEqual(plan.code_indices(load(symbols__orientation='"%s"' % orientation)), rings, orientation)

    def test_a_code_of_the_wrong_length_is_refused(self):
        with self.assertRaises(plan.PlanError):
            plan.code_indices(load(code__value='"123"'))

    def test_a_symbol_outside_the_set_is_refused(self):
        with self.assertRaises(plan.PlanError):
            plan.code_indices(load(code__value='"12x4"'))

    def test_repeated_symbols_are_refused(self):
        with self.assertRaises(plan.PlanError):
            plan.positions(load(wheels__symbols='"0120"'))

    def test_opens_only_on_the_code(self):
        p = load()
        self.assertTrue(plan.opens(p, "1234"))
        self.assertFalse(plan.opens(p, "1235"))
        self.assertFalse(plan.opens(p, "123"))

    def test_every_offset_of_the_code_ring_gives_another_symbol(self):
        p = load()
        shown = {plan.symbol_that_opens(p, 0, k) for k in plan.serration_offsets(p)}
        self.assertEqual(len(shown), plan.positions(p))                 # the code can be changed to any symbol

    def test_offset_zero_keeps_the_code(self):
        p = load()
        self.assertEqual([plan.symbol_that_opens(p, w, 0) for w in range(4)], list("4321"))   # ring 0 is nearest the base; the code reads from the handle


class StackTests(unittest.TestCase):
    def test_the_radial_stack_from_the_outside_in(self):
        s = plan.radial_stack(load())
        self.assertAlmostEqual(s["code_ring_inner_r"], 22.5 - 2.4 - 4.65)
        self.assertAlmostEqual(s["guide_outer_r"], 15.45 - 0.2)
        self.assertAlmostEqual(s["guide_inner_r"], 15.25 - 3.0)
        self.assertAlmostEqual(s["container_outer_r"], 12.25 - 0.25)
        self.assertAlmostEqual(s["cavity_diameter"], 20.0)       # the inner diameter of the cryptex, as the maintainer rounded it

    def test_the_rail_reaches_into_the_notch(self):
        s = plan.radial_stack(load())
        self.assertAlmostEqual(s["rail_tip_r"], 15.45 + 2.0 - 0.25)
        self.assertAlmostEqual(s["rail_height"], 17.2 - 12.0)
        self.assertAlmostEqual(s["slot_width"], 3.5)

    def test_the_grooves_are_cut_into_the_wall(self):
        self.assertAlmostEqual(plan.radial_stack(load())["groove_wall_left"], 3.0 - 1.5)

    def test_the_collar_relief_clears_the_rail(self):
        s = plan.radial_stack(load())
        self.assertAlmostEqual(s["relief_r"], s["rail_tip_r"] + 0.25)
        self.assertAlmostEqual(s["collar_bore_r"], 15.25 + 0.3)
        self.assertGreaterEqual(s["collar_wall"], 1.2)

    def test_the_stack_length_and_the_parking(self):
        p = load()
        self.assertAlmostEqual(plan.stack_length(p), 4 * 9.7 + 3 * 0.3)
        self.assertAlmostEqual(plan.rail_base_length(p), 6.0 + 2 * 5.2)
        self.assertAlmostEqual(plan.park_length(p), 0.3)

    def test_the_fingers_stand_in_the_middle_of_their_code_rings(self):
        p = load()
        self.assertAlmostEqual(plan.finger_height(p, 0), 0.3 + 1.2 + 4.25)
        self.assertAlmostEqual(plan.finger_height(p, 1) - plan.finger_height(p, 0), 10.0)       # the ring pitch the maintainer wanted
        self.assertAlmostEqual(plan.finger_offset(p, 0), 1.2 + 4.25 + 8.0)       # the container sinks 8 mm into the base
        self.assertAlmostEqual(plan.finger_half_base(p), 0.2 + 17.2 - 15.25)
        self.assertAlmostEqual(plan.groove_half_width(p, 15.45), 0.2 + 0.25 + 2.0 * 1.1)

    def test_the_symbol_pitch_shrinks_with_more_symbols(self):
        few = plan.arc_pitch(load())
        many = plan.arc_pitch(load(wheels__symbols='"ABCDEFGHIJKLMNOPQRSTUVWXYZ"'))
        self.assertGreater(few, many)
        self.assertAlmostEqual(many, 3.14159265 * 45 / 26, places=4)

    def test_turning_a_symbol_exchanges_its_extents(self):
        p = load(symbols__orientation='"horizontal_clockwise"')
        h = plan.symbol_height(p)
        self.assertEqual(plan.symbol_extent(p), (h, h * p.symbols.aspect))
        upright = load(symbols__orientation='"vertical_clockwise"', symbols__fill="0.65")
        self.assertEqual(plan.symbol_extent(upright)[1], plan.symbol_height(upright))

    def test_the_symbol_height_is_a_share_of_the_room(self):
        p = load(symbols__orientation='"vertical_clockwise"', symbols__fill="0.65")
        circ, axial = plan.symbol_rooms(p)
        self.assertAlmostEqual(plan.symbol_height(p), 0.65 * min(axial, circ / p.symbols.aspect))
        self.assertAlmostEqual(plan.symbol_height(load(symbols__orientation='"vertical_clockwise"', symbols__fill="0.325")), plan.symbol_height(p) / 2.0)

    def test_symbols_shrink_when_the_ring_is_narrower(self):
        self.assertLess(plan.symbol_height(load(wheels__width="8.2")), plan.symbol_height(load()))

    def test_a_fill_of_zero_is_refused(self):
        with self.assertRaises(plan.PlanError):
            plan.symbol_height(load(symbols__fill="0.0"))

    def test_the_wall_between_an_entry_slot_and_a_finger_slot(self):
        self.assertAlmostEqual(plan.entry_slot_gap(load(mechanism__finger_pattern="[0, 1, 3, 6]")), 1.17, places=2)       # the four fingers: the lug in the middle of a strip puts its entry 1.17 mm from a slot
        self.assertGreater(plan.entry_slot_gap(load()), 1.2)

    def test_the_four_orientations(self):
        want = {"vertical_clockwise": (None, 1), "vertical_counterclockwise": (None, -1), "horizontal_clockwise": ("clockwise", 1), "horizontal_counterclockwise": ("counterclockwise", -1)}
        for name, (turned, direction) in want.items():
            p = load(symbols__orientation='"%s"' % name)
            self.assertEqual((plan.symbol_turned(p), plan.symbol_direction(p)), (turned, direction), name)

    def test_counterclockwise_symbols_follow_each_other_the_other_way(self):
        a = load()
        b = load(symbols__orientation='"vertical_counterclockwise"')
        self.assertAlmostEqual(plan.symbol_angle(a, 1) - plan.symbol_angle(a, 0), -(plan.symbol_angle(b, 1) - plan.symbol_angle(b, 0)))

    def test_an_unknown_orientation_is_refused(self):
        with self.assertRaises(plan.PlanError):
            plan.symbol_orientation(load(symbols__orientation='"diagonal"'))

    def test_the_wall_left_by_a_notch_at_a_flat_is_less_than_at_a_corner(self):
        p = load()
        self.assertLess(plan.code_wall_at_flat(p), plan.radial_stack(p)["code_wall_left"])
        self.assertGreaterEqual(plan.code_wall_at_flat(p), p.checks.min_wall)

    def test_the_stack_heights_add_up(self):
        p = load()
        self.assertAlmostEqual(plan.guide_height(p), plan.park_length(p) + plan.stack_length(p) + p.collar.height)
        self.assertAlmostEqual(plan.ring_z0(p, p.wheels.count) - p.wheels.gap, plan.park_length(p) + plan.stack_length(p) + 0.0)

    def test_the_code_ring_is_thinner_than_the_symbol_ring_by_the_floor(self):
        p = load()
        self.assertAlmostEqual(plan.code_ring_width(p) + p.wheels.lip_thickness, p.wheels.width)

    def test_the_lug_fits_in_its_groove(self):
        p = load()
        # at the radius of the lug tip (lug_clearance above the groove bottom) the groove is wider than the lug
        self.assertLess(p.collar.lug_tip, plan.groove_bottom(p) + 2.0 * p.collar.lug_clearance * p.collar.flank_run_factor)
        self.assertLess(plan.lug_base(p) + 1.2, p.collar.height - p.wheels.gap)          # 0.6 mm of collar above and below a lug
        self.assertAlmostEqual(plan.helix_pitch(p), 3.6)

    def test_the_teeth_deepen_with_the_radius(self):
        p = load()
        self.assertAlmostEqual(plan.tooth_half_pitch(p), 7.5)
        self.assertAlmostEqual(plan.tooth_depth(p, 18.0), 18.0 * 0.1305262, places=4)
        self.assertGreater(plan.tooth_depth(p, 21.5), plan.tooth_depth(p, 18.0))
        self.assertAlmostEqual(plan.teeth_engagement(p), plan.tooth_depth(p, plan.teeth_r_in(p)) - 0.3)

    def test_the_skirt_covers_the_collar(self):
        p = load()
        self.assertEqual(plan.skirt_radii(p), (23.2, 24.5))
        self.assertAlmostEqual(plan.skirt_length(p), p.collar.height)

    def test_the_labyrinth_sits_in_the_wall_of_the_symbol_ring(self):
        p = load()
        r = plan.labyrinth_radius(p)
        self.assertGreater(r - plan.labyrinth_ridge_half(p), plan.symbol_bore_corner_r(p))
        self.assertLess(r + plan.labyrinth_ridge_half(p), 22.9)
        self.assertAlmostEqual(plan.labyrinth_groove_half(p), 1.0 / 1.1)

    def test_the_lugs_are_locked_so_that_the_relief_is_on_the_slot(self):
        self.assertEqual(plan.lug_angles(load()), [54.0, 180.0, 306.0])       # the middle of the three strips of the fingers 0, 108, 252 (108, 144, 108 degrees)
        self.assertEqual(plan.lug_angles(load(mechanism__finger_pattern="[0, 1, 3, 6]")), [72.0, 162.0, 288.0])  # the 36-degree strip holds no lug

    def test_the_rectangular_fingers_of_the_collar_level(self):
        p = load()
        self.assertAlmostEqual(plan.collar_finger_length(p), 7.7)             # the collar (8.0) less the gap (0.3)
        side, play = plan.collar_finger_play(p)
        self.assertAlmostEqual(side, 0.25)
        self.assertAlmostEqual(play, 1.88, places=2)

    def test_the_groove_width_gives_the_stated_axial_play(self):
        for play in (0.2, 0.3):
            p = load(collar__lug_axial_play=str(play))
            # half groove less half lug at one same radius: the difference of the flats, plus the flank run of the radial clearance
            side = (plan.groove_bottom(p) - p.collar.lug_tip) / 2.0 + p.collar.lug_clearance * p.collar.flank_run_factor
            self.assertAlmostEqual(side, play)
        self.assertAlmostEqual(plan.groove_bottom(load()), 2.12)             # the grooves of the guide printed before the correction

    def test_the_grooves_leave_room_between_the_lugs(self):
        used, room = plan.groove_extent(load())
        self.assertLess(used, room)

    def test_the_symbol_angles_step_by_the_pitch(self):
        p = load()
        self.assertAlmostEqual(plan.symbol_angle(p, 0), p.symbols.start_angle)
        self.assertAlmostEqual(plan.symbol_angle(p, 3) - plan.symbol_angle(p, 2), plan.pitch_angle(p))

    def test_a_45_degree_groove_stops_at_half_the_stem(self):
        self.assertAlmostEqual(plan.engraving_depth_limit(plan.glyph_stem(5.0, 0.24)), 0.6)

    def test_engraving_steps_cover_the_depth(self):
        self.assertEqual(plan.engraving_steps(0.6, 0.1), 6)
        self.assertEqual(plan.engraving_steps(0.45, 0.1), 5)
        self.assertEqual(plan.engraving_steps(0.05, 0.1), 1)
        with self.assertRaises(plan.PlanError):
            plan.engraving_steps(0.0, 0.1)

    def test_the_engraved_opening_is_twice_the_depth(self):
        p = load()
        self.assertAlmostEqual(plan.engraved_opening(p), 2.0 * p.details.text.depth)

    def test_the_polygon_has_one_side_per_symbol(self):
        self.assertEqual(plan.polygon_sides(load()), 10)
        self.assertEqual(plan.polygon_sides(load(wheels__symbols='"01234567"', code__value='"0123"')), 8)

    def test_the_polygon_sagitta_and_side(self):
        p = load()
        self.assertAlmostEqual(plan.polygon_sagitta(p), 20.1 * (1 - 0.9510565), places=3)
        self.assertAlmostEqual(plan.polygon_side_length(p), 2 * 20.1 * 0.3090170, places=3)

    def test_auto_picks_the_polygon_until_its_sagitta_is_too_small(self):
        eight = load(wheels__symbols='"01234567"', code__value='"0123"')
        sixteen = load(wheels__symbols='"0123456789ABCDEF"', code__value='"0123"')
        letters = load(wheels__symbols='"ABCDEFGHIJKLMNOPQRSTUVWXYZ"', code__value='"ABCD"')
        self.assertEqual([plan.interface_mode(x) for x in (load(), eight, sixteen, letters)], ["polygon", "polygon", "teeth", "teeth"])

    def test_a_forced_mode_is_kept_and_a_bad_one_refused(self):
        self.assertEqual(plan.interface_mode(load(mechanism__interface='"teeth"')), "teeth")
        with self.assertRaises(plan.PlanError):
            plan.interface_mode(load(mechanism__interface='"glue"'))

    def test_polygon_corners_and_offset(self):
        pts = plan.polygon_points(10.0, 8)
        self.assertEqual(len(pts), 8)
        self.assertAlmostEqual(pts[0][1], -pts[7][1], places=9)                         # a side is centred on the angle 0
        self.assertAlmostEqual(plan.polygon_offset_radius(10.0, 8, 0.2) * 0.9238795, 10.0 * 0.9238795 + 0.2, places=6)

    def test_serration_fit(self):
        need, have = plan.serration_fit(load())
        self.assertAlmostEqual(need, 1.6)


class DerivedDimensionsTests(unittest.TestCase):
    def test_the_outer_diameter_follows_the_cavity_and_the_thicknesses(self):
        self.assertAlmostEqual(plan.outer_diameter(load()), 45.0)                       # the value that was entered by hand before
        self.assertAlmostEqual(plan.outer_diameter(load(wheels__cavity_diameter="30.0")), 55.0)                # a wider cavity: the rings grow by as much
        self.assertAlmostEqual(plan.outer_diameter(load(wheels__code_ring_wall="5.65")), 47.0)                  # 1 mm more wall on each side: 2 mm
        self.assertAlmostEqual(plan.outer_diameter(load(wheels__wall="3.4")), 47.0)
        self.assertAlmostEqual(plan.outer_diameter(load(core__wall="4.0")), 47.0)
        s = plan.radial_stack(load(wheels__cavity_diameter="24.0"))
        self.assertAlmostEqual(s["cavity_diameter"], 24.0)
        self.assertAlmostEqual(s["code_ring_wall"], 4.65)                                                  # the thickness is the input now

    def test_the_outer_diameter_is_no_longer_an_input(self):
        with self.assertRaises(Exception):
            load(wheels__outer_diameter="50.0")

    def test_the_teeth_follow_the_collar(self):
        p = load()
        s = plan.radial_stack(p)
        self.assertAlmostEqual(plan.teeth_r_in(p), s["relief_r"] + 0.5)
        self.assertAlmostEqual(plan.teeth_r_out(p), plan.collar_radius(p) - 0.5)
        self.assertGreater(plan.teeth_r_in(load(wheels__cavity_diameter="30.0")), plan.teeth_r_in(p))        # a wider cavity pushes the relief, so the teeth, outwards
        self.assertGreater(plan.teeth_r_out(load(wheels__cavity_diameter="35.0")), plan.teeth_r_out(p))

    def test_the_mark_of_the_code_rings_stands_between_the_gates_and_the_flats(self):
        p = load()
        s = plan.radial_stack(p)
        self.assertAlmostEqual(plan.code_mark_r(p), 18.29, places=1)
        self.assertGreater(plan.code_mark_r(p), s["code_ring_inner_r"] + s["notch_depth"])


class SymbolSurfaceTests(unittest.TestCase):
    def test_the_polygonal_ring_is_drawn_in_the_circle_of_the_ends(self):
        p = load()
        self.assertEqual(plan.surface(p), "polygon")
        self.assertAlmostEqual(plan.ends_radius(p), 24.5)
        self.assertAlmostEqual(plan.ring_flat_r(p), 24.5 * 0.9510565, places=4)
        self.assertAlmostEqual(plan.symbol_surface_r(p), plan.ring_flat_r(p))

    def test_the_collar_fills_what_the_rim_leaves(self):
        p = load()
        self.assertAlmostEqual(plan.collar_radius(p), 24.5 - 0.3 - 1.3)
        s_in, s_out = plan.skirt_radii(p)
        self.assertAlmostEqual(s_out - s_in, 1.3)

    def test_the_round_ring_keeps_the_old_sizes(self):
        p = load(symbols__surface='"round"')
        self.assertAlmostEqual(plan.collar_radius(p), 22.5)
        self.assertAlmostEqual(plan.symbol_surface_r(p), 22.5)
        self.assertEqual(plan.skirt_radii(p), (22.8, 24.5))
        self.assertAlmostEqual(plan.labyrinth_radius(p), (plan.symbol_bore_corner_r(p) + 22.5) / 2.0)

    def test_a_symbol_has_more_room_on_a_flat(self):
        need, have = plan.symbol_fit(load())
        self.assertAlmostEqual(have, 2 * 24.5 * 0.3090170, places=3)
        self.assertLess(plan.symbol_fit(load(symbols__surface='"round"'))[1], have)

    def test_an_unknown_surface_is_refused(self):
        with self.assertRaises(plan.PlanError):
            plan.surface(load(symbols__surface='"oval"'))


class EndsAndMarksTests(unittest.TestCase):
    def test_both_ends_are_12_mm_high(self):
        p = load()
        self.assertAlmostEqual(plan.base_height(p), 12.0)
        self.assertAlmostEqual(plan.handle_height(p), 12.0)

    def test_the_arrow_fills_what_the_margins_leave(self):
        p = load()
        self.assertEqual(plan.arrow_span(p), (2.0, 10.0))
        self.assertAlmostEqual(plan.dimple_depth(p), 0.4)

    def test_the_container_sinks_into_the_base(self):
        p = load()
        self.assertAlmostEqual(plan.container_length(p), plan.guide_height(p) + 8.0 + 4.0)
        self.assertAlmostEqual(plan.total_height(p), 12.0 + 0.3 + 39.7 + 8.0)

    def test_the_marks_stand_at_the_reading_position_and_over_the_first_gate(self):
        p = load()
        self.assertAlmostEqual(plan.reading_angle(p), 0.0)
        self.assertAlmostEqual(plan.code_mark_angle(p, 0), plan.symbol_angle(p, 4))       # the ring nearest the base is read last: symbol "4", first gate of the pattern at 0
        self.assertAlmostEqual(plan.code_mark_angle(p, 3), plan.symbol_angle(p, 1))


class FingerPatternTests(unittest.TestCase):
    def test_the_pattern_overlaps_at_most_twice(self):
        p = load(mechanism__finger_pattern="[0, 1, 3, 6]")
        self.assertEqual(plan.finger_pattern(p), [0, 1, 3, 6])
        self.assertEqual(plan.pattern_overlaps(p), [1, 1, 2, 1, 2, 1, 2, 1, 1])

    def test_a_periodic_pattern_overlaps_fully(self):
        self.assertEqual(max(plan.pattern_overlaps(load(mechanism__finger_pattern="[0, 5]"))), 2)

    def test_the_pattern_is_checked(self):
        for bad in ("[]", "[0, 1, 2, 3, 4, 5]", "[0, 0, 3]", "[0, 12]"):
            with self.assertRaises(plan.PlanError):
                plan.finger_pattern(load(mechanism__finger_pattern=bad))

    def test_the_gates_are_the_pattern_shifted_by_the_code(self):
        p = load(mechanism__finger_pattern="[0, 1, 3, 6]")
        self.assertEqual(plan.notch_positions(p, 3), [1, 2, 4, 7])          # the ring nearest the handle reads first: code symbol "1" is position 1
        self.assertEqual(plan.finger_angles(p), [0.0, 36.0, 108.0, 216.0])

    def test_the_open_turn_brings_the_gates_on_the_fingers(self):
        p = load()
        for i in range(4):
            turned = [plan.symbol_angle(p, g) + plan.open_turn(p, i) for g in plan.notch_positions(p, i)]
            self.assertEqual([round(a % 360.0, 6) for a in turned], [round(a % 360.0, 6) for a in plan.finger_angles(p)])

    def test_the_lugs_stand_clear_of_the_slots(self):
        self.assertGreater(plan.lug_slot_margin(load()), 30.0)
        self.assertLess(plan.lug_slot_margin(load(mechanism__finger_pattern="[0, 1, 2, 3]")), 2.0)     # three strips of 36 degrees: a lug lands next to a slot

    def test_the_tooth_stands_on_the_outer_surface_of_the_guide(self):
        self.assertAlmostEqual(plan.finger_half_base(load()), 0.2 + 17.2 - 15.25)

    def test_the_polygon_section(self):
        self.assertAlmostEqual(plan.section_corner_r(load(), 12.25), 12.25)
        self.assertAlmostEqual(plan.section_corner_r(load(core__section='"polygon"'), 12.25), 12.25 / 0.9510565, places=4)
        with self.assertRaises(plan.PlanError):
            plan.section_corner_r(load(core__section='"oval"'), 12.25)


class DecoyTests(unittest.TestCase):
    def test_decoys_are_short_reproducible_and_apart(self):
        p = load()
        first, second = plan.decoys(p), plan.decoys(p)
        self.assertEqual(first, second)                                  # reproducible
        real, n, sep = plan.code_indices(p), plan.positions(p), plan.decoy_spacing(p)
        for w, lst in enumerate(first):
            self.assertEqual(len(lst), 2)
            for i, length in lst:
                for g in plan.notch_positions(p, w):
                    self.assertGreaterEqual(min((i - g) % n, (g - i) % n), sep)
                self.assertTrue(0.25 * 8.5 - 1e-9 <= length <= 0.75 * 8.5 + 1e-9)        # 25 to 75 % of the code ring width (9.7 mm less the 1.2 mm floor)

    def test_none_gives_no_decoy(self):
        self.assertEqual(plan.decoys(load(mechanism__decoy='"none"')), [[]] * 4)

    def test_no_ring_lets_all_the_fingers_in_and_the_sets_differ(self):
        for seed in (1, 2, 3, 7):
            p = load(mechanism__decoy_seed=str(seed))
            sets = []
            for w, lst in enumerate(plan.decoys(p)):
                rel = sorted((pos - plan.code_indices(p)[w]) % plan.positions(p) for pos, _ in lst)
                self.assertGreaterEqual(min(plan.blocked_fingers(p, rel)), 1)
                sets.append(rel)
            self.assertEqual(len({tuple(s) for s in sets}), 4)

    def test_three_decoys_leave_a_finger_blocked_only_for_five_sets(self):
        self.assertEqual(len(plan.decoy_sets(load(mechanism__finger_pattern="[0, 1, 3, 6]"), 3)), 5)
        self.assertEqual(len(plan.decoy_sets(load(mechanism__finger_pattern="[0, 1, 3, 6]"), 2)), 12)
        self.assertEqual(plan.decoy_sets(load(mechanism__finger_pattern="[0, 1, 3, 6]"), 4), [])

    def test_four_decoys_are_refused(self):
        with self.assertRaises(plan.PlanError):
            plan.decoys(load(mechanism__decoy_per_wheel="4", mechanism__finger_pattern="[0, 1, 3, 6]"))

    def test_the_seed_changes_the_decoys(self):
        self.assertNotEqual(plan.decoys(load()), plan.decoys(load(mechanism__decoy_seed="7")))

    def test_an_old_or_unknown_mode_is_refused(self):
        with self.assertRaises(plan.PlanError):
            plan.decoys(load(mechanism__decoy='"shallow"'))

    def test_26_symbols_need_spacing_and_hold_fewer_decoys(self):
        p = load(wheels__symbols='"ABCDEFGHIJKLMNOPQRSTUVWXYZ"', code__value='"ABCD"', mechanism__finger_pattern="[0, 1, 3, 6]")
        self.assertEqual(plan.decoy_spacing(p), 2)
        self.assertEqual(plan.decoy_capacity(p), 9)
        self.assertEqual(len(plan.decoys(p)[0]), 2)

    def test_too_many_decoys_are_refused(self):
        with self.assertRaises(plan.PlanError):
            plan.decoys(load(mechanism__decoy_per_wheel="10"))

    def test_the_shortest_decoy_keeps_its_slope(self):
        self.assertEqual(plan.decoy_length_floor(load()), 2.0)


class OverhangTests(unittest.TestCase):
    CEILING = ((0, 0, 5), (0, 1, 5), (1, 0, 5))
    SLOPE45 = ((0, 0, 5), (0, 1, 5), (1, 0, 6))
    SLOPE60 = ((0, 0, 5), (0, 1, 5), (1.732, 0, 6))
    WALL = ((0, 0, 0), (1, 0, 0), (1, 0, 1))
    UP = ((0, 0, 0), (1, 0, 0), (0, 1, 0))

    def test_angles(self):
        self.assertAlmostEqual(plan.overhang_angle(self.CEILING), 90.0)
        self.assertAlmostEqual(plan.overhang_angle(self.SLOPE45), 45.0, places=3)
        self.assertAlmostEqual(plan.overhang_angle(self.SLOPE60), 60.0, places=2)

    def test_a_wall_and_an_upward_face_do_not_overhang(self):
        self.assertIsNone(plan.overhang_angle(self.WALL))               # a vertical wall (normal horizontal) is not a downward face
        self.assertIsNone(plan.overhang_angle(self.UP))

    def test_violations(self):
        tris = [self.CEILING, self.SLOPE45, self.SLOPE60]
        bad = plan.overhang_violations(tris, 45.0, bed_z=0.0)
        self.assertEqual(len(bad), 2)

    def test_the_face_on_the_bed_is_exempt(self):
        floor = ((0, 0, 0), (0, 1, 0), (1, 0, 0))                          # faces down, lies on the bed
        self.assertEqual(plan.overhang_violations([floor], 45.0, bed_z=0.0), [])

    def test_a_degenerate_triangle_is_ignored(self):
        self.assertIsNone(plan.overhang_angle(((0, 0, 0), (1, 0, 0), (2, 0, 0))))


class MarkTests(unittest.TestCase):
    def setUp(self):
        self.p = params.load(os.path.join(REPO, "model", "parameters.toml"))
        self.font = stroke_font.load(os.path.join(REPO, "model", "fonts", "round.toml"))

    def test_the_maker_is_cut_at_its_capitals_and_the_version_follows(self):
        self.assertEqual(plan.mark_lines(self.p, "v1.0.0\n"), ["© ERNST", "TECHNIK", "1.0.0"])

    def test_the_letters_of_a_line_do_not_touch_and_the_block_is_centred(self):
        glyphs, reach = plan.mark_layout(self.p, self.font, "v1.0.0")
        self.assertEqual("".join(c for c, _ in glyphs), "©ERNSTTECHNIK1.0.0")
        w = plan.engraved_opening(self.p)
        first = [stroke_font.ink_box(lines, w) for _, lines in glyphs[:6]]
        for a, b in zip(first, first[1:]):
            self.assertGreater(b[0] - a[2], 0.3)
        self.assertAlmostEqual(first[0][0], -first[-1][2], places=6)
        self.assertLess(reach, 24.5)

    def test_the_mark_reads_from_below(self):
        ax, ay = plan.mark_point(self.p, 1.0, 0.0)
        bx, by = plan.mark_point(self.p, 0.0, 1.0)
        self.assertAlmostEqual(ax * by - ay * bx, -1.0)                 # seen from above the text is mirrored, so it is right from below


if __name__ == "__main__":
    unittest.main()
