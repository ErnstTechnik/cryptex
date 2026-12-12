# Cryptex (parametric)

A 3D-printed **combination box** (a cryptex): four rings carrying symbols turn on a central guide, and the box opens only when every ring shows the code. Every part is **generated** from one parameter file by scripts that drive FreeCAD without its interface, so you can change the size, the number of rings, the symbols or the cavity and build your own.

- **No supports**, no glue, no screws, no springs: a bayonet collar holds the rings.
- **Choose your code when you assemble**, not when you print: the same files give any of the 10 000 combinations, and you can change it later.
- Default design: 49 mm across, 64 mm high, a cavity of 20 mm diameter and 56 mm height.

It is a toy and a puzzle box, **not a lock**: it protects nothing against a determined person.

**Version 1.0.0.** Printed and working (one maintainer, one printer). Made with the assistance of Claude.

<p>
<img src="docs/images/photo-closed.jpg" width="49%" alt="The closed cryptex, its four rings showing 0 1 2 3 in line with the arrows">
<img src="docs/images/photo-standing.jpg" width="30%" alt="The cryptex standing on one end">
</p>

The model in FreeCAD, open on the default code `1234` (read from the handle, red, to the base, grey):

<img src="docs/images/model-freecad.png" width="60%" alt="The assembled model in FreeCAD: the rings read 1 2 3 4 from the handle to the base">

The parts on the bed of the printer, all printed without supports:

<img src="docs/images/photo-parts.jpg" width="60%" alt="Guide, container, collar, four code rings and four symbol rings on a Prusa bed">

## Start here
| You want to | Read |
|---|---|
| print it as it is | the files of the [latest release](https://github.com/ErnstTechnik/cryptex/releases/latest) |
| generate the STL files, with your own dimensions or not | [Quick start](docs/Quick-Start.md) |
| print, assemble, set the code | [Printing and assembly](docs/Assembly.md) |
| know every dimension of the default design | [`docs/Dimensions.md`](docs/Dimensions.md) |
| understand how it works and what was tried | [Design and trials](docs/Design.md) |

## Dimensions and marks
Which parameter is which dimension ([every value](docs/Dimensions.md)):

[![Schematic sections with the name of the parameter behind each dimension](docs/images/dimensions.svg)](docs/images/dimensions.svg)

The engraved symbols, lines, arrows and dimples:

[![Schematic of the grooves, the symbols, the arrow and the dimple, with their parameters](docs/images/marks.svg)](docs/images/marks.svg)

## What is in this repository
| | |
|---|---|
| [`model/parameters.toml`](model/parameters.toml) | every driving dimension, written once, each tagged with where it comes from |
| `model/` | the plan (pure Python), the checks, the FreeCAD parts |
| [`tools/`](tools/README.md) | build, dimension report, drawings, mutation testing of the checks |
| [`requirements/`](requirements/README.md) | requirements, register of details, glossary |
| `tests/` | unit tests of the plan and the checks |
| `lib/cadlib/` | generic FreeCAD helpers |

## Licences
CC BY-SA 4.0 for models and documents, GPL-3.0-or-later for scripts: see [`LICENSE.md`](LICENSE.md). Copyright `ErnstTechnik`.
