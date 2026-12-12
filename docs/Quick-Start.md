# Quick start: generate the parts

## What you need
- **FreeCAD** used without its interface. Tested with **FreeCAD 1.1.4** (snap, command `freecad.cmd`) on Linux; other versions and systems are not tested.
- **Python 3.11 or newer**. No Python package to install.
- CMake and Ninja are only needed to run the tests through CMake.

If your FreeCAD command has another name or place, say so in the environment:

```bash
export FREECAD_CMD=/path/to/freecadcmd
```

A snap FreeCAD cannot read `/tmp` or hidden folders: keep the repository, and the output folder, in an ordinary folder.

## Build the default cryptex
From the root of the repository:

```bash
python3 tools/build.py
```

It takes from one to a few minutes (it runs one FreeCAD per processor). It ends with a summary such as `SUMMARY 8 parts, 70 checks, 0 FAIL`. **Do not print if a line says `FAIL`.**


## What you get, in `out/cryptex/`
| File | What it is | Print |
|---|---|---|
| `Guide.stl` | base plate and slotted tube | 1 |
| `Container.stl` | the box itself, with its handle | 1 |
| `Collar.stl` | bayonet collar that holds the rings | 1 |
| `Symbol_ring.stl` | the outer ring with the symbols | **4** (one per ring) |
| `Code_1.stl` … `Code_4.stl` | the inner rings, **all different** (each has its own traps) | 1 of each |
| `*.step` | the same parts, to edit in a CAD | |
| `Cryptex_Assembly.FCStd`, `.step` | the assembled box, open position | |
| `assembly_section.png` | a section, to see how it fits | |
| `Dimensions.md` | every dimension of what you have just built | |
| `report.json` | the result of every check | |

The STL files are already in their printing position. Continue with [Printing and assembly](Assembly.md), which gives the print settings.

## Change the design
Do not edit `model/parameters.toml`: copy it, and edit your copy.

```bash
cp model/parameters.toml model/parameters_usr.toml
```

```bash
python3 tools/build.py --params model/parameters_usr.toml --out out/mine
```

`model/parameters_usr.toml` is yours: keep it out of version control if it holds your own code. Some useful values:

| Parameter | What it changes | Default |
|---|---|---|
| `wheels.cavity_diameter` | inner diameter; the outer diameter follows | 20 mm |
| `wheels.width` | height of a ring, and so of the box | 9.7 mm |
| `wheels.count` | number of rings, 3 to 8 (`code.value` needs as many symbols) | 4 |
| `code.value` | code of the assembled model, written as you read it (the real code is set at assembly) | `1234` |
| `wheels.symbols` | the symbol set | `"0123456789"` |
| `symbols.fill` | size of the symbols, as a share of the face | 0.75 |
| `symbols.orientation` | how the symbols stand on the ring | `horizontal_clockwise` |
| `symbols.stroke_width` | width of the engraved line | 1.5 mm |
| `collar.lug_axial_play` | play of the locked collar along the axis, each side | 0.2 mm |
| `mechanism.*_clearance` | fits between moving parts (depend on your printer) | see the file |

One value can also be tried without a file: `--set wheels.cavity_diameter=25.0`.

**Only the default design has been printed.** Other values pass through the same checks, but a passing check is not a print: the combinations of values are too many to have all been tried. Changing the symbol set or the finger pattern also changes what the checks can accept; read their messages, they name the value to change.

## Check without building
The design rules that need no FreeCAD run in a second:

```bash
python3 model/checks.py --params model/parameters_usr.toml
```

A `WARN` about values that wait for a measure is expected: the clearances have not been confirmed on test pieces.

## Tests (for contributors)
```bash
python3 -m unittest discover -s tests
```

```bash
python3 tools/mutate.py
```

The second one breaks the design on purpose, in a copy, and requires the checks to notice. The tests and the mutations always use `model/parameters.toml`.
