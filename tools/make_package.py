#!/usr/bin/env python3
# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""make_package.py -- builds what is put on Thingiverse and attached to a GitHub release (REQ-Cryptex-F-Distribution-0001).

Builds the cryptex afresh from the reference file model/parameters.toml (never anybody's own file, so no personal code), then writes in DIR:
  cryptex-VERSION.zip   STL, STEP, assembly notice, dimensions, section picture, licences (the GitHub release, or a Thingiverse upload in one piece)
  cryptex-VERSION-assembly.FCStd   the assembly to look at in FreeCAD, apart from the zip (it is large)
  thingiverse/files/    the STL files, the zip and the assembly
  thingiverse/images/   the photos and the picture of the model
  thingiverse/description.md
and looks inside everything for data about this machine (tools/check_outputs.py). Stops at the first failing check.

usage: make_package.py [-h] [--out DIR] [--allow-dirty]
Exit status: 0 = the package is ready; 1 = refused (modified files, a failing build, or personal data found).
Example:  tools/make_package.py
"""
import argparse
import os
import shutil
import subprocess
import sys
import zipfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PICTURES = ("photo-closed.jpg", "photo-standing.jpg", "model-freecad.png", "photo-parts.jpg")   # the first one is the main picture
DOCS = (("docs/Assembly.md", "docs/Assembly.md"), ("docs/Quick-Start.md", "docs/Quick-Start.md"), ("LICENSE.md", "LICENSE.md"),
        ("LICENSES/CC-BY-SA-4.0.txt", "LICENSES/CC-BY-SA-4.0.txt"), ("LICENSES/GPL-3.0.txt", "LICENSES/GPL-3.0.txt"))


def part_names(build):
    """The printed parts: every STL of the build."""
    return sorted(f[:-4] for f in os.listdir(build) if f.endswith(".stl"))


def assemble(build, out, version):
    """Writes the zip and the thingiverse folder from the files of a finished build; returns the path of the zip."""
    names = part_names(build)
    if not names:
        raise RuntimeError("no STL in %s" % build)
    top = "cryptex-%s" % version
    archive_path = os.path.join(out, top + ".zip")
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            archive.write(os.path.join(build, name + ".stl"), "%s/stl/%s.stl" % (top, name))
            archive.write(os.path.join(build, name + ".step"), "%s/step/%s.step" % (top, name))
        archive.write(os.path.join(build, "Dimensions.md"), top + "/docs/Dimensions.md")
        for source, target in DOCS:
            archive.write(os.path.join(REPO, source), "%s/%s" % (top, target))
        section = os.path.join(build, "assembly_section.png")          # made with matplotlib: not every FreeCAD has it
        if os.path.exists(section):
            archive.write(section, top + "/images/assembly_section.png")
    model = os.path.join(out, top + "-assembly.FCStd")
    shutil.copy(os.path.join(build, "Cryptex_Assembly.FCStd"), model)
    files, images = os.path.join(out, "thingiverse", "files"), os.path.join(out, "thingiverse", "images")
    os.makedirs(files)
    os.makedirs(images)
    for name in names:
        shutil.copy(os.path.join(build, name + ".stl"), files)
    shutil.copy(archive_path, files)
    shutil.copy(model, files)
    for number, picture in enumerate(PICTURES, 1):
        shutil.copy(os.path.join(REPO, "docs", "images", picture), os.path.join(images, "%d-%s" % (number, picture)))
    if os.path.exists(section):
        shutil.copy(section, os.path.join(images, "%d-assembly-section.png" % (len(PICTURES) + 1)))
    else:
        print("make_package.py: WARNING: no section picture (matplotlib is missing in this FreeCAD)")
    shutil.copy(os.path.join(REPO, "docs", "Thingiverse.md"), os.path.join(out, "thingiverse", "description.md"))
    return archive_path


def main(argv=None):
    ap = argparse.ArgumentParser(description="Builds the package for Thingiverse and the GitHub release.", epilog="Exit status: 0 ready, 1 refused.\nExample:  tools/make_package.py", formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(REPO, "out", "package"), help="where the package goes; emptied first (default: out/package)")
    ap.add_argument("--allow-dirty", action="store_true", help="build even if tracked files are modified (a trial, not to be published)")
    args = ap.parse_args(argv)
    if not args.allow_dirty and subprocess.run(["git", "-C", REPO, "diff", "--quiet", "HEAD"]).returncode != 0:
        print("make_package.py: tracked files are modified: commit them first, so that the package is a known version", file=sys.stderr)
        return 1
    out = os.path.abspath(args.out)
    mark = os.path.join(out, ".package")
    if os.path.isdir(out) and os.listdir(out):
        if not os.path.exists(mark):
            print("make_package.py: %s is not empty and was not made by this tool: nothing touched" % out, file=sys.stderr)
            return 1
        shutil.rmtree(out)
    os.makedirs(out, exist_ok=True)
    open(mark, "w").close()
    build = os.path.join(out, "build")
    env = {k: v for k, v in os.environ.items() if not k.startswith("CX_")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    reference = os.path.join(REPO, "model", "parameters.toml")
    run = subprocess.run([sys.executable, os.path.join(REPO, "tools", "build.py"), "--params", reference, "--out", build], env=env, capture_output=True, text=True)
    print("\n".join(line for line in run.stdout.splitlines() if not line.startswith("PASS")))
    if run.returncode != 0:
        print(run.stderr, file=sys.stderr)
        print("make_package.py: the build has failures: no package", file=sys.stderr)
        return 1
    with open(os.path.join(REPO, "VERSION")) as handle:
        version = handle.read().strip()
    archive = assemble(build, out, version)
    model = archive[:-len(".zip")] + "-assembly.FCStd"
    published = [archive, model, os.path.join(out, "thingiverse")]
    if subprocess.run([sys.executable, os.path.join(REPO, "tools", "check_outputs.py")] + published).returncode != 0:
        os.remove(archive)
        os.remove(model)
        shutil.rmtree(os.path.join(out, "thingiverse"))
        print("make_package.py: personal data found: the package has been removed", file=sys.stderr)
        return 1
    print("make_package.py: ready in %s (%s and thingiverse/)" % (out, os.path.basename(archive)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
