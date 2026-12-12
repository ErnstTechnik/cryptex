#!/usr/bin/env python3
"""Draws docs/images/dimensions.svg: the dimensions of model/parameters.toml on a half-section and a cross-section of the cryptex.

The drawing is a schematic of the default design (three rings, to keep it short), not generated from the current values: it shows WHICH
parameter is which dimension. Derived values (plan.py) are drawn dashed. Run: python3 tools/draw_dimensions.py
"""
import argparse
import math
import os

argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()    # -h: the usage; no other option
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "images", "dimensions.svg")

W, H = 1500, 1640
S = 12.0                       # px per mm, both views
out = []


def add(s):
    out.append(s)


def txt(x, y, s, size=13, anchor="start", cls="k", rot=None):
    t = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot is not None else ""
    add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" class="{cls}"{t}>{s}</text>')


def line(x1, y1, x2, y2, cls="d"):
    add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{cls}"/>')


def arrow(x1, y1, x2, y2):
    """Dimension line with an arrowhead at both ends."""
    line(x1, y1, x2, y2, "d")
    a = math.atan2(y2 - y1, x2 - x1)
    for (x, y, sgn) in ((x1, y1, 1), (x2, y2, -1)):
        for da in (0.35, -0.35):
            add(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x + sgn * 9 * math.cos(a + da):.1f}" y2="{y + sgn * 9 * math.sin(a + da):.1f}" class="d"/>')


# ------------------------------------------------------------------------------------------------ view 1: half-section along the axis
X0, YA = 300.0, 440.0           # origin (x = 0 at the free face of the base) and the axis line
def P(x, r):
    return X0 + x * S, YA - r * S


def rect(x1, x2, r1, r2, fill, cls="o", dash=False):
    (a, b), (c, d) = P(x1, r2), P(x2, r1)
    add(f'<rect x="{a:.1f}" y="{b:.1f}" width="{c - a:.1f}" height="{d - b:.1f}" fill="{fill}" class="{cls}"/>')


def poly(pts, fill, cls="o"):
    add('<polygon points="' + " ".join(f"{P(x, r)[0]:.1f},{P(x, r)[1]:.1f}" for x, r in pts) + f'" fill="{fill}" class="{cls}"/>')


GREY, YEL, GRN, RED, PUR = "#c9ccd1", "#f6e27a", "#9fd6a0", "#e99a92", "#c7a6df"
# default design, in mm
cav_r, cont_r, g_in, g_out, c_in, s_in, r_out, ends_r = 10.0, 12.0, 12.25, 15.25, 15.45, 20.1, 22.5, 24.5
base_h, gap, width, count = 12.0, 0.3, 9.7, 3
wall_end, depth, collar_h = 4.0, 8.0, 8.0
z_rings = [base_h + gap + i * (width + gap) for i in range(count)]
tube_top = z_rings[-1] + width + gap + collar_h
handle_x0, handle_x1 = tube_top - collar_h, tube_top - collar_h + 12.0
collar_r, skirt_in = 22.9, 23.2

# base of the guide: floor + recess, tube above
rect(0, wall_end, 0, ends_r, GREY)
rect(wall_end, base_h, g_in, ends_r, GREY)
rect(base_h, tube_top, g_in, g_out, GREY)
# container: tube from the recess floor to the handle plate
rect(wall_end + 0.3, handle_x1 - wall_end, cav_r, cont_r, RED)
# rings
for z in z_rings:
    rect(z, z + width, s_in, r_out, YEL)
    rect(z + 1.2, z + width, c_in, s_in, GRN)          # code ring on the floor (lip) of the symbol ring
    rect(z, z + 1.2, c_in + 1.0, s_in, YEL)
# collar
rect(tube_top - collar_h, tube_top, g_out, collar_r, PUR)
# handle: plate and rim
rect(handle_x1 - wall_end, handle_x1, 0, ends_r, RED)
rect(handle_x0, handle_x1 - wall_end, skirt_in, ends_r, RED)
# axis and the finger (bar + tooth) in the first ring
line(*P(-6, 0), *P(handle_x1 + 6, 0), "ax")
fz = z_rings[0] + (width + 1.2) / 2
add(f'<polygon points="{P(fz - 2.2, g_in)[0]:.1f},{P(fz - 2.2, g_in)[1]:.1f} {P(fz + 2.2, g_in)[0]:.1f},{P(fz + 2.2, g_in)[1]:.1f} '
    f'{P(fz + 2.2, g_out)[0]:.1f},{P(fz + 2.2, g_out)[1]:.1f} {P(fz + 0.2, c_in + 2.0)[0]:.1f},{P(fz + 0.2, c_in + 2.0)[1]:.1f} '
    f'{P(fz - 0.2, c_in + 2.0)[0]:.1f},{P(fz - 0.2, c_in + 2.0)[1]:.1f} {P(fz - 2.2, g_out)[0]:.1f},{P(fz - 2.2, g_out)[1]:.1f}" fill="{RED}" class="o"/>')

txt(X0 - 40, 30, "Half-section along the axis (schematic, 3 rings drawn; closed position)", 17, cls="t")

# axial dimensions below the axis
def adim(x1, x2, y, label, cls="k", below=False):
    xa, xb = P(x1, 0)[0], P(x2, 0)[0]
    line(xa, YA + 6, xa, y + 6, "e"), line(xb, YA + 6, xb, y + 6, "e")
    arrow(xa, y, xb, y)
    txt((xa + xb) / 2, y + (18 if below else -6), label, 12, "middle", cls)


adim(0, wall_end, YA + 40, "ends.wall", below=True)
adim(wall_end, base_h, YA + 40, "ends.depth")
adim(0, base_h, YA + 82, "base height", "kd")
adim(base_h, z_rings[0], YA + 40, "")
txt(P(base_h + gap / 2, 0)[0], YA + 60, "wheels.gap", 12, "middle")
adim(z_rings[0], z_rings[0] + width, YA + 40, "wheels.width")
adim(z_rings[1] - gap, z_rings[1], YA + 40, "")
adim(z_rings[0], z_rings[1], YA + 82, "ring pitch", "kd")
adim(tube_top - collar_h, tube_top, YA + 40, "collar.height")
adim(handle_x0, handle_x1 - wall_end, YA + 82, "rim", "kd")
adim(handle_x1 - wall_end, handle_x1, YA + 82, "ends.wall", below=True)
adim(0, handle_x1, YA + 124, "total height (derived)", "kd")
adim(wall_end + 0.3, handle_x1, YA + 160, "container length (derived)", "kd")
for i, t in enumerate(("base height = ends.wall + ends.depth", "ring pitch = wheels.width + wheels.gap",
                       "rim = collar.height (hangs over the collar), handle = ends.wall + collar.height",
                       "container length = guide height + ends.depth + ends.wall; guide height = gap + rings + collar.height")):
    txt(60, YA + 200 + i * 18, t, 12, "start", "kd")

# radial dimensions at the left (diameters shown as radii from the axis)
def rdim(r1, r2, x, label, side="l"):
    ya, yb = P(0, r1)[1], P(0, r2)[1]
    xl = P(x, 0)[0]
    arrow(xl, ya, xl, yb)
    txt(xl - 6 if side == "l" else xl + 6, (ya + yb) / 2 + 4, label, 12, "end" if side == "l" else "start", "k", None)


for r1, r2, x, lab in ((0, cav_r, -2.0, "cavity_diameter / 2"), (0, r_out, -5.2, "outer diameter / 2 (derived)"), (0, ends_r, -8.4, "(outer diameter + core.plate_extra) / 2")):
    ya, yb = P(0, r1)[1], P(0, r2)[1]
    xl = P(x, 0)[0]
    line(P(0 if x < 0 else 0, r2)[0] - 4, yb, xl - 3, yb, "e")
    arrow(xl, ya, xl, yb)
    txt(xl - 6, (ya + yb) / 2, lab, 12, "middle", "k", rot=-90)

notes = []
def mark(x, r, label, cls="k", dx=0, dy=0):
    n = len(notes) + 1
    px, py = P(x, r)
    add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.5" class="pt"/>')
    tx, ty = px + dx, py + dy
    line(px, py, tx, ty, "e")
    add(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="9" fill="#fff" class="d"/>')
    txt(tx, ty + 4, str(n), 11, "middle", "k")
    notes.append((n, label, cls))


mark(20.0, (cont_r + g_in) / 2, "mechanism.slide_clearance: container in the guide bore", dx=-30, dy=-150)
mark(30.0, cont_r - 1.0, "container.wall", dx=0, dy=80)
mark(28.0, (g_in + g_out) / 2 + 0.5, "core.wall: slotted guide tube", dx=30, dy=-170)
mark(z_rings[1] + 3, (c_in + s_in) / 2, "wheels.code_ring_wall: code ring wall", "k", dx=0, dy=-120)
mark(z_rings[1] + 6, (s_in + r_out) / 2, "wheels.wall: symbol ring wall", dx=20, dy=-95)
mark(z_rings[0] + 0.6, (c_in + 1.0 + s_in) / 2 + 1.5, "wheels.lip_thickness: floor of the symbol ring under the code ring", dx=-40, dy=-95)
mark(z_rings[2] - 0.2, g_out + 0.2, "mechanism.rotation_clearance: ring bore / guide tube", dx=0, dy=60)
mark(fz, c_in + 1.5, "mechanism.notch_depth: finger (bar + 45-degree tooth) into the gate", dx=-55, dy=-115)
mark(tube_top - 3, (g_out + collar_r) / 2, "collar: height, lugs, lug_arc, entry_arc, turn, rise, lug_depth, lug_tip, lug_axial_play (bayonet), teeth, teeth_margin", dx=40, dy=-80)
mark(handle_x0 + 3, (skirt_in + ends_r) / 2, "container.skirt_wall: rim of the handle", dx=-20, dy=-35)
mark(handle_x0 + 1.0, collar_r + 0.15, "container.skirt_clearance: rim / collar", dx=110, dy=-55)
mark(2.0, (g_in + ends_r) / 2, "core.plate_extra: base diameter over the outer diameter; container.handle_extra: same, handle", dx=-30, dy=-90)
for i, (n, label, cls) in enumerate(notes):
    y = YA + 290 + (i % 6) * 18
    x = 60 if i < 6 else 780
    add(f'<circle cx="{x}" cy="{y - 4}" r="8" fill="#fff" class="d"/>')
    txt(x, y, str(n), 11, "middle", "k")
    txt(x + 16, y, label, 12, "start", cls)

# ------------------------------------------------------------------------------------------------ view 2: cross-section through a ring
CX, CY = 480.0, 1250.0
def C(r, a_deg):
    a = math.radians(a_deg)
    return CX + r * S * math.cos(a), CY - r * S * math.sin(a)


def circ(r, cls="o", fill="none"):
    add(f'<circle cx="{CX}" cy="{CY}" r="{r * S:.1f}" fill="{fill}" class="{cls}"/>')


N = 10
add(f'<circle cx="{CX}" cy="{CY}" r="{ends_r * S:.1f}" class="dd" fill="none"/>')
# symbol ring: regular polygon of N sides, circumradius = ends radius, flats centred on the symbol angles
pts = []
for k in range(N):
    for a in (k * 36 + 18 - 18, ):
        pass
poly_r = ends_r
add('<polygon points="' + " ".join("%.1f,%.1f" % C(poly_r, 36 * k + 18) for k in range(N)) + f'" fill="{YEL}" class="o"/>')
circ(s_in, "o", GRN)
circ(c_in, "o", "#ffffff")
circ(g_out, "o", GREY)
circ(g_in, "o", "#ffffff")
circ(cont_r, "o", RED)
circ(cav_r, "o", "#ffffff")
add(f'<circle cx="{CX}" cy="{CY}" r="{r_out * S:.1f}" class="dd" fill="none"/>')
# the three fingers (pattern 0,3,7) with gates in the code ring
for pos in (0, 3, 7):
    a = pos * 36
    hw = 1.5
    pts = [C(g_in - 0.0, a - math.degrees(hw / g_in)), C(c_in + 2.0, a - math.degrees(hw / (c_in + 2.0))),
           C(c_in + 2.0, a + math.degrees(hw / (c_in + 2.0))), C(g_in, a + math.degrees(hw / g_in))]
    add('<polygon points="' + " ".join("%.1f,%.1f" % q for q in pts) + f'" fill="{RED}" class="o"/>')
txt(CX + 200, 880, "Cross-section through a ring (schematic, finger pattern 0, 3, 7 of 10)", 17, "middle", "t")

# labelled radial ladder: leader from the layer to a column on the right
LX = CX + 360
layers = [
    ("wheels.cavity_diameter / 2", 0.0, cav_r, "k", 0),
    ("container.wall", cav_r, cont_r, "k", 1),
    ("mechanism.slide_clearance", cont_r, g_in, "k", 2),
    ("core.wall (slotted guide tube)", g_in, g_out, "k", 3),
    ("mechanism.rotation_clearance", g_out, c_in, "k", 4),
    ("wheels.code_ring_wall (code ring)", c_in, s_in, "k", 5),
    ("wheels.wall (symbol ring)", s_in, r_out, "k", 6),
    ("outer diameter / 2 (derived), ends: + core.plate_extra / 2", r_out, ends_r, "k", 7),
]
XE = CX + ends_r * S + 14
for text, r1, r2, cls, k in layers:
    rm = (r1 + r2) / 2 if r2 - r1 > 0.6 else r2 - 0.1
    x, y = C(rm, 270)
    ty = CY + 30 + k * 30
    add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" class="pt"/>')
    add(f'<polyline points="{x:.1f},{y:.1f} {XE:.1f},{y:.1f} {LX - 8:.1f},{ty - 4:.1f}" class="e"/>')
    txt(LX, ty, text, 12, "start", cls)
for k, (text, pt, text2) in enumerate((("mechanism.notch_depth: gate depth = finger depth", C(c_in + 1.0, 0), None),
                                      ("mechanism.rail_width: finger, slot and gate (tangential)", C(g_in + 1.0, 108), None),
                                      ("one flat per symbol (symbols.surface = polygon); circumscribed circle = ends diameter", C(ends_r - 0.6, 90 + 18), None))):
    ty = CY - 250 + k * 36
    add(f'<polyline points="{pt[0]:.1f},{pt[1]:.1f} {XE + 40:.1f},{ty - 4:.1f} {LX - 8:.1f},{ty - 4:.1f}" class="e"/>')
    txt(LX, ty, text, 12, "start", "k")
x, y = C(ends_r, 90)
txt(CX, CY - ends_r * S - 14, "pitch angle = 360 / len(wheels.symbols); fingers at mechanism.finger_pattern", 12, "middle", "kd")
add(f'<line x1="{CX}" y1="{CY}" x2="{CX}" y2="{CY - 8}" class="e"/>')

# legend
add(f'<g transform="translate(60,{H - 50})" font-size="12">')
for i, (col, name) in enumerate(((GREY, "guide (base + tube)"), (YEL, "symbol ring"), (GRN, "code ring"), (RED, "container + handle"), (PUR, "collar"))):
    add(f'<rect x="{i * 190}" y="0" width="18" height="14" fill="{col}" class="o"/><text x="{i * 190 + 24}" y="12" class="k">{name}</text>')
add('<text x="960" y="12" class="kd">italic grey = derived (computed in model/plan.py, never entered)</text></g>')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="DejaVu Sans, Arial, sans-serif">'
       '<style>.o{stroke:#222;stroke-width:1.2}.d{stroke:#0a4fa3;stroke-width:1.2}.e{stroke:#0a4fa3;stroke-width:0.7;fill:none}'
       '.ax{stroke:#222;stroke-width:1;stroke-dasharray:14 4 2 4}.dd{stroke:#666;stroke-width:1;stroke-dasharray:5 4}'
       '.k{fill:#0a4fa3;font-family:DejaVu Sans Mono,monospace}.kd{fill:#777;font-style:italic;font-family:DejaVu Sans Mono,monospace}'
       '.t{fill:#111;font-weight:bold}.pt{fill:#0a4fa3}</style>'
       f'<rect width="{W}" height="{H}" fill="#fff"/>' + "".join(out) + "</svg>\n")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    f.write(svg)
print("wrote", OUT)
