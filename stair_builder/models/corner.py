"""Mesh of a corner stair, climbed from two or more sides. Pure Python.

The side profile of a flat stair is wrapped around a corner: every point of the
profile becomes an outline made of straight faces at its distance from the center.
"""
import math

MIN_ANGLE = math.radians(10.0)
# All the way round.
MAX_ANGLE = math.tau
MAX_SEGMENTS = 64
MAX_FACE_TURN = math.radians(90.0)
# From here the two straight stretches would run into each other, so they are left out.
HALF_TURN = math.pi
# What it goes back to when the stair opens and nothing says otherwise.
QUARTER_TURN = math.pi / 2.0


def is_full(angle):
    """Whether the stair goes all the way round."""
    return angle >= MAX_ANGLE - 1e-6


def min_segments(angle):
    """Fewest faces that keep every one of them within a quarter turn.

    Past a half turn there are always four; exactly half a turn may have three.
    """
    if angle > HALF_TURN + 1e-6:
        return 4
    if angle >= HALF_TURN - 1e-6:
        return 3
    return max(math.ceil(angle / MAX_FACE_TURN - 1e-5), 1)


def extends(angle, extend_a, extend_b):
    """The straight stretches at both ends; a half turn or more has none."""
    return (0.0, 0.0) if angle >= HALF_TURN - 1e-6 else (extend_a, extend_b)


def radius_at(x, length, inner, invert):
    """Distance from the center of a point `x` along the run of the stair.

    Normally the stair climbs towards the center and its far end closes there.
    Inverted, it climbs away from the center, starting `inner` from it.
    """
    if invert:
        return inner + x
    return inner + length - x if x < length - 1e-6 else 0.0


def outline(radius, angle, segments, extend_a, extend_b):
    """Ground points of the faces at `radius`, from one limit of the corner to the other."""
    step = angle / segments
    reach = radius / math.cos(step / 2.0)
    points = [(radius, -extend_a)]
    points += [(reach * math.cos((k + 0.5) * step), reach * math.sin((k + 0.5) * step))
               for k in range(segments)]
    c, s = math.cos(angle), math.sin(angle)
    points.append((radius * c - extend_b * s, radius * s + extend_b * c))
    return points


def build_mesh(profile, length, inner, angle, segments, extend_a, extend_b, invert):
    """Return (vertices, faces) of a closed stair from its (x, z) side profile."""
    full = is_full(angle)
    if full:
        # The stored angle is a little off a whole turn: the last outline must be the first.
        angle = MAX_ANGLE
    segments = max(segments, min_segments(angle))
    extend_a, extend_b = extends(angle, extend_a, extend_b)
    vertices, known = [], {}

    def vertex(point):
        x, y, z = point
        key = (round(x, 6), round(y, 6), round(z, 6))
        if key not in known:
            known[key] = len(vertices)
            vertices.append(point)
        return known[key]

    rings = [outline(radius_at(x, length, inner, invert), angle, segments, extend_a, extend_b)
             for x, _ in profile]
    stations = [[vertex((*ring[j], z)) for ring, (_, z) in zip(rings, profile)]
                for j in range(segments + 2)]

    count = len(profile)
    # All the way round the last outline is the first one: nothing to close.
    faces = [] if full else [stations[0][::-1], stations[-1][:]]
    for near, far in zip(stations, stations[1:]):
        faces += [[near[a], near[(a + 1) % count], far[(a + 1) % count], far[a]] for a in range(count)]

    closed = []
    for face in faces:
        # Outlines meet at the center, where corners repeat.
        corners = [v for i, v in enumerate(face) if v != face[i - 1]]
        if len(set(corners)) > 2:
            # Climbing towards the center mirrors the profile, and with it the faces.
            closed.append(tuple(corners if invert else corners[::-1]))
    return vertices, closed
