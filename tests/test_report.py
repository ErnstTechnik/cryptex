import os
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(REPO, "model")]
import plan  # noqa: E402
import report  # noqa: E402
from cadlib import params  # noqa: E402

PATH = os.path.join(REPO, "model", "parameters.toml")


def table(**over):
    p = params.load(PATH, {k.replace("__", "."): v for k, v in over.items()})
    return p, {r[1]: r for r in report.dimensions(p, report.tags(PATH))}


class ReportTests(unittest.TestCase):
    def test_total_height_and_diameter_are_derived(self):
        p, t = table()
        self.assertEqual(t["Total height, assembled (to the top of the handle)"][4], "derived")
        self.assertAlmostEqual(t["Outer diameter of the rings"][2], plan.outer_diameter(p))

    def test_the_inner_space_follows_the_cavity(self):
        _, t = table(wheels__cavity_diameter="24.0")
        self.assertEqual(t["Inner diameter"][2:5], (24.0, "mm", "configured"))
        self.assertAlmostEqual(t["Inner height"][2], 56.0)

    def test_a_configured_value_carries_its_tag(self):
        _, t = table()
        self.assertIn("[stated]", t["Inner diameter"][5])

    def test_every_row_is_configured_or_derived(self):
        _, t = table()
        self.assertTrue(all(r[4] in ("configured", "derived") for r in t.values()))

    def test_markdown_lists_both_kinds(self):
        p = params.load(PATH)
        md = report.markdown(report.dimensions(p, report.tags(PATH)))
        self.assertIn("| configured |", md)
        self.assertIn("| derived |", md)


if __name__ == "__main__":
    unittest.main()
