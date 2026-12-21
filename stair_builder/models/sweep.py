"""Mesh of a stair that follows a path, built from vertical sections. Pure Python."""
import math

from .geometry import INVERTED, SOLID, base_lift, clamp_margin_end


COLUMN_SEGMENTS = 48
MAX_SECTION_ANGLE = math.radians(45.0)
LEVEL_EPSILON = 1e-6
STATION_EPSILON = 1e-4


class _Builder:
    def __init__(self, path, width):
        self.path = path
        self.half = width / 2.0
        self.vertices = []
        self.faces = []

    def station(self, s, levels):
        """Add a section and return [(z, left vertex, right vertex)], bottom up."""
        (x0, y0), (x1, y1) = self.path.sides(s, self.half)
        section = []
        for z in sorted(levels):
            if section and z - section[-1][0] < LEVEL_EPSILON:
                continue
            index = len(self.vertices)
            self.vertices += ((x0, y0, z), (x1, y1, z))
            section.append((z, index, index + 1))
        return section

    def column(self, a, b, low_a, high_a, low_b, high_b):
        """Solid between two sections: both sides, the top and the bottom."""
        a = _between(a, low_a, high_a)
        b = _between(b, low_b, high_b)
        if len(a) == 2 and len(b) == 2:
            (_, a0, a1), (_, a2, a3) = a
            (_, b0, b1), (_, b2, b3) = b
            self.faces += ((a0, a2, b2, b0), (b1, b3, a3, a1), (a3, b3, b2, a2), (a0, b0, b1, a1))
            return
        for face in ((*[v[1] for v in a], *[v[1] for v in reversed(b)]),
                     (*[v[2] for v in b], *[v[2] for v in reversed(a)]),
                     (a[-1][2], b[-1][2], b[-1][1], a[-1][1]),
                     (a[0][1], b[0][1], b[0][2], a[0][2])):
            # Next to a section with no height, corners repeat.
            corners = tuple(v for i, v in enumerate(face) if v != face[i - 1])
            if len(corners) > 2:
                self.faces.append(corners)

    def wall(self, section, low, high, forward):
        """Vertical face across the width, looking forward or backward."""
        levels = _between(section, low, high)
        for (_, left0, right0), (_, left1, right1) in zip(levels, levels[1:]):
            face = (right0, right1, left1, left0)
            self.faces.append(face[::-1] if forward else face)


def _between(section, low, high):
    if section[0][0] >= low - LEVEL_EPSILON and section[-1][0] <= high + LEVEL_EPSILON:
        return section
    return [v for v in section if low - LEVEL_EPSILON <= v[0] <= high + LEVEL_EPSILON]


def build_mesh(path, width, height, offset, steps, base_type,
               margin_start=0.0, margin_end=0.0, smoothness=4, start_drop=0.0):
    """Return (vertices, faces) of a closed stair along `path`."""
    run, rise = path.length / steps, height / steps
    lift = base_lift(offset, base_type)
    top_end = lift + height
    inverted = base_type == INVERTED
    solid = base_type == SOLID

    ramp_start = min(max(margin_start, 0.0), path.length)
    ramp_end = height - clamp_margin_end(margin_end, lift, height)
    ramp_run = path.length - ramp_start

    def underside(step, s):
        if solid:
            return 0.0
        if inverted:
            return step * rise
        if ramp_run < STATION_EPSILON:
            return 0.0 - start_drop
        if s <= ramp_start:
            return 0.0 - start_drop
        return (ramp_end + start_drop) * (s - ramp_start) / ramp_run - start_drop

    # A straight path needs no extra sections.
    parts = 1
    if path.angle:
        parts = max(smoothness, math.ceil(abs(path.angle) / steps / MAX_SECTION_ANGLE - 1e-9))

    build = _Builder(path, width)
    previous = None  # section shared with the step before
    for step in range(steps):
        stops = [(step + i / parts) * run for i in range(parts + 1)]
        if not inverted and not solid and all(abs(ramp_start - s) > STATION_EPSILON for s in stops) \
                and stops[0] < ramp_start < stops[-1]:
            stops = sorted(stops + [ramp_start])
        top = lift + (step + 1) * rise

        if previous is None:
            low = underside(step, stops[0])
            previous = build.station(stops[0], (low, top))
            build.wall(previous, low, top, forward=False)
        else:
            build.wall(previous, top - rise, top, forward=False)

        for index, (s0, s1) in enumerate(zip(stops, stops[1:])):
            low0, low1 = underside(step, s0), underside(step, s1)
            levels = [low1, top]
            last_of_step = index == len(stops) - 2
            if last_of_step and step < steps - 1:
                levels += [underside(step + 1, s1), top + rise]
            section = build.station(s1, levels)
            build.column(previous, section, low0, top, low1, top)
            if last_of_step and inverted and step < steps - 1:
                build.wall(section, low1, low1 + rise, forward=True)
            previous = section
    # No end wall when the ramp reaches the very top.
    build.wall(previous, underside(steps - 1, path.length), top_end, forward=True)
    return build.vertices, build.faces


def build_column(radius, bottom, top, segments):
    """Return (vertices, faces) of a closed prism around the origin."""
    vertices = []
    for z in (bottom, top):
        for i in range(segments):
            angle = 2.0 * math.pi * i / segments
            vertices.append((radius * math.cos(angle), radius * math.sin(angle), z))
    faces = [tuple(reversed(range(segments))), tuple(range(segments, 2 * segments))]
    for a in range(segments):
        b = (a + 1) % segments
        faces.append((a, b, b + segments, a + segments))
    return vertices, faces
