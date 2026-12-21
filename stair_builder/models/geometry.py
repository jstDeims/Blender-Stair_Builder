"""Stair geometry. Pure Python: no bpy, so it can be reasoned about on its own.

The stair runs along +X, rises along +Z and is centered on Y. A side profile is
built in the XZ plane and extruded across the width.
"""
import math

MIN_THICKNESS = 0.01
EPSILON = 1e-6
MAX_STEPS = 200
MIN_LENGTH = 0.1
MIN_HEIGHT = 0.05
FULL_TURN = 2.0 * math.pi

SLAB = 'SLAB'
INVERTED = 'INVERTED'
SOLID = 'SOLID'


def base_lift(offset, base_type):
    """Height of the first step's foot: the base always rests on the ground."""
    return offset if base_type == SOLID else max(offset, MIN_THICKNESS)


def clamp_margin_end(margin_end, lift, height):
    """`margin_end` is relative to the offset: -lift reaches the top of the stair."""
    return min(max(margin_end, -lift), height)


def build_profile(length, height, offset, steps, base_type,
                  margin_start=0.0, margin_end=0.0, start_drop=0.0):
    """Return the closed side profile as (x, z) points, clockwise seen from -Y."""
    run = length / steps
    rise = height / steps
    lift = base_lift(offset, base_type)

    # Walking surface: riser, then tread, for every step.
    points = [(0.0, -start_drop)]
    for i in range(steps):
        z = lift + (i + 1) * rise
        points.append((i * run, z))
        points.append(((i + 1) * run, z))

    # Underside, from the far end back to the start.
    if base_type == SOLID:
        points.append((length, 0.0))
        return _simplify(points)

    # A thicker base pushes the steps up instead of growing below the ground.
    if base_type == INVERTED:
        # The steps above, mirrored: tread first, then riser.
        under = []
        for i in range(steps):
            z = i * rise
            under.append((i * run, z))
            under.append(((i + 1) * run, z))
        under.append((length, height))
        points.extend(reversed(under))
    else:
        # Wall down the far end, ramp, then a flat base back to the start.
        start = min(max(margin_start, 0.0), length)
        end = clamp_margin_end(margin_end, lift, height)
        points.append((length, height - end))
        points.append((start, -start_drop))
        points.append((0.0, -start_drop))
    return _simplify(points)


def _simplify(points):
    """Drop repeated points and points in the middle of a straight edge."""
    unique = []
    for x, z in points:
        if abs(z) < EPSILON:
            z = 0.0
        if unique and abs(x - unique[-1][0]) < EPSILON and abs(z - unique[-1][1]) < EPSILON:
            continue
        unique.append((x, z))
    if len(unique) > 1 and abs(unique[0][0] - unique[-1][0]) < EPSILON \
            and abs(unique[0][1] - unique[-1][1]) < EPSILON:
        unique.pop()

    result = []
    count = len(unique)
    for i, point in enumerate(unique):
        prev, nxt = unique[i - 1], unique[(i + 1) % count]
        ax, az = point[0] - prev[0], point[1] - prev[1]
        bx, bz = nxt[0] - point[0], nxt[1] - point[1]
        cross = ax * bz - az * bx
        if abs(cross) < 1e-10 and ax * bx + az * bz > 0:
            continue
        result.append(point)
    return result


def build_mesh(length, width, height, offset, steps, base_type,
               margin_start=0.0, margin_end=0.0, start_drop=0.0):
    """Return (vertices, faces) of a closed mesh with outward normals."""
    profile = build_profile(length, height, offset, steps, base_type,
                            margin_start, margin_end, start_drop)
    count = len(profile)
    half = width / 2.0

    vertices = [(x, -half, z) for x, z in profile]
    vertices += [(x, half, z) for x, z in profile]

    faces = [
        tuple(reversed(range(count))),
        tuple(range(count, 2 * count)),
    ]
    for a in range(count):
        b = (a + 1) % count
        faces.append((a, b, b + count, a + count))
    return vertices, faces
