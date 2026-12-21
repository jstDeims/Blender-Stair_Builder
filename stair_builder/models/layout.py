"""Where things are on a stair, in the space of its object."""
import math
from functools import lru_cache

from mathutils import Vector

from . import corner, geometry, paths, railing, sweep

X = Vector((1.0, 0.0, 0.0))
Y = Vector((0.0, 1.0, 0.0))
Z = Vector((0.0, 0.0, 1.0))


def effective_base(stair):
    """A circular stair has no solid base: it would bury the turns below."""
    if stair.shape == paths.CIRCULAR and stair.base_type == geometry.SOLID:
        return geometry.SLAB
    return stair.base_type


def lift(stair):
    return geometry.base_lift(stair.offset, effective_base(stair))


def total_height(stair):
    return lift(stair) + stair.height


def start_drop(stair):
    """How far the start face goes down; only a sloped slab can be deepened."""
    return stair.start_drop if effective_base(stair) == geometry.SLAB else 0.0


def rail_segments(stair):
    """Straight courses need no divisions; the stored value is kept for curved ones."""
    return stair.rail_segments if stair.shape in (paths.CURVED, paths.CIRCULAR) else 1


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
    if shape == paths.CIRCULAR:
        return _route(paths.HelixPath, stair.inner_radius, stair.width, stair.start_angle,
                      stair.sweep, stair.reverse)
    if shape != paths.CURVED:
        return _route(paths.ArcPath, stair.length, stair.width, 0.0)
    if stair.bezier:
        return _route(paths.BezierPath, stair.length, tuple(stair.start_handle),
                      tuple(stair.end_handle))
    start, end = stair.start_bend, stair.end_bend
    if start or end:
        return _route(paths.BentPath, stair.length, stair.width, stair.curvature, start, end)
    return _route(paths.ArcPath, stair.length, stair.width, stair.curvature)


def points(stair):
    """Local (start, end) points that can be placed in the viewport."""
    if stair.shape in (paths.STRAIGHT, paths.CORNER):
        return {}
    route = path(stair)
    return {
        "start": Vector((*route.at(0.0), 0.0)),
        "end": Vector((*route.at(route.length), total_height(stair))),
    }


def is_round(stair):
    """Whether the stair goes all the way round."""
    return stair.shape == paths.CORNER and corner.is_full(stair.corner_angle)


def margin_edge(stair):
    """Distance from the course to the edge where the start margin has its grip.

    On a curve it is the right edge: the arrows of the start point cross the left one.
    """
    return stair.width / 2.0 * (-1.0 if stair.shape == paths.CURVED else 1.0)


def railing_on(stair):
    """Whether the railings are there: a stair all the way round has none."""
    return stair.use_railing and not is_round(stair)


def railing_sides(stair):
    """The lines railings follow, one for each side that has one.

    `left` tells whether the way out of the stair is to the left of the way up.
    """
    half = stair.rail_base_width / 2.0
    wanted = [left for left, used in ((True, stair.rail_left), (False, stair.rail_right)) if used]
    if stair.shape == paths.CORNER:
        return [_CornerSide(stair, left, half) for left in wanted]
    # Beside the stair, so it grows outwards when it gets thicker.
    route = path(stair)
    sides = []
    for left in wanted:
        reach = stair.width / 2.0 + half
        if stair.shape == paths.CIRCULAR and left == stair.reverse:
            # The inner side can not go past the center.
            reach = min(reach, max(stair.width / 2.0 + route.inner - half, 0.0))
        sides.append(_with_side(_PathSide(route, reach if left else -reach), left))
    return sides


def _with_side(side, left):
    side.left = left
    return side


class _PathSide:
    def __init__(self, route, lateral):
        self.route, self.lateral = route, lateral

    def sides(self, s, half):
        return self.route.at(s, self.lateral + half), self.route.at(s, self.lateral - half)


class _CornerSide:
    """The railing over one of the two straight sides of a corner stair."""

    def __init__(self, stair, first, inset):
        angle = 0.0 if first else stair.corner_angle
        self.out = math.cos(angle), math.sin(angle)
        along = -self.out[1], self.out[0]
        extend_a, extend_b = corner.extends(stair.corner_angle, stair.corner_extend_a, stair.corner_extend_b)
        shift = -inset - extend_a if first else extend_b + inset
        self.shift = along[0] * shift, along[1] * shift
        self.length, self.inner, self.invert = stair.length, stair.width, stair.corner_invert
        # Whether the way out of the stair is to the left of the way up.
        self.left = first != stair.corner_invert

    def sides(self, s, half):
        radius = self.inner + (s if self.invert else self.length - s)
        x, y = (o * radius + d for o, d in zip(self.out, self.shift))
        # Left of the way up.
        forward = 1.0 if self.invert else -1.0
        lx, ly = -self.out[1] * forward * half, self.out[0] * forward * half
        return (x + lx, y + ly), (x - lx, y - ly)


def rail_base(stair):
    length = stair.length if stair.shape == paths.CORNER else path(stair).length
    return railing.Base(length, stair.height, lift(stair), stair.steps, stair.rail_base_type,
                        stair.rail_base_under, stair.rail_base_offset, stair.rail_base_depth,
                        stair.rail_base_rise, start_drop(stair))


def rail_heights(stair):
    custom = None
    if stair.rail_custom:
        custom = [getattr(stair, "rail_height_%d" % (i + 1)) for i in range(railing.MAX_RAILS)]
    return railing.rail_heights(stair.rail_count, stair.rail_height, custom)


def _corner_handles(stair):
    base, top = lift(stair), total_height(stair)
    rise = stair.height / stair.steps
    out = Vector((math.cos(stair.corner_angle), math.sin(stair.corner_angle), 0.0))
    along = Vector((-out.y, out.x, 0.0))
    middle = Vector((math.cos(stair.corner_angle / 2.0), math.sin(stair.corner_angle / 2.0), 0.0))
    foot, end = (corner.radius_at(x, stair.length, stair.width, stair.corner_invert)
                 for x in (0.0, stair.length))
    half_way = stair.width + stair.length / 2.0
    outer = stair.width + stair.length
    arc = Vector((math.cos(stair.corner_angle * 0.75), math.sin(stair.corner_angle * 0.75), 0.0))
    found = {
        "length": (X * stair.width + Z * (top / 2.0), X),
        "width": (Z * top, out),
        "height": (out * end + Z * base, Z),
        "offset": (X * foot + Z * rise, Z),
        # The direction of the steps is one step long, for the grip to follow the mouse.
        "steps": (middle * outer + Z * (base + rise), middle * (stair.length / stair.steps)),
        "corner_segments": (arc * outer + Z * (base + rise), Vector((-arc.y, arc.x, 0.0))),
        "margin_start": (X * foot, X if stair.corner_invert else -X),
        "margin_end": (out * end + Z * top, -Z),
        "start_drop": (X * foot, -Z),
    }
    if stair.corner_angle < corner.HALF_TURN - 1e-6:
        found["corner_extend_a"] = (X * half_way, -Y)
        found["corner_extend_b"] = (out * half_way, along)
    return found


# How far along the run the circle of the rails and the grip of the base sit.
CIRCLE_AT = {"rail_thickness": 0.35}
BASE_AT = 0.3


def _tangent(side, base, s):
    """Unit vector along a railing at `s`."""
    step = base.length * 1e-3

    def point(at):
        (x0, y0), (x1, y1) = side.sides(at, 0.5)
        return Vector(((x0 + x1) / 2.0, (y0 + y1) / 2.0, base.line(at)))

    return (point(s + step) - point(s - step)).normalized()


def circle_axis(stair, name):
    """Unit vector along the part a thickness circle goes around."""
    if name == "rail_post_thickness":
        return Z.copy()
    base = rail_base(stair)
    return _tangent(railing_sides(stair)[0], base, base.length * CIRCLE_AT[name])


def post_thickness(stair):
    """What a post measures: never more than its base."""
    return min(stair.rail_post_thickness, stair.rail_base_width)


def _railing_handles(stair):
    sides = railing_sides(stair)
    if not sides:
        return {}
    # Circles and chevrons go on the first side, the rest on the last; with one side, on it.
    round_side, flat_side, base = sides[0], sides[-1], rail_base(stair)
    heights = rail_heights(stair)
    top = max(heights, default=stair.rail_height)
    thickness = post_thickness(stair)

    def place(part, height=None, side=flat_side):
        """(point on the side, unit vector to the left), `part` of the way up."""
        s = base.length * part
        (x0, y0), (x1, y1) = side.sides(s, 0.5)
        low, high = base.levels(s, base.step_at(s))
        z = high if height in (None, "top") else height
        return Vector(((x0 + x1) / 2.0, (y0 + y1) / 2.0, z)), Vector((x0 - x1, y0 - y1, 0.0)).normalized()

    def line(part):
        return base.line(base.length * part)

    found = {}
    # The base grows outwards from the edge of the stair, which does not move with it.
    at, left = place(BASE_AT, "top")
    outward = left if flat_side.left else -left
    found["rail_base_width"] = (at - outward * (stair.rail_base_width / 2.0), outward)
    # The value is added to the origin, so each starts under where its own value puts it.
    found["rail_base_offset"] = (place(0.9)[0] - Z * stair.rail_base_offset, Z)
    found["rail_base_rise"] = (place(0.75, "top")[0] - Z * stair.rail_base_rise, Z)
    if stair.rail_base_under != geometry.SOLID:
        found["rail_base_depth"] = (place(0.55, "top")[0], -Z)
    if stair.rail_posts:
        # On the middle of the first post.
        first = 0.5 if stair.rail_posts == 1 else min(thickness / 2.0 / base.length, 0.5)
        at, left = place(first, line(first) + top / 2.0, round_side)
        found["rail_post_thickness"] = (at, -left)
    if heights:
        part = CIRCLE_AT["rail_thickness"]
        at, left = place(part, line(part) + top, round_side)
        found["rail_thickness"] = (at, -left)
        for name, at_end in (("rail_extend_start", False), ("rail_extend_end", True)):
            part = 1.0 if at_end else 0.0
            found[name] = (place(part, line(part) + top)[0],
                           Vector(railing.end_direction(flat_side, base, at_end)))
    if stair.rail_custom:
        for i in range(len(heights)):
            # Between the counts, and apart from each other.
            part = 0.1 + 0.8 * (i + 0.5) / len(heights)
            found["rail_height_%d" % (i + 1)] = (place(part, line(part))[0], Z)
    else:
        found["rail_height"] = (place(0.5, line(0.5))[0], Z)
    # A chevron at the end of each row, pointing the way it grows.
    if stair.rail_posts:
        found["rail_posts"] = (place(1.0, line(1.0) + top / 2.0, round_side)[0],
                               _tangent(round_side, base, base.length * 0.999))
    found["rail_count"] = (place(0.65, line(0.65) + top, round_side)[0], Z)
    if stair.shape in (paths.CURVED, paths.CIRCULAR):
        found["rail_segments"] = (place(0.75, line(0.75) + top / 2.0, round_side)[0],
                                  _tangent(round_side, base, base.length * 0.75))
    return found


def handles(stair):
    """Local (origin, direction) of the handles this stair shows.

    An origin never depends on the value its own handle edits, so the arrow
    stays under the mouse while it is dragged.
    """
    base, top = lift(stair), total_height(stair)
    rise = stair.height / stair.steps
    if stair.shape == paths.CORNER:
        layout = _corner_handles(stair)
    elif stair.shape == paths.STRAIGHT:
        layout = {
            "length": (Vector((0.0, 0.0, top / 2.0)), X),
            "width": (Vector((stair.length / 2.0, 0.0, top / 2.0)), Y),
            "height": (Vector((stair.length, 0.0, base)), Z),
            # The value is added to the origin, so the arrow starts on the first step.
            "offset": (Vector((0.0, 0.0, rise)), Z),
            "steps": (Vector((stair.length, stair.width / 4.0, top)),
                      Vector((stair.length / stair.steps, 0.0, rise))),
            "margin_start": (Vector((0.0, 0.0, 0.0)), X),
            "margin_end": (Vector((stair.length, 0.0, top)), -Z),
            "start_drop": (Vector((0.0, -stair.width / 2.0, 0.0)), -Z),
        }
    else:
        route = path(stair)
        middle = route.length / 2.0
        half = stair.width / 2.0
        if stair.shape == paths.CURVED:
            layout = {
                "curvature": (Vector((stair.length / 2.0, 0.0, 0.0)), Y),
                "width": (Vector((*route.at(middle), top / 2.0)), Y),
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
            }
        # On the edges: the middle belongs to the start and end points.
        if stair.shape == paths.CURVED and stair.bezier:
            del layout["curvature"]  # the Bezier handles shape the curve
        layout["offset"] = (Vector((*route.at(0.0, -half), rise)), Z)
        layout["margin_end"] = (Vector((*route.at(route.length, half), top)), -Z)
        layout["start_drop"] = (Vector((*route.at(0.0, half), 0.0)), -Z)
        if stair.shape == paths.CIRCULAR and stair.use_column:
            layout["column_top"] = (Z * top, Z)
            layout["column_bottom"] = (Vector(), -Z)

    if stair.shape in (paths.CURVED, paths.CIRCULAR):
        route = path(stair)
        run = route.length / stair.steps
        # On the right edge, which is the outer one of a spiral, away from the ring of its inner
        # radius and from the arrows of the end point.
        edge = stair.width / 2.0 * (1.0 if stair.shape == paths.CIRCULAR and stair.reverse else -1.0)
        dx, dy = route.direction(route.length)
        layout["steps"] = (Vector((*route.at(route.length, edge), total_height(stair))),
                           Vector((dx * run, dy * run, stair.height / stair.steps)))
    # Only a sloped slab has walls that can be moved.
    if effective_base(stair) != geometry.SLAB:
        layout.pop("margin_start", None)
        del layout["margin_end"]
        del layout["start_drop"]
    if railing_on(stair):
        layout.update(_railing_handles(stair))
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
    vertices, faces = _build_steps(stair)
    if railing_on(stair):
        part = railing.build(
            railing_sides(stair), rail_base(stair), base_width=stair.rail_base_width,
            segments=rail_segments(stair), corners=stair.rail_sides, posts=stair.rail_posts,
            post_thickness=post_thickness(stair), height=stair.rail_height,
            heights=rail_heights(stair), rail_thickness=stair.rail_thickness,
            extend=(stair.rail_extend_start, stair.rail_extend_end))
        railing.add(vertices, faces, part)
    return vertices, faces


def _build_steps(stair):
    if stair.shape == paths.STRAIGHT:
        return geometry.build_mesh(
            stair.length, stair.width, stair.height, stair.offset, stair.steps, stair.base_type,
            stair.margin_start, stair.margin_end, start_drop(stair))
    if stair.shape == paths.CORNER:
        profile = geometry.build_profile(
            stair.length, stair.height, stair.offset, stair.steps, stair.base_type,
            stair.margin_start, stair.margin_end, start_drop(stair))
        return corner.build_mesh(
            profile, stair.length, stair.width, stair.corner_angle, stair.corner_segments,
            stair.corner_extend_a, stair.corner_extend_b, stair.corner_invert)

    route = path(stair)
    vertices, faces = sweep.build_mesh(
        route, stair.width, stair.height, stair.offset, stair.steps, effective_base(stair),
        stair.margin_start, stair.margin_end, stair.smoothness, start_drop(stair))
    if stair.shape == paths.CIRCULAR and stair.use_column:
        radius = stair.column_radius
        if stair.column_auto:
            # Its flat sides touch the inner edge, so no gap is left.
            radius = route.inner / math.cos(math.pi / stair.column_segments)
        railing.add(vertices, faces,
                    sweep.build_column(radius, *column_span(stair), stair.column_segments))
    return vertices, faces
