# Printing and assembly

## Print
The parts were designed for FDM with a **0.4 mm nozzle** and **0.15 mm layers**, on a Prusa MK3S+. **No supports**: every overhang is at most 45 degrees, except small tips inside the engraved symbols and arrows (up to 60 degrees).

The settings used for the printed and working cryptex:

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

- Load each STL as it is: it already lies on its printing face.
- Parts: `Guide`, `Container`, `Collar`, **four** `Symbol_ring`, and `Code_1` to `Code_4`.
- **The four code rings are all different**: each has its own traps. Print one of each, not four times the same file.
- Do not scale: the clearances do not scale. To change the size, change the parameters and build again.
- The fits (rotation of the rings, slide of the container) depend on your printer and material. If a part binds or rattles, change the clearance in your parameter file rather than sanding every part.

## Know the parts
- The **guide** has a base plate with an arrow engraved on its rim, and three slots.
- Each **symbol ring** has a floor on one side and holds a **code ring**.
- Each **code ring** has a small **dimple** on its top face. It is the mark of the code.
- Inside a code ring, the notches that go right through are the real gates. The **traps** are the short notches: they open on the bottom face, the side without the dimple, and stop part way up. They make a wrong code feel almost right.
- The **collar** has three lugs inside and teeth on top.
- The **container** has fingers along its sides and a handle with teeth and an arrow.

## Choose your code
The code is set here, with the files as they are: no new print.

1. Put each code ring into a symbol ring with **the traps down** (towards the floor of the symbol ring, itself down): the **dimple is then up**.
2. Turn it before pushing it in so that **the dimple is under the symbol you want** for that ring.
3. Write your code down **as you will read it**. With the default symbols (`horizontal_clockwise`), the digits are upright when the base is on your **right**: the code then reads left to right from the handle to the base. So the first symbol of your code belongs to the ring nearest the collar, the last one to the ring against the base.

The four code rings differ only by their traps: any of them can go at any level, with any symbol. Upside down, a ring would lose its code mark and its traps would not work as intended.

## Assemble
1. Stand the guide on its base.
2. Slide the four rings onto the tube, floor down and dimple up, in the order of your code, the first one against the base.
3. Fit the **collar**: put its lugs into the three entry slots at the top of the tube, push down, then turn **clockwise seen from above** until it stops (about a sixth of a turn). The lugs are not evenly spaced, so it goes on one way only.
4. Turn every ring until its code symbol is in line with the **arrow** of the base.
5. Put what you want to keep in the container, and slide it into the guide, its arrow in line with that of the base. It goes in one way only. It cannot close on a collar that is not locked.
6. Turn the rings to scramble them.

## Open and close
- **Open:** set the code in line with the arrow, then pull the handle.
- **Close:** set the code, push the container home, scramble.

## Change the code
Open the box and take out the container. Turn the collar anticlockwise and lift it off, slide the rings off, push each code ring out of its symbol ring, put it back with the dimple under the new symbol, and assemble again.

**Keep your code somewhere safe.** If you forget it with the box closed, the collar cannot be removed.
