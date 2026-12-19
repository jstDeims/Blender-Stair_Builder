"""Where things are on a stair, in the space of its object."""
import math
from functools import lru_cache

from mathutils import Vector

from . import geometry, sweep

X = Vector((1.0, 0.0, 0.0))
Y = Vector((0.0, 1.0, 0.0))
Z = Vector((0.0, 0.0, 1.0))


def effective_base(stair):
    """A circular stair has no solid base: it would bury the turns below."""
    if stair.shape == sweep.CIRCULAR and stair.base_type == geometry.SOLID:
        return geometry.SLAB
    return stair.base_type


def lift(stair):
    return geometry.base_lift(stair.offset, effective_base(stair))


def total_height(stair):
    return lift(stair) + stair.height


def column_span(stair):
    """(bottom, top) of the center column; it can pass the stair at both ends."""
    bottom = -stair.column_bottom
    return bottom, max(total_height(stair) + stair.column_top, bottom + geometry.MIN_THICKNESS)


@lru_cache(maxsize=32)
def _route(kind, *values):
    """A path never changes once made, so equal values can share one."""
    return kind(*values)


def path(stair):
    shape = stair.shape
    if shape == sweep.CIRCULAR:
        return _route(sweep.HelixPath, stair.inner_radius, stair.width, stair.start_angle,
                      stair.sweep, stair.reverse)
    if shape != sweep.CURVED:
        return _route(sweep.ArcPath, stair.length, stair.width, 0.0)
    if stair.bezier:
        return _route(sweep.BezierPath, stair.length, tuple(stair.start_handle),
                      tuple(stair.end_handle))
    start, end = stair.start_bend, stair.end_bend
    if start or end:
        return _route(sweep.BentPath, stair.length, stair.width, stair.curvature, start, end)
    return _route(sweep.ArcPath, stair.length, stair.width, stair.curvature)


def points(stair):
    """Local (start, end) points that can be placed in the viewport."""
    if stair.shape == sweep.STRAIGHT:
        return {}
    route = path(stair)
    return {
        "start": Vector((*route.at(0.0), 0.0)),
        "end": Vector((*route.at(route.length), total_height(stair))),
    }


def handles(stair):
    """Local (origin, direction) of the handles this stair shows.

    An origin never depends on the value its own handle edits, so the arrow
    stays under the mouse while it is dragged.
    """
    base, top = lift(stair), total_height(stair)
    rise = stair.height / stair.steps
    if stair.shape == sweep.STRAIGHT:
        layout = {
            "length": (Vector((0.0, 0.0, top / 2.0)), X),
            "width": (Vector((stair.length / 2.0, 0.0, top / 2.0)), Y),
            "height": (Vector((stair.length, 0.0, base)), Z),
            # The value is added to the origin, so the arrow starts on the first step.
            "offset": (Vector((0.0, 0.0, rise)), Z),
            "steps": (Vector((stair.length / 2.0, 0.0, top)), Z),
            "margin_start": (Vector((0.0, 0.0, 0.0)), X),
            "margin_end": (Vector((stair.length, 0.0, top)), -Z),
        }
    else:
        route = path(stair)
        middle = route.length / 2.0
        half = stair.width / 2.0
        if stair.shape == sweep.CURVED:
            layout = {
                "curvature": (Vector((stair.length / 2.0, 0.0, 0.0)), Y),
                "width": (Vector((*route.at(middle), top / 2.0)), Y),
                "steps": (Vector((*route.at(middle), top)), Z),
            }
        else:
            center = Vector((*route.at(middle), 0.0))
            outward = center.normalized()
            tip = Vector((*route.at(route.length), 0.0))
            away = tip.normalized()
            layout = {
                # The value is added to the origin: both arrows start at the end.
                "inner_radius": (away * (stair.width / 2.0) + Z * top, away),
                "height": (tip + Z * base, Z),
                "width": (outward * route.inner + Z * (base + stair.height / 2.0), outward),
                "steps": (Z * top, Z),
            }
        # On the edges: the middle belongs to the start and end points.
        if stair.shape == sweep.CURVED and stair.bezier:
            del layout["curvature"]  # the Bezier handles shape the curve
        layout["offset"] = (Vector((*route.at(0.0, -half), rise)), Z)
        layout["margin_end"] = (Vector((*route.at(route.length, half), top)), -Z)
        if stair.shape == sweep.CIRCULAR and stair.use_column:
            layout["column_top"] = (Z * top, Z)
            layout["column_bottom"] = (Vector(), -Z)

    if effective_base(stair) != geometry.SLAB:
        layout.pop("margin_start", None)
        del layout["margin_end"]
    return layout


def handle_scale(stair, name):
    """World length of one unit along a handle: they work in world units."""
    entry = handles(stair).get(name)
    if entry is None:
        return 1.0
    scale = stair.id_data.scale
    return Vector([d * s for d, s in zip(entry[1], scale)]).length or 1.0


def build(stair):
    """Return the (vertices, faces) of a stair."""
    if stair.shape == sweep.STRAIGHT:
        return geometry.build_mesh(
            stair.length, stair.width, stair.height,
            stair.offset, stair.steps, stair.base_type,
            stair.margin_start, stair.margin_end)

    route = path(stair)
    vertices, faces = sweep.build_mesh(
        route, stair.width, stair.height, stair.offset, stair.steps,
        effective_base(stair), stair.margin_start, stair.margin_end, stair.smoothness)
    if stair.shape == sweep.CIRCULAR and stair.use_column:
        radius = stair.column_radius
        if stair.column_auto:
            # Its flat sides touch the inner edge, so no gap is left.
            radius = route.inner / math.cos(math.pi / stair.column_segments)
        column, sides = sweep.build_column(radius, *column_span(stair), stair.column_segments)
        first = len(vertices)
        vertices += column
        faces += [tuple(v + first for v in face) for face in sides]
    return vertices, faces
