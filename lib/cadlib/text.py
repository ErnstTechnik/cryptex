# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Engraved text, on a flat face or round a cylinder. A missing font, a text that does not fit or an empty result is an error: an optional
label is switched off by a parameter, never by a swallowed exception.

    plane_cutter("8,5", font, size, depth, origin, right, up, max_width, max_height)   solid to subtract from a PLANAR face
    cylinder_cutter("M6", font, size, depth, radius, centre_angle, z_centre, cx, cy)   solids to subtract from a CYLINDRICAL face
Both return what has to be cut out of the part, reaching `depth` into the material and 2 mm beyond the surface.
The cylinder one is the previous design's `create_text_on_cylinder` (one solid per letter, each placed on the arc) recoded: errors are raised,
the advance of a letter and the gap are the same (the gap is 15 % of the size), the text reads counter-clockwise seen from above."""
import math
import os

import FreeCAD
import Part

from cadlib import pathplan
from cadlib.geometry import GeometryError, V

GAP_RATIO = 0.15            # gap between two letters on a cylinder, as a fraction of the size (as in the previous design)
SPACE_RATIO = 0.4           # advance of a space, as a fraction of the size


_RAW_CACHE = {}            # (text, font, size) -> shape: making a letter takes a private document, and the same letters come back many times


def _raw_text(text, font_path, size):
    """The letters as faces in the XY plane, baseline at Y = 0, starting near X = 0 (not centred). Works in a private document. A copy is returned."""
    key = (text, font_path, round(size, 6))
    if key not in _RAW_CACHE:
        _RAW_CACHE[key] = _make_raw_text(text, font_path, size)
    return _RAW_CACHE[key].copy()


def _make_raw_text(text, font_path, size):
    if not os.path.isfile(font_path):
        raise GeometryError("text: font file not found: %s" % font_path)
    import Draft
    previous = FreeCAD.ActiveDocument
    doc = FreeCAD.newDocument("cadlib_text")       # a private document: the user's open document is never touched
    try:
        obj = Draft.make_shapestring(String=text, FontFile=font_path, Size=size)
        doc.recompute()
        shape = obj.Shape.copy()
    finally:
        FreeCAD.closeDocument(doc.Name)
        if previous is not None:
            FreeCAD.setActiveDocument(previous.Name)
    if shape.isNull() or not shape.Faces:
        raise GeometryError("text: '%s' gave no letters with font %s" % (text, font_path))
    return shape


def text_face(text, font_path, size):
    """The letters as faces in the XY plane, centred on the origin. Returns (shape, width, height)."""
    shape = _raw_text(text, font_path, size)
    box = shape.BoundBox
    shape.translate(V(-(box.XMin + box.XMax) / 2.0, -(box.YMin + box.YMax) / 2.0, 0))
    return shape, box.XLength, box.YLength


def _placement_matrix(right, up):
    """Matrix that sends the text's x to `right`, its y to `up` and its normal (towards the reader) to right x up."""
    r = V(*right)
    u = V(*up)
    if abs(r.Length - 1) > 1e-6 or abs(u.Length - 1) > 1e-6 or abs(r.dot(u)) > 1e-6:
        raise GeometryError("text placement: 'right' and 'up' must be perpendicular unit vectors, got %s and %s" % (tuple(right), tuple(up)))
    n = r.cross(u)
    m = FreeCAD.Matrix()
    m.A11, m.A12, m.A13 = r.x, u.x, n.x
    m.A21, m.A22, m.A23 = r.y, u.y, n.y
    m.A31, m.A32, m.A33 = r.z, u.z, n.z
    return m


def _cutter_from_flat(shape, depth, right, up, origin):
    solid = shape.extrude(V(0, 0, depth + 2.0))
    solid.translate(V(0, 0, -depth))                     # from depth inside to 2 mm outside, along the text's normal
    solid = solid.transformGeometry(_placement_matrix(right, up))
    solid.translate(V(*origin))
    return solid


def plane_cutter(text, font_path, size, depth, origin, right, up, max_width=None, max_height=None, fit_min_size=None):
    """Solid to subtract so that `text` is engraved `depth` deep in a PLANAR face. `origin` is the centre of the text on the face,
    `right` the direction in which it reads and `up` its upward direction (perpendicular unit vectors); the reader is on the side of
    right x up. If the text is wider than max_width or higher than max_height (the ink: a comma goes below the baseline), it raises
    GeometryError, unless fit_min_size is given: the text is then scaled down to fit, and it is an error only if that makes it smaller
    than fit_min_size (a size below which an engraving is not legible)."""
    shape, width, height = text_face(text, font_path, size)
    scale = min(1.0 if max_width is None else max_width / width, 1.0 if max_height is None else max_height / height, 1.0)
    if scale < 1.0:
        if fit_min_size is None:
            raise GeometryError("text '%s' at size %.2f is %.2f x %.2f mm, the face leaves %s x %s mm: lower the size" % (
                text, size, width, height, "-" if max_width is None else "%.2f" % max_width, "-" if max_height is None else "%.2f" % max_height))
        if size * scale < fit_min_size:
            raise GeometryError("text '%s' must be scaled to size %.2f to fit the face (%s x %s mm), below the smallest legible size %.2f: switch the label off for this part" % (
                text, size * scale, "-" if max_width is None else "%.2f" % max_width, "-" if max_height is None else "%.2f" % max_height, fit_min_size))
        shape = shape.copy()
        shape.scale(scale)
    return _cutter_from_flat(shape, depth, right, up, origin)


def _glyphs(text, font_path, size):
    """The letters one by one, each centred on its own X with the baseline kept, as [(shape or None for a space, advance)], and the length of the string laid out on a curve."""
    gap = size * GAP_RATIO
    glyphs = []
    for char in text:
        if char.strip() == "":
            glyphs.append((None, size * SPACE_RATIO))
            continue
        shape = _raw_text(char, font_path, size)
        box = shape.BoundBox
        shape.translate(V(-(box.XMin + box.XMax) / 2.0, 0, 0))
        glyphs.append((shape, box.XLength))
    return glyphs, sum(adv for _, adv in glyphs) + gap * (len(glyphs) - 1)


def curved_length(text, font_path, size):
    """Length (mm, along the curve) of `text` as cylinder_cutter lays it out."""
    return _glyphs(text, font_path, size)[1]


def stroke_width(font_path, size):
    """Width of the stem of the letter l at this size: the thinnest stroke of the font that matters for the nozzle."""
    return _raw_text("l", font_path, size).BoundBox.XLength


def segment_cutters(strings, font_path, size, depth, path, z_centre, max_height=None, margin=0.5):
    """One piece of text per stretch of wall between the corners of `path` (see path_cutter for the path): the first string on the first stretch, and so on,
    each centred on its stretch and `margin` mm short of the corners at each end. The number of strings must be the number of stretches. Returns the
    solids per string; raises GeometryError if a piece is too long for its stretch. Where the stretches are is planned by cadlib.pathplan."""
    route = pathplan.Path(path)
    corners = route.corners(20.0, apart=2.0)
    cuts = pathplan.stretches(route.length, corners, margin)
    if len(cuts) != len(strings):
        raise GeometryError("the wall has %d stretch(es) between its corners (cuts at %s mm), the text has %d piece(s)" % (len(cuts), [round(c, 1) for c in corners], len(strings)))
    return [path_cutter(string, font_path, size, depth, route.part(lo, hi), z_centre, max_height=max_height) for string, (lo, hi) in zip(strings, cuts)]


def path_cutter(text, font_path, size, depth, path, z_centre, max_height=None):
    """Solids to subtract so that `text` is engraved `depth` deep along a vertical wall whose outline is the polyline `path` (a list of (x, y)), centred on the height
    z_centre and on the path. The path is given in READING order seen from outside, so the outward normal is (ty, -tx) for the tangent (tx, ty). Each letter is a
    flat tangent to the wall (exact enough while a letter is small against the radius of the wall); the path must have no corner (see segment_cutters).
    Raises GeometryError if the text does not fit on the path or (max_height given) if its ink is higher than that. Where each letter goes is planned by
    cadlib.pathplan."""
    route = pathplan.Path(path)
    whole_box = _raw_text(text, font_path, size).BoundBox
    if max_height is not None and whole_box.YLength > max_height:
        raise GeometryError("text '%s' at size %.2f is %.2f mm high, the wall leaves %.2f mm: lower the size" % (text, size, whole_box.YLength, max_height))
    z_shift = -(whole_box.YMin + whole_box.YMax) / 2.0
    glyphs, _ = _glyphs(text, font_path, size)
    try:
        centres = pathplan.centred_positions([advance for _, advance in glyphs], size * GAP_RATIO, route.length)
    except ValueError as exc:
        raise GeometryError("text '%s' at size %.2f does not fit its wall: %s: lower the size" % (text, size, exc))
    cutters = []
    for (shape, advance), dist in zip(glyphs, centres):
        if shape is None:
            continue
        angle = route.heading(dist, advance / 2.0)
        x, y = route.at(dist)
        letter = shape.copy()
        letter.translate(V(0, z_shift, 0))
        cutters.append(_cutter_from_flat(letter, depth, (math.cos(angle), math.sin(angle), 0.0), (0.0, 0.0, 1.0), (x, y, z_centre)))
    if not cutters:
        raise GeometryError("text '%s': nothing to engrave (only spaces?)" % text)
    return cutters


def cylinder_cutter(text, font_path, size, depth, radius, centre_angle, z_centre, cx=0.0, cy=0.0, max_height=None):
    """Solids to subtract so that `text` is engraved `depth` deep round a vertical cylinder of the given radius and axis (cx, cy),
    centred on `centre_angle` (degrees, 0 = +X, counter-clockwise seen from above) and on the height z_centre, reading outwards.
    Each letter is a flat tangent to the surface (exact enough while a letter is small against the radius).
    Raises GeometryError if the text would wrap more than half way round, or (max_height given) if its ink is higher than that."""
    whole = _raw_text(text, font_path, size)
    whole_box = whole.BoundBox
    if max_height is not None and whole_box.YLength > max_height:
        raise GeometryError("text '%s' at size %.2f is %.2f mm high, the face leaves %.2f mm: lower the size" % (text, size, whole_box.YLength, max_height))
    z_shift = -(whole_box.YMin + whole_box.YMax) / 2.0   # the ink of the whole string is centred on z_centre
    gap = size * GAP_RATIO
    glyphs, total = _glyphs(text, font_path, size)
    if total / radius > math.pi:
        raise GeometryError("text '%s' at size %.2f is %.1f mm long, more than half way round a radius of %.1f mm: lower the size" % (text, size, total, radius))
    start = math.radians(centre_angle) - total / radius / 2.0
    cutters = []
    travelled = 0.0
    for shape, advance in glyphs:
        if shape is not None:
            theta = start + (travelled + advance / 2.0) / radius
            origin = (cx + radius * math.cos(theta), cy + radius * math.sin(theta), z_centre)
            letter = shape.copy()
            letter.translate(V(0, z_shift, 0))
            cutters.append(_cutter_from_flat(letter, depth, (-math.sin(theta), math.cos(theta), 0.0), (0.0, 0.0, 1.0), origin))
        travelled += advance + gap
    if not cutters:
        raise GeometryError("text '%s': nothing to engrave (only spaces?)" % text)
    return cutters
