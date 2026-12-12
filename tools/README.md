# tools/ — instruments of the Cryptex project
One rule: **every tool answers `-h`**, and `tools/check_help.sh` checks it. Tools write only under `out/` (git-ignored).

| Tool | What it answers | Typical use |
|---|---|---|
| [`mutate.py`](mutate.py) · [`mutations.toml`](mutations.toml) | **Can the checks fail?** Breaks the design in a copy and requires the named check (or unit test) to notice; 46 mutations (35 here, 10 in `bench/mutations_bench.toml`, run with `--bench`). | `tools/mutate.py --only engraving-slim` |
| [`build.py`](build.py) | **Builds the cryptex in FreeCAD** (STL, STEP, assembly, print layout, dimensions, checks). | `tools/build.py` |
| [`draw_dimensions.py`](draw_dimensions.py) · [`draw_marks.py`](draw_marks.py) | **Which parameter is which dimension?** Draw `docs/images/dimensions.svg` and `docs/images/marks.svg` (schematics of the default design, see `docs/Dimensions.md`). | `python3 tools/draw_dimensions.py` |
| [`report_dimensions.py`](report_dimensions.py) | **What are all the dimensions, and which are configured or derived?** Writes `Dimensions.md` and `dimensions.json` (no FreeCAD); the cryptex build writes them too, next to its report. | `python3 tools/report_dimensions.py --params model/parameters_usr.toml` |
| [`canary.py`](canary.py) | **Does the installed FreeCAD still do what the model relies on?** 13 probes in `model/fc_canary.py`; `--break PROBE` proves a probe can fail. | `tools/canary.py` |
| [`check_details.py`](check_details.py) | **Is every detail traced?** Cross-checks `[details.*]` with `requirements/details/`. | `tools/check_details.py --list` |
| [`check_privacy.sh`](check_privacy.sh) | **No personal data in the repository.** | `tools/check_privacy.sh` |
| [`export_public.py`](export_public.py) | **Feeds the public repository**: copies the tracked files, less the internal notes, into `../cryptex`. Commits and pushes nothing. | `tools/export_public.py` |
| [`make_package.py`](make_package.py) | **What goes to Thingiverse and to a release**: builds from the reference file, writes `out/package/` (zip and `thingiverse/`). | `tools/make_package.py` |
| [`check_outputs.py`](check_outputs.py) | **No data about the machine inside the published files** (STL, STEP, pictures, zip). | `tools/check_outputs.py out/package` |
| [`check_help.sh`](check_help.sh) | Does every tool answer `-h`, and is every tool listed? | `tools/check_help.sh` |
| *(no tool)* `model/checks.py` | The checks of the design without FreeCAD; `--set k=v` overrides a parameter. | `model/checks.py --set wheels.count=6` |
