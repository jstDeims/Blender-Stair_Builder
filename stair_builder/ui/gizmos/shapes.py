"""Triangle lists the handles draw."""
import math

from mathutils import Vector


BALL = 0.13


def ball():
    """Triangles of a low resolution sphere."""
    def point(i, j):
        a, b = math.pi * i / 8, math.pi * j / 8
        return Vector((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a))) * BALL

    triangles = []
    for i in range(8):
        for j in range(16):
            a, b, c, d = point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1)
            if i < 7:
                triangles += [a, b, c]
            if i > 0:
                triangles += [a, c, d]
    return triangles


def arrow(start=BALL, end=1.0):
    tip, base = Vector((0.0, 0.0, end)), end - 0.2
    rim = [Vector((0.07 * math.cos(math.pi * i / 6), 0.07 * math.sin(math.pi * i / 6), base))
           for i in range(12)]
    triangles = box(0.012, 0.012, start, base)
    for a, b in zip(rim, rim[1:] + rim[:1]):
        triangles += [a, b, tip, b, a, Vector((0.0, 0.0, base))]
    return triangles


def box(x, y, z0, z1):
    """Triangles of a box centered on Z."""
    corners = [Vector((a, b, c)) for a in (-x, x) for b in (-y, y) for c in (z0, z1)]
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
             (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    return [corners[q[i]] for q in quads for i in (0, 1, 2, 0, 2, 3)]


def ribbon(points, side, half=0.012):
    """Triangles of a flat band through `points`, widened along `side(point)`."""
    triangles = []
    for a, b in zip(points, points[1:]):
        a0, a1 = a - side(a) * half, a + side(a) * half
        b0, b1 = b - side(b) * half, b + side(b) * half
        triangles += [a0, b0, b1, a0, b1, a1]
    return triangles


# How far a grip sits from the face it moves, in screen-sized units.
GRIP = 0.18


def grip():
    """A flat pad across the Z axis, a little way off the face."""
    return box(0.1, 0.1, GRIP - 0.045, GRIP + 0.045)


def chevrons():
    """Two cones one after the other along Z: pull this way for more."""
    triangles = []
    for base in (GRIP - 0.04, GRIP + 0.09):
        tip = Vector((0.0, 0.0, base + 0.11))
        rim = [Vector((0.09 * math.cos(math.pi * i / 6), 0.09 * math.sin(math.pi * i / 6), base))
               for i in range(13)]
        for a, b in zip(rim, rim[1:]):
            triangles += [a, b, tip, b, a, Vector((0.0, 0.0, base + 0.04))]
    return triangles
