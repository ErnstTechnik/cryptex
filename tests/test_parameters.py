import os
import re
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(REPO, "model")]
from cadlib import params  # noqa: E402

PATH = os.path.join(REPO, "model", "parameters.toml")
TAGS = ("[stated]", "[measured]", "[assumed]", "[kept]", "[TBC]")


class ParameterFileTests(unittest.TestCase):
    def test_every_value_carries_a_provenance_tag(self):
        bad = []
        with open(PATH, encoding="utf-8") as handle:
            for n, line in enumerate(handle, 1):
                if re.match(r"^[A-Za-z_]+\s*=", line) and not any(t in line for t in TAGS):
                    bad.append("line %d: %s" % (n, line.strip()))
        self.assertEqual(bad, [])

    def test_a_missing_parameter_names_itself(self):
        p = params.load(PATH)
        with self.assertRaises(params.ParameterError) as caught:
            p.wheels.no_such
        self.assertIn("wheels.no_such", str(caught.exception))

    def test_an_override_of_an_unknown_parameter_is_refused(self):
        with self.assertRaises(params.ParameterError):
            params.load(PATH, {"wheels.no_such": "1"})

    def test_the_maker_comes_from_the_parameters(self):
        self.assertEqual(params.load(PATH).release.maker, "ErnstTechnik")

    def test_the_version_file_is_a_version(self):
        with open(os.path.join(REPO, "VERSION")) as handle:
            self.assertRegex(handle.read().strip(), r"^v\d+(\.\d+)*$")


if __name__ == "__main__":
    unittest.main()
