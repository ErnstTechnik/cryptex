# Dimensions

Generated with the build. **configured** = read from the parameter file (with its tag); **derived** = computed from the configured ones. Millimetres unless stated.


## Overall

| Dimension | Value | Kind | Source |
|---|---:|---|---|
| Total height, assembled (to the top of the handle) | 64.3 mm | derived | base + guide + gap + handle plate |
| Height of the guide with its base (plan total height) | 60 mm | derived | base + park + rings + collar |
| Total diameter (ends: base and handle) | 49 mm | derived | outer diameter + core.plate_extra |
| Outer diameter of the rings | 45 mm | derived | cavity + 2 x (container wall + clearances + guide wall + code ring wall + ring wall) |
| Number of rings | 4 | configured | wheels.count [stated] |
| Number of positions (symbols) | 10 | derived | len(wheels.symbols) |
| Combinations | 10000 | derived | positions ^ rings |

## Inner space (cavity)

| Dimension | Value | Kind | Source |
|---|---:|---|---|
| Inner diameter | 20 mm | configured | wheels.cavity_diameter [stated] |
| Inner height | 56 mm | derived | container length - handle floor |
| Inner volume (cylinder) | 17.59 cm3 | derived | pi r^2 h |

## Parts: heights

| Dimension | Value | Kind | Source |
|---|---:|---|---|
| Base of the guide | 12 mm | derived | ends.wall + ends.depth |
| Base floor | 4 mm | configured | ends.wall [stated] |
| Base recess depth | 8 mm | configured | ends.depth [stated] |
| Guide tube above its plate | 48 mm | derived | park + rings + collar |
| Container (with its handle) | 60 mm | derived | guide + recess + floor |
| Handle with its rim | 12 mm | derived | ends.wall + rim |

## Rings

| Dimension | Value | Kind | Source |
|---|---:|---|---|
| Ring width (axial) | 9.7 mm | configured | wheels.width [stated] |
| Gap between rings | 0.3 mm | configured | wheels.gap [stated] |
| Ring pitch | 10 mm | derived | width + gap |
| Height of the stack of rings | 39.7 mm | derived | count x width + (count - 1) x gap |
| Code ring width (axial) | 8.5 mm | derived | width - lip |
| Symbol ring wall | 2.4 mm | configured | wheels.wall [assumed] |
| Code ring wall | 4.65 mm | configured | wheels.code_ring_wall [assumed] |
| Floor (lip) of the symbol ring | 1.2 mm | configured | wheels.lip_thickness [assumed] |
| Labyrinth ridge | 1 mm | configured | wheels.labyrinth [assumed] |

## Radial stack (diameters)

| Dimension | Value | Kind | Source |
|---|---:|---|---|
| Container, inner (cavity) | 20 mm | derived | radial_stack: cavity_r |
| Container, outer | 24 mm | derived | radial_stack: container_outer_r |
| Guide tube, inner | 24.5 mm | derived | radial_stack: guide_inner_r |
| Guide tube, outer | 30.5 mm | derived | radial_stack: guide_outer_r |
| Code ring, bore | 30.9 mm | derived | radial_stack: code_ring_inner_r |
| Symbol ring, bore (circumradius of the polygon x 2) | 40.2 mm | derived | radial_stack: symbol_ring_inner_r |
| Symbol ring, outer | 45 mm | derived | radial_stack: ring_outer_r |
| Collar | 45.8 mm | derived | plan.collar_radius |
| Container wall | 2 mm | configured | container.wall [assumed] |
| Guide tube wall | 3 mm | configured | core.wall [stated] |
| Rotation clearance (rings) | 0.2 mm | configured | mechanism.rotation_clearance [TBC] |
| Slide clearance (container) | 0.25 mm | configured | mechanism.slide_clearance [TBC] |

## Symbols

| Dimension | Value | Kind | Source |
|---|---:|---|---|
| Symbol size, share of the room on the face (limiting direction) | 0.75 | configured | symbols.fill [assumed] |
| Aspect (width / height) | 0.75 | configured | symbols.aspect [assumed] |
| Symbol height (ink) | 7.7 mm | derived | fill x the largest height the face allows (plan.symbol_height) |
| Symbol width | 5.77 mm | derived | height x aspect |
| Orientation | horizontal_clockwise | configured | symbols.orientation [stated] |
| Stroke width (V groove opening) | 1.5 mm | configured | symbols.stroke_width [stated] |
| Stroke depth (45 degrees) | 0.75 mm | derived | stroke_width / 2 |
| Margin between symbols | 1 mm | configured | symbols.margin [assumed] |
| Room along the circumference: needed | 8.7 mm | derived | extent + margin |
| Room along the circumference: available | 15.14 mm | derived | side of the flat (polygon) or arc pitch (round) |
| Share of the circumferential room used | 57.46 % | derived | needed / available |
| Room along the axis: needed | 7.77 mm | derived | extent + 2 x margin |
| Room along the axis: available | 9.7 mm | derived | wheels.width |
| Share of the axial room used | 80.15 % | derived | needed / available |

## Faces (polygon)

| Dimension | Value | Kind | Source |
|---|---:|---|---|
| Surface | polygon | configured | symbols.surface [stated] |
| Number of faces | 10 | derived | one per symbol |
| Side of a face | 12.42 mm | derived | 2 R sin(pi / n), R = symbol ring bore |
| Side of a flat of the symbol ring (outside) | 15.14 mm | derived | 2 R sin(pi / n), R = ends radius |
| Distance of a flat from the axis | 23.3 mm | derived | R cos(pi / n) |
| Sagitta (corner to middle of a side) of the code ring | 0.98 mm | derived | R (1 - cos(pi / n)) |
| Angle between two positions | 36 deg | derived | 360 / n |

## Mechanism and marks

| Dimension | Value | Kind | Source |
|---|---:|---|---|
| Groove depth in the code ring (notch depth) | 2 mm | configured | mechanism.notch_depth [assumed] |
| Rail width | 3 mm | configured | mechanism.rail_width [assumed] |
| Finger tip | 0.4 mm | configured | mechanism.finger_tip [assumed] |
| Notch clearance | 0.25 mm | configured | mechanism.notch_clearance [TBC] |
| Line width between symbols | 0.8 mm | configured | symbols.line_width [assumed] |
| Arrow margin | 2 mm | configured | marks.arrow_margin [stated] |
| Arrow length | 8 mm | derived | base height - 2 x margin |
| Dimple width | 0.8 mm | configured | marks.dimple_width [stated] |
| Dimple depth | 0.4 mm | derived | width / 2 |
| Collar height | 8 mm | configured | collar.height [assumed] |
