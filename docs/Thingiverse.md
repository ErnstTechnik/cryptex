# Parametric cryptex (combination puzzle box)

A small cryptex: four rings of digits turn on a central guide, and the box opens only when every ring shows your code. Inside, a cavity of 20 mm diameter and 56 mm height for a note or a small object.

- **No supports, no glue, no screws, no springs.**
- **You choose the code when you assemble it**, and you can change it later: 10 000 combinations from the same files.
- The collar locks with a bayonet; the closed box holds it in place.
- False notches in the inner rings make a wrong code feel almost right.
- Size: 49 mm across, 64 mm high.

It is a toy, **not a lock**: it protects nothing against a determined person.

## Print
The STL files already lie on their printing face; do not scale them. Settings used for the printed cryptex:

| Setting | Value |
|---|---|
| Printer, nozzle | Prusa MK3S+, 0.4 mm |
| Layer height | 0.15 mm, first layer 0.2 mm |
| Material | PET recycled from water bottles, 1.75 mm filament |
| Perimeters | 6 |
| Top and bottom layers | 6 and 6 |
| Infill | 20 %, gyroid |
| Supports, brim | none, none |
| Nozzle temperature | 265 °C first layer, then 260 °C (limits stringing) |
| Retraction | 1.5 mm at 35 mm/s, Z lift 0.2 mm |
| Extrusion multiplier | 1.15, **specific to this filament**: use your own |

The temperatures, the retraction and above all the multiplier belong to this home-made filament. With another material, start from your usual profile and keep the perimeters, the layers and the infill.


| File | Copies |
|---|---|
| Guide, Container, Collar | 1 of each |
| Symbol_ring | **4** |
| Code_1, Code_2, Code_3, Code_4 | 1 of each (they are all different: each has its own traps) |

## Assemble
1. Put each code ring into a symbol ring, **traps down, dimple up**, turned so that the dimple is under the symbol of your code. Write the code down as you will read it: from the handle to the base.
2. Stand the guide on its base and slide the rings on, floor down. The first symbol of your code belongs to the top ring.
3. Fit the collar into its slots, push down, turn clockwise until it stops.
4. Set the code in line with the arrows, slide the container in, then scramble.

The full notice is in the archive (`docs/Assembly.md`).

## Look inside
`cryptex-…-assembly.FCStd` is the assembled cryptex, to open in FreeCAD 1.1.4. It shows the parts as solids; to change a dimension, edit the parameters and build again.

## Make your own
Every part is generated with FreeCAD from one parameter file: cavity, ring width, number of rings, symbols and more. Sources: https://github.com/ErnstTechnik/cryptex

Designed by ErnstTechnik, made with the assistance of Claude. Models: CC BY-SA 4.0. Scripts: GPL-3.0-or-later.
