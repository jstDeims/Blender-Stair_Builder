"""Railings on the sides of a stair: a base, posts and horizontal rails. Pure Python.

A side is any object with `sides(s, half)`, giving the ground points `half` to the
left and to the right of the line the railing follows, `s` along the run.
"""
import math

from .geometry import INVERTED, MIN_THICKNESS, SOLID
from .sweep import _Builder

RAMP = 'RAMP'
STEPS = 'STEPS'
MAX_RAILS = 8


def nose_line(s, length, height, lift, steps):
    """Height of the line over the front edge of the steps, flat above the last one."""
    return min(lift + height / steps + s * height / length, lift + height)


def rail_heights(count, height, custom=None):
    """Height of each horizontal rail above the base."""
    if custom:
        return list(custom[:count])
    return [height * (i + 1) / count for i in range(count)]


class Base:
    """Top and bottom of the base a railing stands on."""

    def __init__(self, length, height, lift, steps, shape, under, offset, depth, rise_top=0.0, drop=0.0):
        self.length, self.height, self.lift, self.steps = length, height, lift, steps
        self.shape, self.under, self.offset, self.depth = shape, under, offset, depth
        # `rise_top` moves the top only; `drop` follows the lowered start of the stair.
        self.rise_top, self.drop = rise_top, drop
        self.run, self.rise = length / steps, height / steps

    def step_at(self, s):
        return min(max(int(s / self.run), 0), self.steps - 1)

    def line(self, s):
        """Height posts and rails are measured from."""
        return nose_line(s, self.length, self.height, self.lift, self.steps) + self.offset + self.rise_top

    def levels(self, s, step):
        """(bottom, top) at `s`, taken as part of `step`."""
        if self.shape == STEPS:
            top = self.lift + (step + 1) * self.rise
        else:
            top = nose_line(s, self.length, self.height, self.lift, self.steps)
        foot = step * self.run if self.under == INVERTED else s
        sunk = self.drop * (1.0 - foot / self.length)
        if self.under == SOLID:
            bottom = 0.0 - sunk
        else:
            bottom = max(self.lift + foot * self.height / self.length + self.offset - self.depth - sunk,
                         0.0 - self.drop)
        return bottom, max(top + self.offset + self.rise_top, bottom + MIN_THICKNESS)


def _stations(length, extra):
    """Sorted distances from 0 to `length`, without nearly equal ones."""
    found = [0.0]
    for s in sorted(extra):
        if found[-1] + 1e-5 < s < length - 1e-5:
            found.append(s)
    found.append(length)
    return found


def build_base(side, base, width, segments):
    """Closed mesh of the base along one side."""
    breaks = [i * base.run for i in range(1, base.steps)]
    breaks += [base.length * i / segments for i in range(1, segments)]
    if base.under != SOLID:
        # Where the underside reaches the ground.
        breaks.append((base.depth - base.offset - base.lift) * base.length / (base.height + base.drop))
    stops = _stations(base.length, breaks)
    spans = [(s0, s1, base.step_at((s0 + s1) / 2.0)) for s0, s1 in zip(stops, stops[1:])]
    ends = [(base.levels(s0, step), base.levels(s1, step)) for s0, s1, step in spans]

    builder = _Builder(side, width)
    (low, high), _ = ends[0]
    previous = builder.station(0.0, (low, high))
    builder.wall(previous, low, high, forward=False)
    for index, ((s0, s1, _), ((low0, high0), (low1, high1))) in enumerate(zip(spans, ends)):
        last = index == len(spans) - 1
        next_low, next_high = (low1, high1) if last else ends[index + 1][0]
        section = builder.station(s1, (low1, high1, next_low, next_high))
        builder.column(previous, section, low0, high0, low1, high1)
        if last:
            builder.wall(section, low1, high1, forward=True)
        else:
            # Where the next part is higher or lower, a wall closes the difference.
            for here, there, rising in ((high1, next_high, False), (low1, next_low, True)):
                if abs(there - here) > 1e-6:
                    builder.wall(section, min(here, there), max(here, there),
                                 forward=rising == (there > here))
        previous = section
    return builder.vertices, builder.faces


def _frame(side, s):
    """(center, unit vector to the left) on the ground at `s`."""
    (x0, y0), (x1, y1) = side.sides(s, 0.5)
    size = math.hypot(x0 - x1, y0 - y1) or 1.0
    return ((x0 + x1) / 2.0, (y0 + y1) / 2.0), ((x0 - x1) / size, (y0 - y1) / size)


def _ring(count, thickness):
    """Corners of a cross section: 4 give a square, many give a circle."""
    radius = thickness / 2.0 / math.cos(math.pi / count)
    return [(radius * math.cos(math.pi * (2 * i + 1) / count), radius * math.sin(math.pi * (2 * i + 1) / count))
            for i in range(count)]


def _prism(rings):
    """Closed tube through rings with the same number of corners."""
    count = len(rings[0])
    vertices = [point for ring in rings for point in ring]
    last = len(vertices) - count
    faces = [tuple(reversed(range(count))), tuple(range(last, last + count))]
    for first in range(0, last, count):
        for a in range(count):
            b = (a + 1) % count
            faces.append((first + a, first + b, first + b + count, first + a + count))
    return vertices, faces


def build_post(side, s, bottom, top, thickness, corners):
    (x, y), (lx, ly) = _frame(side, s)
    # Forward is a quarter turn clockwise from the left.
    fx, fy = ly, -lx
    ring = _ring(corners, thickness)
    return _prism([[(x + fx * a + lx * b, y + fy * a + ly * b, z) for a, b in ring] for z in (bottom, top)])


def end_direction(side, base, at_end):
    """Unit vector along which the rails carry on beyond one end."""
    step = base.length * 1e-3
    here, inside = (base.length, base.length - step) if at_end else (0.0, step)
    a, b = ((*_frame(side, s)[0], base.line(s)) for s in (here, inside))
    size = math.dist(a, b) or 1.0
    return tuple((p - q) / size for p, q in zip(a, b))


def build_rail(side, heights, stations, thickness, corners, tips=(None, None)):
    """A bar through (center of the side at `s`, height) for every station.

    `tips` are the vectors it carries on by before the first and after the last one.
    """
    frames = [_frame(side, s) for s in stations]
    centers = [(x, y, z) for ((x, y), _), z in zip(frames, heights)]
    start, end = tips
    if start:
        frames.insert(0, frames[0])
        centers.insert(0, tuple(c + t for c, t in zip(centers[0], start)))
    if end:
        frames.append(frames[-1])
        centers.append(tuple(c + t for c, t in zip(centers[-1], end)))
    ring = _ring(corners, thickness)
    rings = []
    for i, ((x, y, z), (_, (lx, ly))) in enumerate(zip(centers, frames)):
        before, after = centers[max(i - 1, 0)], centers[min(i + 1, len(centers) - 1)]
        tx, ty, tz = (b - a for a, b in zip(before, after))
        # Up is at right angles with both the way the rail goes and the left.
        ux, uy, uz = -tz * ly, tz * lx, tx * ly - ty * lx
        size = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
        rings.append([(x + lx * a + ux / size * b, y + ly * a + uy / size * b, z + uz / size * b)
                      for a, b in ring])
    return _prism(rings)


def add(vertices, faces, part):
    """Append the (vertices, faces) of another closed mesh."""
    first = len(vertices)
    vertices += part[0]
    faces += [tuple(v + first for v in face) for face in part[1]]


def build(sides, base, *, base_width, segments, corners, posts, post_thickness, height, heights,
          rail_thickness, extend=(0.0, 0.0)):
    """Return (vertices, faces) of the railings along every side."""
    vertices, faces = [], []
    length = base.length
    stations = _stations(length, [length * i / segments for i in range(1, segments)] + [length - base.run])
    top = max(heights, default=height)

    for side in sides:
        add(vertices, faces, build_base(side, base, base_width, segments))
        inset = post_thickness / 2.0
        for i in range(posts):
            s = length / 2.0 if posts == 1 else inset + i * (length - 2.0 * inset) / (posts - 1)
            # Standing on the lower of the two edges, sunk into the base.
            low, foot = min((base.levels(s, base.step_at(s + d)) for d in (-inset, inset)), key=lambda e: e[1])
            sunk = min(2.0 * post_thickness, (foot - low) / 2.0)
            add(vertices, faces, build_post(side, s, foot - sunk, max(base.line(s) + top, foot + MIN_THICKNESS),
                                            post_thickness, corners))
        tips = [[c * size for c in end_direction(side, base, at_end)] if size > 0.0 else None
                for at_end, size in enumerate(extend)]
        for rail in heights:
            add(vertices, faces, build_rail(side, [base.line(s) + rail for s in stations], stations,
                                            rail_thickness, corners, tips))
    return vertices, faces
