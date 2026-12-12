# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Small solid-modelling helpers on top of FreeCAD's Part module. Errors are raised with the name of the part, never swallowed."""
import math

import FreeCAD
import Part

V = FreeCAD.Vector


class GeometryError(Exception):
    """A shape could not be built or is not what it must be. The message names the part and the operation."""


def clean(shape):
    """Merge coplanar faces left by boolean operations."""
    return shape.removeSplitter()


def fuse_all(shapes, name="shapes"):
    shapes = list(shapes)
    if not shapes:
        raise GeometryError("fuse_all(%s): nothing to fuse" % name)
    result = shapes[0]
    for other in shapes[1:]:
        result = result.fuse(other)
    return clean(result)


def cut_all(shape, tools, name="shape"):
    """Remove every tool from shape in one operation. A tool that does not touch the shape is an error, not a no-op."""
    tools = list(tools)
    if not tools:
        return shape
    union = tools[0]
    for tool in tools[1:]:
        union = union.fuse(tool)
    result = shape.cut(union)
    if abs(result.Volume - shape.Volume) < 1e-9:
        raise GeometryError("cut_all(%s): the tools removed nothing (placed outside the part?)" % name)
    return clean(result)


def moved(shape, x=0.0, y=0.0, z=0.0):
    copy = shape.copy()
    copy.translate(V(x, y, z))
    return copy


def cut_many(shape, tools, name="shape"):
    """Remove many tools that do not overlap each other (the letters of a text) in ONE operation, as a compound: much faster than fusing them one by one
    (3 s instead of 17 s for 36 letters). A tool that removed nothing is an error. Tools that overlap each other would give a wrong result: use cut_all."""
    tools = list(tools)
    result = shape.cut(Part.makeCompound(tools))
    if abs(result.Volume - shape.Volume) < 1e-9:
        raise GeometryError("cut_many(%s): the tools removed nothing (placed outside the part?)" % name)
    return result                                   # not cleaned: removeSplitter takes 8 s on the faces of the letters and they have no coplanar neighbours


def require_solid(shape, name):
    """The shape must be one valid solid; returns it."""
    if shape.isNull():
        raise GeometryError("%s: the shape is empty" % name)
    if not shape.isValid():
        raise GeometryError("%s: the shape is not valid" % name)
    if len(shape.Solids) != 1:
        raise GeometryError("%s: expected one solid, got %d" % (name, len(shape.Solids)))
    return shape.copy()                                 # a deep copy: the result of a long chain of booleans can share geometry that makes later booleans and sections of it return nothing


def hexagon_face(across_flats, z=0.0, cx=0.0, cy=0.0):
    """A hexagon with its vertices on the X axis (so its flats face +-Y)."""
    radius = across_flats / 2.0 / math.cos(math.radians(30.0))
    points = [V(cx + radius * math.cos(math.radians(a)), cy + radius * math.sin(math.radians(a)), z) for a in range(0, 361, 60)]
    return Part.Face(Part.makePolygon(points))


def tight_box(shape):
    """Bounding box that follows curved faces (Shape.BoundBox can be a little larger than the part)."""
    return shape.optimalBoundingBox(True, False)


def at_origin(shape):
    """Copy of the shape moved so that its bounding box starts at X = 0, Y = 0, Z = 0 (the way a part is exported for printing)."""
    box = tight_box(shape)
    return moved(shape, -box.XMin, -box.YMin, -box.ZMin)
