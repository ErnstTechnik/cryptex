# Findings — what bit us, with the evidence

Read this before asking why something is as it is. Each finding says what happened, how we know (`measured`, `observed`, `stated`, `reasoned`) and what was done. A finding is never deleted, and its number never changes: code and requirements cite it. The FreeCAD traps met in the BottleCutter project (same maintainer) apply too; only what was met here is written.

| Theme | Findings |
|---|---|
| [Design choices](#design-choices) | F-004, F-005, F-015, F-016 |
| [Geometry and printing](#geometry-and-printing) | F-009, F-011, F-014, F-017, F-018, F-019, F-020 |
| [FreeCAD traps](#freecad-traps) | F-010, F-012, F-013, F-021 |
| [Method: checks, tests, tools](#method-checks-tests-tools) | F-001, F-002, F-003, F-006, F-007, F-008, F-022, F-023, F-024, F-025 |

## Design choices

### F-004 — Rail and rings on the same core lock nothing
- **Problem:** in the first topology the rail and the rings were both on the core: nothing slid, so nothing was locked. Found while putting numbers on the decoys, before any model.
- **Evidence:** `reasoned`, 2026-12-05.
- **Done:** three nested layers (symbol and code rings, guide tube, container). The plan has `radial_stack` for them.

### F-005 — A shallow decoy gives no play
- **Problem:** a decoy that is shallow in depth does nothing: the finger is taller than it and stops on the face of the ring.
- **Evidence:** `reasoned`, 2026-12-05.
- **Done:** a decoy is short along the axis (`mechanism.decoy = "axial"`), with a check that it is long enough to end in a 45-degree slope. How it feels is not reported.

### F-015 — Four fingers make the guide too fragile
- **Problem:** four slots in the guide tube leave too little wall beside the lug grooves of the collar.
- **Evidence:** `stated` by the maintainer; the model computes 1.17 mm at a slot with the lugs in the middle of the remaining wall, under `min_wall` 1.2 mm (`reasoned`, 2026-12-06).
- **Done:** three fingers, positions 0, 3 and 7 of 10. The lugs are placed from the widest strips of wall (`plan.lug_angles`).

### F-016 — A thin wall between two slots falls off as a loose shard
- **Problem:** with six rings, an entry slot of the collar came 0.10 mm from a finger slot: that wall was cut off the guide.
- **Evidence:** `observed` in the model, 2026-12-06.
- **Done:** check "The entry slots keep a wall from the finger slots"; the filter that drops tiny solids stays as a safeguard.

## Geometry and printing

### F-009 — A filled digit limits the depth of an engraving
- **Problem:** the first formula (opening = 2 x depth) described a line engraved along its centre. A filled digit is a pocket whose 45-degree flanks meet at half the stroke: the thinnest digit (the 3: 0.88 mm at 5 mm high) allows about 0.43 mm, not 0.6 mm.
- **Evidence:** `measured` 2026-12-05 (FreeCAD, shapely buffer of the glyphs).
- **Done:** `symbols.stem_ratio`, check "Engraved symbols keep their stem and depth". Later replaced on the cryptex by the round stroke font (F-012).

### F-011 — The staircase of an engraving has faces that look down
- **Problem:** a flank built as 0.1 mm slabs has walls that break the 45-degree rule.
- **Evidence:** `reasoned` 2026-12-05.
- **Done:** accepted only inside the glyph band and depth, one step deep (below the 0.15 mm layer: the slicer sees a slope).

### F-014 — Sharp corners of a digit leave small steep faces
- **Problem:** at the corners of 1, 3, 4, 5, 7 and 9 two strokes meet and leave small faces (0.03 to 0.22 mm2) up to 54.7 degrees from the vertical. A cone would give 45 degrees but needs a slow, fragile boolean.
- **Evidence:** `measured` 2026-12-05 (STL read back).
- **Done:** tolerated inside a symbol up to `printability.symbol_overhang_max` = 60 degrees; the 45-degree rule stands elsewhere.

### F-017 — A faceted cone is steeper than its profile
- **Problem:** a groove drawn at exactly 45 degrees measures 45.6 degrees on the mesh.
- **Evidence:** `measured` on the mesh.
- **Done:** `mechanism.groove_run_factor = 1.1`: the flanks are drawn a little shallower.

### F-018 — Play of the locked collar: a sign error
- **Problem:** the first print had 2.1 mm of axial play on the collar (1.02 mm on each side in the model): the groove width was computed with the wrong sign.
- **Evidence:** `measured` 2026-12-12 (collar on the guide alone).
- **Done:** `plan.groove_bottom` corrected, `collar.lug_axial_play = 0.2`, a build check measures the play. Only the collar had to be printed again.

### F-019 — Clearances felt loose on a test piece, fine on the box
- **Problem:** on test pieces 0.20 mm of rotation clearance felt much looser than 0.10 mm, and 0.25 mm of slide clearance too loose.
- **Evidence:** `observed` 2026-12-05 (an earlier, smaller design).
- **Done:** nothing: the complete cryptex works with 0.20 and 0.25. To measure again before changing them.

### F-020 — The code read backwards
- **Problem:** the code was counted from the base, while the digits are read from the handle: `1234` showed as `4321`.
- **Evidence:** `observed` by the maintainer, 2026-12-12.
- **Done:** `code.value` is written in reading order (`plan.reading_from_handle`), for each orientation of the symbols.

## FreeCAD traps

### F-010 — A 45-degree pocket from a glyph
- **Problem:** `Part::Extrusion` with `TaperAngle` gives a null shape on most digits, `makeOffset2D` fails on 2, 3, 5, 6, 8 and 9, and a loft between offset wires changes the edge count.
- **Evidence:** `observed` 2026-12-05.
- **Done:** 0.1 mm radial slabs cut from the glyph shrunk with `shapely` (present in FreeCAD's Python). Slabs must overlap by 0.02 mm; a slab face on the tangent plane of the cylinder makes an invalid cut; `removeSplitter` fails on the result; use `optimalBoundingBox`, the plain box is loose.

### F-012 — Cones and booleans are too slow for a stroke font
- **Problem:** the round stroke font made with cones and booleans took 84 s for one digit.
- **Evidence:** `measured` 2026-12-05.
- **Done:** planar polyhedra (V prism, mitred joints, 45-degree hip at each end, one closed solid per run): under 2 s per digit, and the depth is half the stroke everywhere. The capitals come from the Dominos project (DN-011 there).

### F-013 — Traps of the polyhedron cutter
- **Problem:** (1) a stroke wider than the tightest curve folds on itself and cuts nothing (tightest radius 0.65 to 1.22 mm at 5 mm high, so under about 1.05 mm of opening); (2) two points of a centre line closer than 0.03 mm give invalid faces; (3) faces made one by one need `sewShape()`, or a solid can come out inside out; (4) quads are cut as two triangles; (5) runs that meet at a corner have coinciding flanks.
- **Evidence:** `observed` 2026-12-05.
- **Done:** check "Round strokes keep their inner offset"; the runs of a glyph are cut with one multi-tool cut, nudged by microns on failure.

### F-021 — Distances on an engraved ring take hours
- **Problem:** the thousands of faces of the engraving make every distance measurement very slow.
- **Evidence:** `observed`, 2026-12-05.
- **Done:** distances are measured on the same ring without its engraving.

## Method: checks, tests, tools

### F-001 — A check that could not see its own test case
- **Problem:** the first overhang self-test flagged nothing: the "60-degree" triangle had a 30-degree normal, and a flipped triangle was taken for a ceiling.
- **Evidence:** `measured` 2026-12-05.
- **Done:** triangles built from explicit normals; unit tests and mutation `overhang-rule-blind`.

### F-002 — A lone face at the bottom is taken for the bed
- **Problem:** a test with a single ceiling at z = 5 passed.
- **Evidence:** `measured` 2026-12-05.
- **Done:** the bed height of the print orientation is given explicitly.

### F-003 — The copied library had a hidden dependency
- **Problem:** the text module of `cadlib` needs `pathplan.py`.
- **Evidence:** `measured` 2026-12-05 (canary probe `text_letters`).
- **Done:** copied with the library.

### F-006 — A mutation also trips the test of the mutations
- **Problem:** in the mutated copy the patch is already applied, so `test_the_patches_apply_exactly_once` fails too.
- **Evidence:** `observed` 2026-12-05.
- **Done:** harmless: a mutation is judged on the test it names only.

### F-007 — A clearance of 0.000 mm that was a wrong pose
- **Problem:** the container was placed handle-down inside the guide tube, its handle plate in the tube wall.
- **Evidence:** `measured` 2026-12-05.
- **Done:** it goes in the other way up; a mutation proves the clearance check can fail.

### F-008 — Numbers worked out by hand were wrong
- **Problem:** a table gave 8.6 mm for the side of a 16-sided polygon; the plan computes 6.87 mm.
- **Evidence:** `measured` 2026-12-05.
- **Done:** numbers quoted come from `model/plan.py`, with a unit test.

### F-022 — Tests that depended on the maintainer's taste
- **Problem:** changing the size, orientation and stroke of the symbols in the parameter file broke tests and a mutation.
- **Evidence:** `observed` 2026-12-06.
- **Done:** those tests set the values they rely on.

### F-023 — A hand-drawn drawing does not follow the model
- **Problem:** after the change to three fingers, the dimension drawing still showed four, and the digit of the marks drawing was in the wrong orientation.
- **Evidence:** `observed` 2026-12-12.
- **Done:** both redrawn. `tools/draw_dimensions.py` and `tools/draw_marks.py` are schematics: check them after a change of design.

### F-024 — Two builds give the same parts, not the same bytes
- **Problem:** the archive built on GitHub differs from the local one.
- **Evidence:** `measured` 2026-12-12: STEP files differ by their date stamp, two STL files by the split of a few flat faces (same vertices, area and volume).
- **Done:** nothing to fix; compare geometry, not bytes.

### F-025 — A check that passed without the feature
- **Problem:** the maker mark and the version were in the parameters but no part carried them; the check read the text of `VERSION` only, so it passed.
- **Evidence:** `observed` by the maintainer, 2026-12-12.
- **Done:** the mark is cut under the base of the guide; a build check probes the groove under every stroke and fails on a guide built without the cut.
