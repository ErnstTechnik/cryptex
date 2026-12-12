#!/usr/bin/env python3
"""Draws docs/images/marks.svg: the engraved symbols, the lines, the arrow, the dimple and the gates, with the parameters of model/parameters.toml
that give their size and depth. A schematic of the default design (not generated from the current values). Run: python3 tools/draw_marks.py"""
import argparse
import math
import os
import textwrap

argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()    # -h: the usage; no other option
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "images", "marks.svg")
W, H = 1500, 1535
out = []
GREY, YEL, GRN, RED = "#c9ccd1", "#f6e27a", "#9fd6a0", "#e99a92"


def add(s):
    out.append(s)


def txt(x, y, s, size=12, anchor="start", cls="k", rot=None):
    t = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot is not None else ""
    add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" class="{cls}"{t}>{s}</text>')


def para(x, y, items, width_px, size=12):
    """Wrapped notes: items are (text, class); returns nothing, lines follow each other."""
    maxc = int(width_px / (size * 0.62))
    for text, cls in items:
        for ln in textwrap.wrap(text, maxc):
            txt(x, y, ln, size, "start", cls)
            y += size + 3
        y += 4


def line(x1, y1, x2, y2, cls="e"):
    add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{cls}"/>')


def arrow(x1, y1, x2, y2):
    line(x1, y1, x2, y2, "d")
    a = math.atan2(y2 - y1, x2 - x1)
    for (x, y, sg) in ((x1, y1, 1), (x2, y2, -1)):
        for da in (0.35, -0.35):
            line(x, y, x + sg * 8 * math.cos(a + da), y + sg * 8 * math.sin(a + da), "d")


def poly(pts, fill, cls="o"):
    add('<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f'" fill="{fill}" class="{cls}"/>')


def panel(x, y, w, h, title):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" class="f"/>')
    txt(x + 12, y + 24, title, 15, cls="t")


# ---------------------------------------------------------------- A: the V grooves (symbols, lines, arrow strokes)
ax, ay = 30, 30
panel(ax, ay, 700, 380, "A. Section of a groove (45-degree flanks: depth = opening / 2)")
S = 80.0                                       # px per mm
surf = ay + 130
for (cx, o, key, what) in ((ax + 170, 1.0, "symbols.stroke_width", "strokes of the symbols"),
                           (ax + 450, 0.8, "symbols.line_width", "lines between symbols, strokes of the arrow")):
    poly([(cx - 120, surf), (cx - o * S / 2, surf), (cx, surf + o * S / 2), (cx + o * S / 2, surf), (cx + 120, surf), (cx + 120, surf + 120), (cx - 120, surf + 120)], YEL)
    arrow(cx - o * S / 2, surf - 22, cx + o * S / 2, surf - 22)
    line(cx - o * S / 2, surf, cx - o * S / 2, surf - 28)
    line(cx + o * S / 2, surf, cx + o * S / 2, surf - 28)
    txt(cx, surf - 36, key + " = opening", 12, "middle")
    arrow(cx + o * S / 2 + 40, surf, cx + o * S / 2 + 40, surf + o * S / 2)
    line(cx + o * S / 2 + 10, surf, cx + o * S / 2 + 46, surf)
    line(cx, surf + o * S / 2, cx + o * S / 2 + 46, surf + o * S / 2)
    txt(cx, surf + 80, "depth = opening / 2", 12, "middle", "kd")
    txt(cx, surf + 142, what, 12, "middle", "k")
para(ax + 12, ay + 300, [("There is no separate depth parameter: the groove is a 45-degree V so that it prints without support, hence depth = opening / 2.", "kd"),
                          ("Check: the opening must be at least a nozzle (printer.nozzle). Legibility seen on a printed test piece.", "kd")], 670)

# ---------------------------------------------------------------- B: a symbol on its flat
bx, by = 770, 30
panel(bx, by, 700, 380, "B. A symbol on a flat of the symbol ring (seen from outside)")
S2 = 17.0
fw, fh = 15.14, 9.7                          # flat side, ring width
x0, y0 = bx + 150, by + 60
add(f'<rect x="{x0}" y="{y0}" width="{fw * S2:.1f}" height="{fh * S2:.1f}" fill="{YEL}" class="o"/>')
for xl in (x0, x0 + fw * S2):
    line(xl, y0, xl, y0 + fh * S2, "g")
sh = 7.7                                     # height of the digit with the default fill: along the flat, since it is turned (horizontal_clockwise)
cx_, cy_ = x0 + fw * S2 / 2, y0 + fh * S2 / 2
add(f'<text x="{cx_:.1f}" y="{cy_ + sh * S2 / 2 - 2:.1f}" font-size="{sh * S2 * 1.38:.1f}" text-anchor="middle" font-weight="bold" fill="none" stroke="#222" stroke-width="1.2" font-family="DejaVu Sans, sans-serif" transform="rotate(90 {cx_:.1f} {cy_:.1f})">5</text>')
arrow(cx_ - sh * S2 / 2, cy_ + 66, cx_ + sh * S2 / 2, cy_ + 66)
txt(cx_, cy_ + 79, "symbols.fill -> height (derived)", 12, "middle")
txt(x0 + fw * S2 + 10, y0 + 12, "handle above", 12, "start", "kd")
txt(x0 + fw * S2 + 10, y0 + fh * S2 - 4, "base below", 12, "start", "kd")
arrow(x0 - 30, y0, x0 - 30, y0 + fh * S2)
txt(x0 - 36, y0 + fh * S2 / 2, "wheels.width", 12, "middle", "k", -90)
arrow(x0, y0 + fh * S2 + 24, x0 + fw * S2, y0 + fh * S2 + 24)
txt(cx_, y0 + fh * S2 + 42, "one flat per symbol (side derived)", 12, "middle", "kd")
txt(x0 + 4, y0 - 8, "lines between symbols: symbols.line_width (V grooves at the corners)", 12, "start")
para(bx + 12, by + 300, [("Glyph width = symbols.aspect x height (check \"Symbols fit the pitch\"); free arc between symbols = symbols.margin; orientation: symbols.orientation (here horizontal_clockwise, the default: the digit is turned a quarter turn, its top to the right; vertical_*: upright along the axis); font: symbols.stroke_font_path. Stroke: symbols.stroke_width, depth = stroke_width / 2 (panel A).", "kd")], 670)

# ---------------------------------------------------------------- C: the reference arrow on the cylinder
cx0, cy0 = 30, 440
panel(cx0, cy0, 700, 575, "C. Reference arrow on the cylinder of the base (developed, free face on the left)")
S3 = 40.0
z0 = cx0 + 60
yc = cy0 + 170
baseh = 12.0
add(f'<rect x="{z0}" y="{yc - 90}" width="{baseh * S3:.1f}" height="180" fill="{GREY}" class="o"/>')
txt(z0 + 4, yc - 96, "free face of the base", 12, "start", "kd")
az0, az1 = 2.0, 10.0
hh, ang = 3.5, math.radians(30)
add(f'<polyline points="{z0 + az0 * S3:.1f},{yc} {z0 + az1 * S3:.1f},{yc}" fill="none" class="a"/>')
for sg in (1, -1):
    add(f'<polyline points="{z0 + az1 * S3:.1f},{yc} {z0 + (az1 - hh * math.cos(ang)) * S3:.1f},{yc + sg * hh * math.sin(ang) * S3:.1f}" fill="none" class="a"/>')
yd = yc + 125
for (a, b, lab) in ((0, az0, "marks.arrow_margin"), (az0, az1, "length (derived)"), (az1, baseh, "marks.arrow_margin")):
    arrow(z0 + a * S3, yd, z0 + b * S3, yd)
    txt(z0 + (a + b) / 2 * S3, yd - 6, lab, 12, "middle", "kd" if "derived" in lab else "k")
    line(z0 + a * S3, yc, z0 + a * S3, yd + 6)
    line(z0 + b * S3, yc, z0 + b * S3, yd + 6)
arrow(z0 + (az1 - hh) * S3, yc + 168, z0 + az1 * S3, yc + 168)
txt(z0 + (az1 - hh / 2) * S3, yc + 186, "marks.arrow_head (barb, along the shaft)", 12, "middle", "k")
add(f'<path d="M {z0 + (az1 - 1.5) * S3:.1f} {yc:.1f} A {1.5 * S3:.1f} {1.5 * S3:.1f} 0 0 0 {z0 + (az1 - 1.5 * math.cos(ang)) * S3:.1f} {yc + 1.5 * math.sin(ang) * S3:.1f}" fill="none" class="d"/>')
txt(z0 + (az1 + 0.4) * S3, yc + 26, "marks.arrow_head_angle", 12)
txt(z0 + az1 * S3 + 14, yc - 8, "points to the rings (+z)", 12, "start", "kd")
para(cx0 + 12, cy0 + 400, [("The strokes are V grooves of symbols.line_width (depth = line_width / 2, panel A); the arrow sits at the angle of the reading position, on the base of the guide and, mirrored, on the handle of the container.", "kd")], 670)

# ---------------------------------------------------------------- D: radial section of a code ring: gate and dimple
dx0, dy0 = 770, 440
panel(dx0, dy0, 700, 575, "D. Radial section of a code ring: groove of the finger, gate and dimple")
S4 = 30.0
r_in, wall, notch, ringh = 15.45, 4.65, 2.0, 8.5
rx0 = dx0 + 90                                 # x of r = r_in
ytop = dy0 + 120
add(f'<rect x="{rx0}" y="{ytop}" width="{wall * S4:.1f}" height="{ringh * S4:.1f}" fill="{GRN}" class="o"/>')
# the circular groove of the finger (profile in a plane through the axis, away from a gate): a trapezoid, the bottom a flat of finger_tip + 2 notch_clearance, the flanks a little
# shallower than 45 degrees (groove_run_factor); at a gate the notch is a rectangle through the whole height, as deep as the groove (dashed)
zc = ytop + ringh * S4 / 2
flat, run = (0.4 / 2 + 0.25), 1.1
hb = flat + notch * run                       # half width at the bore
pts = [(rx0, zc - hb * S4), (rx0 + notch * S4, zc - flat * S4), (rx0 + notch * S4, zc + flat * S4), (rx0, zc + hb * S4)]
poly(pts, "#fff")
add(f'<rect x="{rx0}" y="{ytop}" width="{notch * S4:.1f}" height="{ringh * S4:.1f}" fill="none" class="dd"/>')
txt(rx0 - 8, zc + 4, "bore", 12, "end", "kd")
add(f'<line x1="{rx0}" y1="{ytop - 10}" x2="{rx0}" y2="{ytop + ringh * S4 + 10}" class="e"/>')
yb = ytop + ringh * S4
arrow(rx0, yb + 18, rx0 + notch * S4, yb + 18)
line(rx0 + notch * S4, zc + flat * S4, rx0 + notch * S4, yb + 24)
txt(rx0 + notch * S4 / 2, yb + 34, "mechanism.notch_depth", 12, "middle")
xr = rx0 + wall * S4 + 16
line(rx0 + notch * S4, zc, xr - 4, zc, "e")
txt(xr, zc - 6, "groove of the finger: flat bottom finger_tip + 2 x notch_clearance,", 12, "start")
txt(xr, zc + 10, "flanks at groove_run_factor (about 45 degrees)", 12, "start")
line(rx0 + notch * S4 / 2, yb - 30, xr - 4, yb - 30, "e")
txt(xr, yb - 36, "dashed: the gate, a rectangle through the whole height,", 12, "start", "kd")
txt(xr, yb - 20, "as deep as the groove (mechanism.notch_depth)", 12, "start", "kd")
# dimple on the top face
mr = rx0 + (notch + (wall - notch) * 0.5 + 0.0) * S4
rad = 0.4
poly([(mr - rad * S4, ytop), (mr, ytop + rad * S4), (mr + rad * S4, ytop)], "#fff")
arrow(mr - rad * S4, ytop - 18, mr + rad * S4, ytop - 18)
txt(mr + 60, ytop - 24, "marks.dimple_width", 12, "middle")
line(mr, ytop + rad * S4, xr - 4, ytop + 56)
txt(xr, ytop + 60, "depth = width / 2 (45-degree cone)", 12, "start", "kd")
arrow(rx0, ytop - 56, mr, ytop - 56)
line(mr, ytop - 60, mr, ytop)
txt((rx0 + mr) / 2 - 20, ytop - 64, "code_mark_r (derived)", 12, "middle", "kd")
arrow(rx0, ytop + ringh * S4 + 62, rx0 + wall * S4, ytop + ringh * S4 + 62)
txt(rx0 + wall * S4 / 2, ytop + ringh * S4 + 80, "wheels.code_ring_wall", 12, "middle", "k")
para(dx0 + 12, dy0 + 480, [("Dimple: on the code ring only, over its first gate, halfway between the bottom of the gate and the flat of the symbol ring (plan.code_mark_r). Width: marks.dimple_width; depth = width / 2.", "kd"),
                           ("mechanism.notch_depth is the depth of the groove and of the gates, and the depth the fingers go into the rings.", "kd")], 670)

# ---------------------------------------------------------------- summary table
ty = 1045
panel(30, ty, 1440, 470, "Where each size and depth is set")
rows = (
    ("Symbol height (ink)", "symbols.fill (height derived)", "[symbols]"),
    ("Symbol stroke width = opening of its V groove", "symbols.stroke_width", "[symbols]"),
    ("Symbol engraving depth", "stroke_width / 2 (derived, 45 degrees): no own parameter", ""),
    ("Space between symbols / glyph width", "symbols.margin / symbols.aspect (and the flat side, derived)", "[symbols]"),
    ("Lines between symbols: width", "symbols.line_width (0 = none)", "[symbols]"),
    ("Lines between symbols: depth", "line_width / 2 (derived): no own parameter", ""),
    ("Arrow: margins, barbs, angle", "marks.arrow_margin (each side; the length is derived) / arrow_head / arrow_head_angle", "[marks]"),
    ("Arrow: stroke width and depth", "symbols.line_width and line_width / 2", "[symbols]"),
    ("Dimple on the code ring: width", "marks.dimple_width (depth = width / 2, derived)", "[marks]"),
    ("Dimple: position", "plan.code_mark_r (derived, from notch_depth and the polygon flat)", ""),
    ("Groove of the finger and gates of the rings: depth", "mechanism.notch_depth (groove: finger_tip, notch_clearance, groove_run_factor)", "[mechanism]"),
    ("Gates: width, clearances", "mechanism.rail_width, notch_clearance", "[mechanism]"),
    ("Version and maker engraving depth", "details.text.depth", "[details.text]"),
)
for i, (a, b, c) in enumerate(rows):
    y = ty + 56 + i * 30
    add(f'<line x1="42" y1="{y + 8}" x2="1458" y2="{y + 8}" class="g"/>')
    txt(50, y, a, 13, "start", "t2")
    txt(560, y, b, 13, "start", "kd" if "derived" in b or "no own" in b or "fixed" in b else "k")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="DejaVu Sans, Arial, sans-serif">'
       '<style>.o{stroke:#222;stroke-width:1.2}.d{stroke:#0a4fa3;stroke-width:1.2}.e{stroke:#0a4fa3;stroke-width:0.7;fill:none}.g{stroke:#bbb;stroke-width:0.8}'
       '.dd{stroke:#666;stroke-width:1;stroke-dasharray:5 4}.f{stroke:#999;stroke-width:1}.a{stroke:#c0392b;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}'
       '.k{fill:#0a4fa3;font-family:DejaVu Sans Mono,monospace}.kd{fill:#777;font-style:italic;font-family:DejaVu Sans Mono,monospace}'
       '.ko{fill:#c0620a;font-family:DejaVu Sans Mono,monospace}.t{fill:#111;font-weight:bold}.t2{fill:#111}</style>'
       f'<rect width="{W}" height="{H}" fill="#fff"/>' + "".join(out) + "</svg>\n")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    f.write(svg)
print("wrote", OUT)
