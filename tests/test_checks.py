import os
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(REPO, "model")]
import checks  # noqa: E402
from cadlib import params  # noqa: E402

PATH = os.path.join(REPO, "model", "parameters.toml")


def statuses(**over):
    p = params.load(PATH, {k.replace("__", "."): v for k, v in over.items()})
    return {r["name"]: r["status"] for r in checks.run(p, REPO)}


class ChecksTests(unittest.TestCase):
    def test_the_defaults_have_no_failure(self):
        self.assertNotIn("FAIL", statuses().values())

    def test_a_tbc_value_is_a_warning(self):
        self.assertEqual(statuses()["No parameter waits for a measure"], "WARN")

    def test_too_many_symbols_for_the_pitch_fail(self):
        self.assertEqual(statuses(wheels__symbols='"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnop"', code__value='"ABCD"', symbols__fill="2.5")["Symbols fit the pitch"], "FAIL")

    def test_an_entry_slot_too_close_to_a_finger_slot_fails(self):
        self.assertEqual(statuses(mechanism__finger_pattern="[0, 1, 3, 6]")["The entry slots keep a wall from the finger slots"], "FAIL")
        self.assertEqual(statuses()["The entry slots keep a wall from the finger slots"], "PASS")

    def test_a_tight_finger_of_the_collar_level_fails(self):
        self.assertEqual(statuses()["The fingers of the container fit the reliefs of the collar"], "PASS")
        self.assertEqual(statuses(mechanism__notch_clearance="0.05")["The fingers of the container fit the reliefs of the collar"], "FAIL")

    def test_a_shallow_engraving_fails(self):
        self.assertEqual(statuses(details__text__depth="0.15")["Engraved stroke is at least a nozzle wide"], "FAIL")

    def test_a_stroke_too_wide_for_the_curves_of_the_symbols_fails(self):
        self.assertEqual(statuses(symbols__stroke_width="2.4")["Round strokes keep their inner offset"], "FAIL")

    def test_a_symbol_taller_than_the_ring_fails(self):
        self.assertEqual(statuses(symbols__fill="1.3")["Symbols fit the ring width"], "FAIL")

    def test_horizontal_symbols_fit_the_defaults(self):
        self.assertEqual(statuses(symbols__orientation='"horizontal_counterclockwise"')["Symbols fit the pitch"], "PASS")

    def test_a_floor_with_a_hole_too_big_fails(self):
        self.assertEqual(statuses(wheels__lip_clearance="2.5")["The floor of the symbol ring holds the code ring"], "FAIL")

    def test_a_deep_notch_at_a_flat_leaves_a_thin_wall(self):
        self.assertEqual(statuses(mechanism__notch_depth="3.2")["Walls keep the minimum thickness"], "FAIL")

    def test_a_thin_wall_fails(self):
        self.assertEqual(statuses(wheels__code_ring_wall="2.5")["Walls keep the minimum thickness"], "FAIL")

    def test_a_gap_off_the_layers_fails(self):
        self.assertEqual(statuses(wheels__gap="0.55")["Axial gap is a whole number of layers"], "FAIL")

    def test_a_tiny_cavity_fails(self):
        self.assertEqual(statuses(core__cavity_min_diameter="30.0")["The cavity holds a small object"], "FAIL")

    def test_a_bad_code_fails_with_a_message(self):
        self.assertEqual(statuses(code__value='"12"')["Symbols are distinct and the code fits the rings"], "FAIL")

    def test_a_short_decoy_fails(self):
        self.assertEqual(statuses(mechanism__decoy_min_length_fraction="0.1")["A decoy is long enough to end in a 45-degree slope"], "FAIL")

    def test_a_bayonet_turn_too_long_for_the_spacing_fails(self):
        self.assertEqual(statuses(collar__turn="100.0")["Bayonet grooves fit between the lugs and the collar"], "FAIL")

    def test_ends_of_different_heights_fail(self):
        self.assertEqual(statuses(ends__depth="6.0")["The two ends have the same height"], "FAIL")

    def test_a_periodic_pattern_fails(self):
        self.assertEqual(statuses(mechanism__finger_pattern="[0, 2, 5, 7]")["The finger pattern opens at one position only"], "FAIL")

    def test_a_lug_on_a_slot_fails(self):
        self.assertEqual(statuses(mechanism__finger_pattern="[0, 1, 2, 3]")["The finger pattern opens at one position only"], "FAIL")

    def test_a_polygon_corner_through_the_wall_fails(self):
        self.assertEqual(statuses(core__section='"polygon"', core__wall="1.9")["Walls keep the minimum thickness"], "FAIL")

    def test_a_groove_through_the_wall_fails(self):
        self.assertEqual(statuses(collar__lug_depth="2.0")["Walls keep the minimum thickness"], "FAIL")

    def test_too_few_teeth_for_the_collar_height_fail(self):
        self.assertEqual(statuses(collar__teeth="6")["The teeth and the skirt of the handle fit the collar"], "FAIL")

    def test_a_finger_too_wide_for_the_ring_pitch_fails(self):
        self.assertEqual(statuses(mechanism__finger_tip="3.0")["The fingers fit between each other and in their grooves"], "FAIL")

    def test_a_labyrinth_wider_than_the_wall_fails(self):
        self.assertEqual(statuses(wheels__labyrinth="1.4")["The labyrinth between the rings fits the wall of the symbol ring"], "FAIL")

    def test_an_unknown_indexing_fails(self):
        self.assertEqual(statuses(mechanism__indexing='"spring"')["Indexing is known and its flexure is printable"], "FAIL")

    def test_a_forced_polygon_on_26_symbols_fails(self):
        r = statuses(wheels__symbols='"ABCDEFGHIJKLMNOPQRSTUVWXYZ"', code__value='"ABCD"', mechanism__interface='"polygon"')
        self.assertEqual(r["The code ring is keyed in the symbol ring"], "FAIL")

    def test_auto_gives_teeth_on_26_symbols_and_passes(self):
        r = statuses(wheels__symbols='"ABCDEFGHIJKLMNOPQRSTUVWXYZ"', code__value='"ABCD"')
        self.assertEqual(r["The code ring is keyed in the symbol ring"], "PASS")

    def test_an_unknown_interface_fails(self):
        self.assertEqual(statuses(mechanism__interface='"glue"')["The code ring is keyed in the symbol ring"], "FAIL")

    def test_a_loose_overhang_rule_warns(self):
        self.assertEqual(statuses(printability__bridge_max="2.0")["No-support rule is the stated one (45 degrees, no bridge)"], "WARN")


if __name__ == "__main__":
    unittest.main()
