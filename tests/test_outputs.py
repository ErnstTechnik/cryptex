import io
import os
import struct
import sys
import tempfile
import unittest
import zipfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path[:0] = [os.path.join(REPO, "tools")]
import check_outputs  # noqa: E402

HOME = "/" + "home/"                              # written in pieces: check_privacy.sh searches the tests too
PATTERNS = [HOME, "jdoe-machine"]


def problems(files):
    with tempfile.TemporaryDirectory() as folder:
        for name, data in files.items():
            with open(os.path.join(folder, name), "wb") as handle:
                handle.write(data)
        return [name for name, _ in check_outputs.scan([folder], PATTERNS)[1]]


def zipped(name, data):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name, data)
    return buffer.getvalue()


def jpeg(body):
    return b"\xff\xd8\xff\xe1" + struct.pack(">H", len(body) + 2) + body + b"\xff\xda\x00\x02\xff\xd9"


class OutputTests(unittest.TestCase):
    def test_a_clean_step_passes(self):
        self.assertEqual(problems({"a.step": b"ISO-10303-21;\nFILE_NAME('Open CASCADE Shape Model','',('FreeCAD'))"}), [])

    def test_a_path_in_a_step_is_found(self):
        self.assertEqual(problems({"a.step": b"FILE_NAME('" + HOME.upper().encode() + b"jdoe/a.step')"}), ["a.step"])

    def test_a_machine_name_in_a_binary_stl_is_found(self):
        self.assertEqual(problems({"a.stl": b"made on JDoe-Machine".ljust(80, b"\0") + bytes(4)}), ["a.stl"])

    def test_a_path_inside_a_zip_is_found(self):
        self.assertEqual(problems({"a.zip": zipped("parts/a.step", HOME.encode() + b"jdoe")}), ["a.zip!parts/a.step"])

    def test_the_exif_of_a_picture_is_found(self):
        self.assertEqual(problems({"a.jpg": jpeg(b"Exif\x00\x00" + bytes(200))}), ["a.jpg"])
        self.assertEqual(problems({"b.jpg": jpeg(b"Exif\x00\x00" + bytes(26))}), [])                # the orientation alone

    def test_the_machine_gives_patterns(self):
        found = check_outputs.machine_patterns()
        self.assertIn(HOME, found)
        self.assertNotIn("ErnstTechnik", found)


if __name__ == "__main__":
    unittest.main()
