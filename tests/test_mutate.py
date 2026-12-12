import os
import re
import sys
import tomllib
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


class MutationListTests(unittest.TestCase):
    def setUp(self):
        self.m = []
        for path in (("tools", "mutations.toml"), ("bench", "mutations_bench.toml")):
            if not os.path.exists(os.path.join(REPO, *path)):          # the test pieces are not part of every copy of this repository
                continue
            with open(os.path.join(REPO, *path), "rb") as handle:
                self.m += tomllib.load(handle)["mutation"]

    def test_ids_are_unique_and_fields_present(self):
        ids = [x["id"] for x in self.m]
        self.assertEqual(len(ids), len(set(ids)))
        for x in self.m:
            self.assertTrue({"id", "why", "check"} <= set(x), x["id"])
            re.compile(x["check"])

    def test_each_mutation_changes_something(self):
        for x in self.m:
            self.assertTrue(x.get("set") or x.get("patch"), x["id"])

    def test_the_patches_apply_exactly_once(self):
        for x in self.m:
            for patch in x.get("patch", []):
                with open(os.path.join(REPO, patch["file"]), encoding="utf-8") as handle:
                    self.assertEqual(handle.read().count(patch["old"]), 1, x["id"])


if __name__ == "__main__":
    unittest.main()
