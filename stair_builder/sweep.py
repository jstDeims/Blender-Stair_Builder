"""Stairs that follow a curve: an arc or a helix. Pure Python, no bpy.

A path maps a distance along the center line, plus a lateral offset to its left,
to a point on the ground plane. The mesh is built from vertical sections placed
along that path.
"""
import bisect
import math

from .geometry import INVERTED, SOLID, base_lift

STRAIGHT = 'STRAIGHT'
CURVED = 'CURVED'
CIRCULAR = 'CIRCULAR'

MIN_INNER_RADIUS = 0.01
MAX_ARC = math.radians(270.0)
MIN_SWEEP = math.radians(10.0)
MAX_TURNS = 20
COLUMN_SEGMENTS = 48
MAX_BEND = math.radians(90.0)
SAMPLES = 300
# Where the curvature is looked at; just inside, as an end may have no direction.
BEND_SAMPLES = [min(max(i / 120.0, 1e-5), 1.0 - 1e-5) for i in range(121)]
MAX_SECTION_ANGLE = math.radians(45.0)
LEVEL_EPSILON = 1e-6
STATION_EPSILON = 1e-4


def limit_curvature(length, width, curvature):
    """Closest curvature that keeps the inner edge from folding over itself."""
    limit = length / 2.0 * math.tan(MAX_ARC / 4.0)
    radius = width / 2.0 + MIN_INNER_RADIUS
    if length / 2.0 < radius:
        limit = min(limit, radius - math.sqrt(radius ** 2 - length ** 2 / 4.0))
    return min(max(curvature, -limit), limit)


class ArcPath:
    """From (0, 0) to (length, 0), bulging `curvature` towards +Y at the middle."""

    def __init__(self, length, width, curvature):
        self.chord = length
        self.curvature = limit_curvature(length, width, curvature)
        self.angle = 4.0 * math.atan(2.0 * self.curvature / length)
        self.straight = abs(self.angle) < 1e-5
        if self.straight:
            self.angle = 0.0
            self.length = length
        else:
            self.radius = length / (2.0 * math.sin(self.angle / 2.0))
            self.length = self.radius * self.angle
            self.center = (length / 2.0, self.curvature - self.radius)

    def _heading(self, s):
        return self.angle * (0.5 - s / self.length)

    def at(self, s, lateral=0.0):
        if self.straight:
            return s, lateral
        heading = self._heading(s)
        reach = self.radius + lateral
        return (self.center[0] - reach * math.sin(heading),
                self.center[1] + reach * math.cos(heading))

    def direction(self, s):
        heading = self._heading(s)
        return math.cos(heading), math.sin(heading)

    def sample(self, s):
        """Point and direction together: (x, y, dx, dy)."""
        if self.straight:
            return s, 0.0, 1.0, 0.0
        dx, dy = self.direction(s)
        return self.center[0] - self.radius * dy, self.center[1] + self.radius * dx, dx, dy

    def sides(self, s, half):
        x, y, dx, dy = self.sample(s)
        return (x - half * dy, y + half * dx), (x + half * dy, y - half * dx)


class BentPath:
    """An arc whose two ends are aimed somewhere else, blending along its length.

    The end points stay. `start_bend` and `end_bend` are added to the direction
    the arc would have at each end, so zero gives the arc itself.
    """

    def __init__(self, length, width, curvature, start_bend, end_bend):
        self.arc = ArcPath(length, width, curvature)
        half = self.arc.angle / 2.0
        size = self.arc.length

        def change(heading, bend):
            return (size * (math.cos(heading + bend) - math.cos(heading)),
                    size * (math.sin(heading + bend) - math.sin(heading)))

        self.wanted = (change(half, start_bend), change(-half, end_bend))
        # Less bend where the inner edge would fold over itself.
        room = width / 2.0 + MIN_INNER_RADIUS
        self.share = 1.0
        self._aim(1.0)
        self.bends = self._bends()
        if self._tightest() < room:
            low, high = 0.0, 1.0
            for _ in range(12):
                middle = (low + high) / 2.0
                self._aim(middle)
                if self._tightest() < room:
                    high = middle
                else:
                    low = middle
            self.share = low
            self._aim(low)
        self._tabulate()

    def _tabulate(self):
        """Distance along the curve at evenly spaced parameters."""
        self.table = [0.0]
        self.angle = total = 0.0
        x0, y0, *_ = self._sample(0.0)
        heading = self._direction(0.0)
        for i in range(1, SAMPLES + 1):
            x, y, vx, vy = self._sample(i / SAMPLES)
            ahead = math.atan2(vy, vx) if math.hypot(vx, vy) >= 1e-6 else self._direction(i / SAMPLES)
            total += math.hypot(x - x0, y - y0)
            self.table.append(total)
            self.angle += abs(math.remainder(ahead - heading, 2.0 * math.pi))
            x0, y0, heading = x, y, ahead
        self.length = total

    def _aim(self, share):
        self.changes = tuple((share * x, share * y) for x, y in self.wanted)

    def _sample(self, u):
        """Point and velocity at a parameter: (x, y, vx, vy)."""
        x, y, cx, cy = self.arc.sample(u * self.arc.length)
        (ax, ay), (bx, by) = self.changes
        size, v = self.arc.length, u - 1.0
        a, b = u * v * v, u * u * v
        da, db = (3.0 * u - 1.0) * v, u * (3.0 * u - 2.0)
        return (x + a * ax + b * bx, y + a * ay + b * by,
                size * cx + da * ax + db * bx, size * cy + da * ay + db * by)

    def _velocity(self, u):
        return self._sample(u)[2:]

    def _direction(self, u):
        x, y = self._velocity(u)
        if math.hypot(x, y) < 1e-6:
            # A handle of no length leaves its end without a direction: look just inside.
            x, y = self._velocity(min(max(u, 1e-4), 1.0 - 1e-4))
        return math.atan2(y, x)

    def _bends(self):
        """What `_tightest` needs of the arc, which stays while its ends are aimed."""
        size, angle = self.arc.length, self.arc.angle
        found = []
        for u in BEND_SAMPLES:
            _, _, cx, cy = self.arc.sample(u * size)
            found.append((size * cx, size * cy, size * angle * cy, -size * angle * cx,
                          (3.0 * u - 1.0) * (u - 1.0), u * (3.0 * u - 2.0),
                          6.0 * u - 4.0, 6.0 * u - 2.0))
        return found

    def _tightest(self):
        """Smallest radius of the curve."""
        (ax, ay), (bx, by) = self.changes
        return _smallest_radius(
            (vx + a * ax + b * bx, vy + a * ay + b * by,
             wx + da * ax + db * bx, wy + da * ay + db * by)
            for vx, vy, wx, wy, a, b, da, db in self.bends)

    def _parameter(self, s):
        s = min(max(s, 0.0), self.length)
        i = min(max(bisect.bisect_left(self.table, s), 1), SAMPLES)
        low, high = self.table[i - 1], self.table[i]
        inside = (s - low) / (high - low) if high > low else 0.0
        return (i - 1 + inside) / SAMPLES

    def sides(self, s, half):
        """Points at `half` to the left and to the right of the center line."""
        u = self._parameter(s)
        x, y, vx, vy = self._sample(u)
        speed = math.hypot(vx, vy)
        if speed < 1e-6:
            heading = self._direction(u)
            vx, vy, speed = math.cos(heading), math.sin(heading), 1.0
        dx, dy = half * vy / speed, half * vx / speed
        return (x - dx, y + dy), (x + dx, y - dy)

    def at(self, s, lateral=0.0):
        return self.sides(s, lateral)[0]

    def direction(self, s):
        heading = self._direction(self._parameter(s))
        return math.cos(heading), math.sin(heading)


class BezierPath(BentPath):
    """A cubic Bezier from (0, 0) to (length, 0). Nothing limits its handles.

    Each handle is the vector from its end point to its control point.
    """

    def __init__(self, length, start_handle, end_handle):
        # Coefficients of u cubed, u squared and u, for x and y.
        self.cubic = tuple(
            (end - 3.0 * b + 3.0 * a, 3.0 * b - 6.0 * a, 3.0 * a)
            for a, b, end in ((start_handle[0], length + end_handle[0], length),
                              (start_handle[1], end_handle[1], 0.0)))
        self.radius = None
        self.share = 1.0
        self._tabulate()

    def _sample(self, u):
        (ax, bx, cx), (ay, by, cy) = self.cubic
        return (((ax * u + bx) * u + cx) * u, ((ay * u + by) * u + cy) * u,
                (3.0 * ax * u + 2.0 * bx) * u + cx, (3.0 * ay * u + 2.0 * by) * u + cy)

    def crosses(self, width):
        """Whether the inner edge folds over itself somewhere."""
        if self.radius is None:
            (ax, bx, cx), (ay, by, cy) = self.cubic
            self.radius = _smallest_radius(
                ((3.0 * ax * u + 2.0 * bx) * u + cx, (3.0 * ay * u + 2.0 * by) * u + cy,
                 6.0 * ax * u + 2.0 * bx, 6.0 * ay * u + 2.0 * by) for u in BEND_SAMPLES)
        return self.radius < width / 2.0


def _smallest_radius(moves):
    """Tightest turn among (velocity x, y, acceleration x, y)."""
    smallest = math.inf
    for vx, vy, wx, wy in moves:
        cross = abs(vx * wy - vy * wx)
        if cross > 1e-12:
            smallest = min(smallest, math.hypot(vx, vy) ** 3 / cross)
    return smallest


def handles_of(route):
    """Bezier handles that draw the same curve as an arc or a bent arc."""
    if isinstance(route, BentPath):
        start, end = route._velocity(0.0), route._velocity(1.0)
        return (start[0] / 3.0, start[1] / 3.0), (-end[0] / 3.0, -end[1] / 3.0)
    # The usual Bezier approximation of a circular arc.
    reach = 2.0 * route.chord / (3.0 * (1.0 + math.cos(route.angle / 2.0)))
    (ax, ay), (bx, by) = route.direction(0.0), route.direction(route.length)
    return (ax * reach, ay * reach), (-bx * reach, -by * reach)


class HelixPath:
    """Around (0, 0), counterclockwise unless reversed."""

    def __init__(self, inner_radius, width, start_angle, sweep, reverse):
        self.inner = max(inner_radius, MIN_INNER_RADIUS)
        self.radius = self.inner + width / 2.0
        self.start = start_angle
        self.sign = -1.0 if reverse else 1.0
        self.angle = sweep
        self.length = self.radius * sweep

    def bearing(self, s):
        return self.start + self.sign * self.angle * s / self.length

    def at(self, s, lateral=0.0):
        bearing = self.bearing(s)
        reach = self.radius - self.sign * lateral
        return reach * math.cos(bearing), reach * math.sin(bearing)

    def sides(self, s, half):
        bearing = self.bearing(s)
        c, k = math.cos(bearing), math.sin(bearing)
        left, right = self.radius - self.sign * half, self.radius + self.sign * half
        return (left * c, left * k), (right * c, right * k)

    def direction(self, s):
        bearing = self.bearing(s)
        return -self.sign * math.sin(bearing), self.sign * math.cos(bearing)


def follow(value, target, project, low, high, step):
    """Slide `value` along a curve until its point on screen is closest to `target`.

    It only walks downhill from where it is, so it follows the course of the
    curve instead of jumping to another part of it that looks close.
    """
    def distance(v):
        point = project(v)
        return math.inf if point is None else math.dist(point, target)

    value = min(max(value, low), high)
    best = distance(value)
    for size in (step, step / 4.0, step / 16.0, step / 64.0):
        for _ in range(400):
            near = min((min(max(value + d, low), high) for d in (-size, size)), key=distance)
            found = distance(near)
            if found >= best - 1e-9:
                break
            value, best = near, found
    return value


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
               margin_start=0.0, margin_end=0.0, smoothness=4):
    """Return (vertices, faces) of a closed stair along `path`."""
    run, rise = path.length / steps, height / steps
    lift = base_lift(offset, base_type)
    top_end = lift + height
    inverted = base_type == INVERTED
    solid = base_type == SOLID

    ramp_start = min(max(margin_start, 0.0), path.length)
    ramp_end = height - min(max(margin_end, -lift), height)
    ramp_run = path.length - ramp_start

    def underside(step, s):
        if solid:
            return 0.0
        if inverted:
            return step * rise
        if s <= ramp_start or ramp_run < STATION_EPSILON:
            return 0.0
        return ramp_end * (s - ramp_start) / ramp_run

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
