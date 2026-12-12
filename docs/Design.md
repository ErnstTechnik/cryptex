# Design and trials

How the cryptex works, what was tried and dropped on the way, and what has been measured. Every value of the default design is in [`Dimensions.md`](Dimensions.md). A statement is `measured` (with a caliper), `observed` (seen or felt on a print) or `reasoned` (worked out, not printed).

## How it works
From the outside in, at each level:

1. the **symbol ring**, the outer ring that you turn;
2. the **code ring**, held inside it in one of as many positions as there are symbols;
3. the **guide tube** with its base, with three slots along the axis;
4. the **container**, hollow, with a finger in each slot and one finger per ring level.

Each code ring has a circular groove in its bore: the fingers stand in it, so the ring turns freely while it holds the container. It also has three **gates**, axial notches through the ring. When the gates of every ring are on the slots, all the fingers can pass and the container slides out.

**The code is chosen at assembly.** The code ring is a polygon with one side per symbol, so it can be set in its symbol ring in ten positions. A dimple marks it: the symbol above the dimple is the symbol of that ring.

**Three fingers, unevenly spaced** (positions 0, 3 and 7 of 10): on any wrong position of a ring, at most two of them find a gate, so at least one is stopped. `reasoned`, and checked by the build.

**False notches (traps).** Each code ring also has two short notches that do not go through. A finger can enter one a little, which makes a wrong position feel almost right. Each ring has its own pair, chosen so that no wrong turn lets all the fingers in.

**The collar** holds the rings on the guide with three bayonet lugs, placed in the middle of the widest strips of wall between the slots. The lugs are not evenly spaced, so it closes in one orientation only. While the box is closed, the container locks it: its fingers stand in notches of the collar and teeth under the handle mesh with teeth on the collar.

**The mark** (`© ERNST TECHNIK` and the version) is engraved under the base.

**Small gaps between the rings** carry a ridge and a groove, so that a thin blade cannot be slid in to feel for the gates.

It is a puzzle, not a lock: with patience the rings can be felt out one by one.

![Sections of the assembly: along the axis, and across at the level of the collar lugs](images/assembly-section.png)

Left, a section along the axis; right, across the lugs of the collar. Grey: guide. Green: rings. Red: container. Purple: collar. Dimensions in millimetres. The release also holds the assembly as a FreeCAD file (made with FreeCAD 1.1.4).

## Tried and dropped
| Idea | Why it was dropped |
|---|---|
| The rail on the central core, the rings turning on the same core | Nothing could slide, so nothing was locked. Hence the third layer, the container. `reasoned` |
| A screwed collar, then a flared neck | The bayonet was preferred: it stops at a fixed angle, which the collar needs. `reasoned` |
| A shallow decoy, in depth | It gives no play: the finger stops on the face of the ring. A decoy is short along the axis instead. `reasoned` |
| A visible octagon with the digits on its flats | It limits the set to eight symbols. |
| Four fingers at each level | Tried, then dropped for three: the four slots make the guide too fragile (the maintainer). The model agrees: with the lugs in the middle of the remaining wall, 1.17 mm is left at a slot, under the 1.2 mm minimum. `reasoned` |
| Dimensions entered as two diameters | The clearances and minimum walls do not scale: the thicknesses are entered and the outer diameter follows. |

## What was measured and seen
**Test pieces** (an earlier size, 40 mm rings, PET, MK3S+):

| What | Model | Printed |
|---|---:|---:|
| Guide tube, outer diameter | 28.4 mm | 28.2 mm `measured` |
| Guide tube, inner diameter | 24.4 mm | 24.3 mm `measured` |
| Container, outer diameter | 23.9 mm | 23.6 mm `measured` |
| Ring bore | 28.6 mm | 28.3 mm `measured` |
| Ring bore | 28.8 mm | 28.6 mm `measured` |

- A ring with 0.10 mm of radial clearance turned freely with a little play; with 0.20 mm it was much looser. A container with 0.25 mm of clearance slid freely and was judged too loose. `observed`
- Engraved round-font digits, 1.00 mm wide and 0.50 mm deep, are clearly legible. `observed`

**The complete cryptex**:

- It works as expected. `observed` It is built with 0.20 mm of rotation clearance and 0.25 mm of slide clearance, in spite of the test pieces above: smaller values have not been tried on it.
- First print: the locked collar had 2.1 mm of play along the axis, `measured`, from a sign error in the model. Corrected to 0.2 mm on each side; the new collar has little play, enough to work. `observed`
- The first assembly model showed the code backwards (`4321` for `1234`); the code is now written in the order it is read. `observed`

## Not tried
- The mark engraved under the base: modelled, not printed.
- Other sizes, numbers of rings or symbol sets than the default: they pass the same checks, but have not been printed.
- Other printers, nozzles or materials.
- A detent or a ratchet to index the rings: there is none.
- Wear over a long time.
