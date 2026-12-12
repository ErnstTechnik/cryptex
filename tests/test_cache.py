import os
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(REPO, "model")]
from cadlib import cache, params  # noqa: E402

PATH = os.path.join(REPO, "model", "parameters.toml")


def load(**over):
    return params.load(PATH, {k.replace("__", "."): v for k, v in over.items()})


class CacheTests(unittest.TestCase):
    def meta(self, p, keys=("symbols.fill", "wheels.symbols")):
        return cache.make_meta(list(keys), p, "src")

    def test_the_same_inputs_are_fresh(self):
        self.assertEqual(cache.is_fresh(self.meta(load()), load(), "src"), (True, ""))

    def test_a_parameter_that_was_read_makes_it_stale(self):
        fresh, why = cache.is_fresh(self.meta(load()), load(symbols__fill="0.5"), "src")
        self.assertFalse(fresh)
        self.assertIn("symbols.fill", why)

    def test_a_parameter_that_was_not_read_does_not(self):
        self.assertTrue(cache.is_fresh(self.meta(load()), load(collar__turn="55.0"), "src")[0])

    def test_a_changed_file_makes_it_stale(self):
        self.assertFalse(cache.is_fresh(self.meta(load()), load(), "other")[0])

    def test_a_parameter_that_is_gone_makes_it_stale(self):
        meta = self.meta(load())
        meta["reads"]["symbols.nothing_like_it"] = "1"
        self.assertFalse(cache.is_fresh(meta, load(), "src")[0])

    def test_the_digest_follows_the_bytes_and_the_names(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "d"))
            for name, text in (("a.txt", "one"), ("d/b.txt", "two")):
                with open(os.path.join(root, name), "w") as handle:
                    handle.write(text)
            first = cache.digest(root, ["a.txt", "d/"])
            self.assertEqual(first, cache.digest(root, ["d/", "a.txt"]))
            with open(os.path.join(root, "d", "b.txt"), "w") as handle:
                handle.write("three")
            self.assertNotEqual(first, cache.digest(root, ["a.txt", "d/"]))


if __name__ == "__main__":
    unittest.main()
