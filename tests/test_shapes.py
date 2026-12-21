"""Curved and circular stairs.

blender --background --factory-startup --python-exit-code 1 --python tests/test_shapes.py -- [old.blend]
"""
import itertools
import math
import os
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import stair_builder
from stair_builder.controllers.placement import Drag
from stair_builder.models import layout, mesh as meshes
from stair_builder.models import paths as curves

checked = 0
near = lambda a, b, e=1e-4: abs(a - b) < e


def put(stair, **values):
    with meshes.batch(stair):
        for name, value in values.items():
            setattr(stair, name, value)


def check(obj, label):
    global checked
    stair, mesh = obj.stair, obj.data
    assert not mesh.validate(), label + " invalid"
    bm = bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges), label + " open or flipped"
    assert all(len(v.link_faces) >= 3 for v in bm.verts), label + " loose"
    small = min(f.calc_area() for f in bm.faces)
    assert small > 1e-10, f"{label} degenerate face {small}"
    volume = bm.calc_volume(signed=True)
    # Treads look up: their area is the same as the plan of the stair.
    ups = sum(f.calc_area() for f in bm.faces if f.normal.z > 0.9999)
    bm.free()
    assert volume > 0, label + " inward"
    route = layout.path(stair)
    plan = route.length * stair.width
    if not stair.use_column:
        # Straight sections cover sin(a)/a of the arc; a ramp start may split one more.
        angle = abs(route.angle) / stair.steps
        angle /= max(stair.smoothness, math.ceil(angle / math.radians(45) - 1e-9))
        least = plan * (math.sin(angle) / angle if angle else 1.0)
        assert least * 0.999 <= ups <= plan * 1.001, (label, least, ups, plan)
    zs = [v.co.z for v in mesh.vertices]
    assert near(min(zs), 0) and near(max(zs), layout.total_height(stair)), label
    checked += 1


def radii(obj):
    r = [v.co.xy.length for v in obj.data.vertices]
    return min(r), max(r)


stair_builder.register()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.mesh.stair_add()
obj = bpy.context.active_object
s = obj.stair
view = bpy.context.view_layer

# Meshes
for base, steps, smooth, offset, (m0, m1) in itertools.product(
        ('SLAB', 'INVERTED', 'SOLID'), (1, 2, 10, 200), (1, 4), (0.0, 0.2, 3.0),
        ((0, 0), (0.5, 0.4), (99, 99), (0, -99), (0.5, -99))):
    put(s, base_type=base, steps=steps, smoothness=smooth, offset=offset,
        margin_start=m0, margin_end=m1, height=2, width=1)
    for length, curve in ((3, 0), (3, 0.8), (3, -0.8), (3, 99), (0.4, -99)):
        put(s, shape='CURVED', length=length, curvature=curve)
        assert layout.effective_base(s) == base
        check(obj, f"curved {base} {steps} {smooth} {offset} {m0}/{m1} L{length} c{curve}")
    for inner, turns, reverse in ((0, 1, False), (0.5, 0.1, True), (0.5, 2.3, False), (2, 5, True)):
        put(s, shape='CIRCULAR', inner_radius=inner, sweep=turns * 2 * math.pi, reverse=reverse)
        check(obj, f"circular {base} {steps} {smooth} {offset} {m0}/{m1} r{inner} t{turns}")

# Aimed ends
for base, steps, (b0, b1) in itertools.product(
        ('SLAB', 'INVERTED', 'SOLID'), (2, 12, 100),
        ((0.6, 0), (0, -0.6), (0.8, 0.8), (-1.5708, -1.5708), (1.5708, -1.5708))):
    for length, curve, width in ((3, 0, 1), (3, 0.8, 1), (6, -1.5, 0.5), (1, 0.2, 2)):
        put(s, shape='CURVED', base_type=base, steps=steps, smoothness=4, offset=0.2, margin_start=0.3,
            margin_end=0, length=length, curvature=curve, width=width, start_bend=b0, end_bend=b1)
        route = layout.path(s)
        label = f"bent {base} {steps} {b0}/{b1} L{length} c{curve} w{width}"
        assert not obj.data.validate(), label
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), label
        assert min(f.calc_area() for f in bm.faces) > 1e-10 and bm.calc_volume(signed=True) > 0, label
        bm.free()
        assert math.dist(route.at(0), (0, 0)) < 1e-6 and math.dist(route.at(route.length), (length, 0)) < 1e-6, label
        assert route._tightest() >= width / 2 * 0.99, (label, route._tightest())
        if route.share > 0.999:
            half = route.arc.angle / 2
            for where, want in ((0, half + b0), (route.length, -half + b1)):
                x, y = route.direction(where)
                assert abs(math.remainder(math.atan2(y, x) - want, 2 * math.pi)) < 1e-4, label
        checked += 1
# A tiny bend is the arc itself
put(s, length=3, curvature=0.8, width=1, start_bend=0, end_bend=0)
arc = layout.path(s)
put(s, start_bend=1e-7)
bent = layout.path(s)
assert all(math.dist(arc.at(arc.length * i / 9, 0.5), bent.at(bent.length * i / 9, 0.5)) < 1e-4 for i in range(10))
put(s, start_bend=0, margin_start=0)

# Bezier mode starts from the curve there was, and does not limit its handles
put(s, shape='CURVED', base_type='SLAB', length=3, curvature=0.8, width=1, steps=12,
    smoothness=4, start_bend=0, end_bend=0, offset=0.2)
arc = layout.path(s)
s.bezier = True
curve = layout.path(s)
for i in range(11):
    assert math.dist(arc.at(arc.length * i / 10), curve.at(curve.length * i / 10)) < 0.01, i
assert "curvature" not in layout.handles(s) and not curve.crosses(1)
for base, (a, b) in itertools.product(('SLAB', 'INVERTED', 'SOLID'), (
        ((1, 2), (-1, 2)), ((1, 3), (-1, -3)), ((6, 8), (-6, 8)), ((0, 0), (0, 0)),
        ((5, 0.2), (-5, -0.2)), ((-2, 1), (2, 1)))):
    put(s, base_type=base, start_handle=a, end_handle=b)
    route = layout.path(s)
    assert math.dist(route.at(route.length), (3, 0)) < 1e-6
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    assert not obj.data.validate() and all(e.is_manifold for e in bm.edges), (base, a, b)
    bm.free()
    checked += 1
put(s, start_handle=(6, 8), end_handle=(-6, 8))
assert math.isclose(s.start_handle[1], 8) and layout.path(s).length > 10
put(s, start_handle=(4, 0.5), end_handle=(2, 0.5))
assert layout.path(s).crosses(3)
s.bezier = False
assert abs(layout.path(s).length - arc.length) < 1e-6
s.bezier = True
assert math.isclose(s.start_handle[0], 4), "handles are kept"

# Moving a point keeps the handles pointing the same way
obj.matrix_basis.identity()
put(s, base_type='SLAB', length=3, height=2, start_handle=(1, 1), end_handle=(-1, 0.5))
view.update()
session = Drag(obj)
session.move("end", Vector((1, 3, session.points["end"].z)))
view.update()
for name, want in (("start_handle", (1, 1)), ("end_handle", (-1, 0.5))):
    got = obj.matrix_world.to_3x3() @ Vector((*getattr(s, name), 0))
    assert (got.xy - Vector(want)).length < 1e-5, (name, got)
session.cancel()
assert tuple(s.start_handle) == (1, 1) and near(s.length, 3)
obj.matrix_basis.identity()
s.bezier = False

# The center distance has no upper limit
put(s, shape='CIRCULAR', inner_radius=500)
assert near(radii(obj)[0], 500, 0.01)
put(s, inner_radius=0.5)

# The solid base comes back on flat stairs
put(s, base_type='SOLID')
assert s.curved_base == 'SLAB' and s.base_type == 'SOLID'
s.shape = 'STRAIGHT'
assert layout.effective_base(s) == 'SOLID'
s.shape = 'CIRCULAR'
s.curved_base = 'INVERTED'
assert s.base_type == 'INVERTED'

# Circular measurements
put(s, base_type='SLAB', steps=24, smoothness=4, offset=0.2, margin_start=0, margin_end=0,
    inner_radius=0.7, width=1.1, sweep=2.5 * 2 * math.pi, height=5, reverse=False, start_angle=0.4)
low, high = radii(obj)
assert near(low, 0.7) and near(high, 1.8) and near(s.turns, 2.5) and near(s.pitch, 2.0)
s.turns = 3.5
assert near(s.pitch, 2.0) and near(s.height, 7.0)
s.pitch = 3
assert near(s.turns, 3.5) and near(s.height, 10.5)
# Sliding along a curve follows it around instead of jumping
circle = lambda a: (math.cos(a) * 100, math.sin(a) * 100 + a * 10)
value = 0.2
for wanted in [0.2 + i * 0.3 for i in range(30)]:
    value = curves.follow(value, circle(wanted), circle, 0.1, 40, math.radians(2))
    assert near(value, wanted, 1e-2), (value, wanted)
assert curves.follow(1, circle(-3), circle, 0.5, 40, 0.03) >= 0.5
faces = len(obj.data.polygons)
# The column: any radius, or filling up to the stair
for radius, auto, want in ((9, False, 9), (0.2, False, 0.2), (0.2, True, 0.7 / math.cos(math.pi / 48))):
    put(s, use_column=True, column_radius=radius, column_auto=auto)
    check(obj, "column")
    assert len(obj.data.polygons) == faces + 50
    got = max(v.co.xy.length for v in list(obj.data.vertices)[-96:])
    assert near(got, want), (radius, auto, got)
# Vertices and ends of the column
total = layout.total_height(s)
for sides in (3, 4, 17, 256):
    for up, down in ((0, 0), (2, 1.5), (-1, -0.5), (-99, 0), (0, -99)):
        put(s, use_column=True, column_auto=True, column_segments=sides, column_top=up, column_bottom=down)
        assert not obj.data.validate()
        assert len(obj.data.polygons) == faces + sides + 2, sides
        column = list(obj.data.vertices)[-2 * sides:]
        low, high = min(v.co.z for v in column), max(v.co.z for v in column)
        assert near(low, -down) and near(high, max(total + up, -down + 0.01)), (up, down, low, high)
        assert near(max(v.co.xy.length for v in column), 0.7 / math.cos(math.pi / sides))
assert {"column_top", "column_bottom"} <= set(layout.handles(s))
put(s, use_column=False, column_auto=False, column_segments=48, column_top=0, column_bottom=0)
assert "column_top" not in layout.handles(s)

def drag(name, targets):
    view.update()
    session = Drag(obj)
    for target in targets:
        session.move(name, target(session))
        view.update()
    return session, {k: obj.matrix_world @ p for k, p in layout.points(s).items()}


parent = bpy.data.objects.new("Parent", None)
bpy.context.collection.objects.link(parent)
parent.matrix_world = Matrix.LocRotScale(Vector((1, -2, 0.5)), Matrix.Rotation(0.7, 3, 'Z').to_quaternion(), Vector((2, 2, 2)))

for mode, transform, parented in (
        ('XYZ', Matrix.Identity(4), False),
        ('QUATERNION', Matrix.LocRotScale(Vector((3, 1, 2)), Matrix.Rotation(2, 3, 'Z').to_quaternion(), Vector((2, 3, 1.5))), False),
        ('AXIS_ANGLE', Matrix.LocRotScale(Vector((0, 1, 0)), Matrix.Rotation(-1, 3, 'Z').to_quaternion(), Vector((1, 1, 1))), True),
        ('ZYX', Matrix.Rotation(0.3, 4, 'X') @ Matrix.Rotation(1.0, 4, 'Z'), False)):
    obj.rotation_mode = mode
    obj.parent = parent if parented else None

    # Curved: both points land where they are taken and the other one stays
    obj.matrix_basis = transform
    put(s, shape='CURVED', length=3, height=2, curvature=0.8, offset=0.2, reverse=False)
    for name, other in (("end", "start"), ("start", "end")):
        for offset in ((0.5, 1.0, 0.4), (-0.3, -0.6, -0.2)):
            move = Vector(offset)
            session, now = drag(name, [lambda d: d.points[name] + move * 0.5,
                                       lambda d: d.points[name] + move])
            wanted = session.points[name] + move
            assert (now[name] - wanted).length < 1e-3, (mode, name, now[name], wanted)
            assert (now[other] - session.points[other]).length < 1e-3, (mode, name, "other moved")
            session.cancel()
            view.update()
            back = obj.matrix_world @ layout.points(s)[name]
            assert (back - session.points[name]).length < 1e-4, (mode, name, "cancel")
    # Limits: the fixed point still does not move
    session, now = drag("start", [lambda d: d.points["end"] + Vector((0, 0, 5))])
    assert (now["end"] - session.points["end"]).length < 1e-3
    if mode != 'ZYX':  # tilted: straight up is not straight up for the stair
        assert near(s.length, 0.1) and near(s.height, 0.05), (mode, s.length, s.height)

# Circular: the start goes around and the end stays
obj.parent = None
obj.matrix_basis = Matrix.Translation((1, 2, 0))
put(s, shape='CIRCULAR', inner_radius=0.5, width=1, start_angle=0.3, height=2, offset=0.2)
for reverse in (False, True):
    sign = -1 if reverse else 1
    put(s, reverse=reverse, sweep=math.radians(120), start_angle=0.3)

    def at(degrees):
        a = 0.3 + sign * math.radians(degrees)
        return lambda d: Vector((1 + 2 * math.cos(a), 2 + 2 * math.sin(a), 0))

    session, now = drag("start", [at(d) for d in (10, 30, 50)])
    assert near(s.turns, 70 / 360) and (now["end"] - session.points["end"]).length < 1e-3
    session, now = drag("start", [at(d) for d in range(30, -401, -20)])
    assert near(s.turns, (120 + 390) / 360), s.turns
    assert (now["end"] - session.points["end"]).length < 1e-3

# The distance arrow starts at the end and the height arrow reaches it
put(s, sweep=4.0, height=3, inner_radius=0.8, offset=0.3, margin_start=0, margin_end=0)
end = layout.points(s)["end"]
for name, value in (("inner_radius", s.inner_radius), ("height", s.height)):
    origin, direction = layout.handles(s)[name]
    assert (origin + direction * value - end).length < 1e-5, name
assert "turns" not in layout.handles(s) and "margin_start" not in layout.handles(s)

# Handle values in world units
put(s, shape='CURVED', length=3, curvature=0.5, width=1)
obj.scale = (2, 3, 4)
assert near(s.handle_curvature, 1.5) and near(s.handle_width, 1.5)
s.handle_curvature = -3
assert near(s.curvature, -1)
obj.scale = (1, 1, 1)
s.shape = 'CIRCULAR'
assert near(s.handle_width, 1)

# Save, reopen, duplicate, convert
put(s, inner_radius=0.9, sweep=9, reverse=True, use_column=True)
path = os.path.join(tempfile.mkdtemp(), "shapes.blend")
name = obj.name
bpy.ops.wm.save_as_mainfile(filepath=path)
bpy.ops.wm.open_mainfile(filepath=path)
obj = bpy.data.objects[name]
s = obj.stair
assert s.shape == 'CIRCULAR' and near(s.sweep, 9) and s.reverse and s.use_column
copy = obj.copy()
bpy.context.collection.objects.link(copy)
copy.stair.inner_radius = 3
assert near(s.inner_radius, 0.9) and copy.data != obj.data
check(obj, "reopened")
bpy.context.view_layer.objects.active = obj
assert bpy.ops.object.stair_to_mesh() == {'FINISHED'} and not obj.stair.is_stair

# File saved by 1.3.2
old = sys.argv[-1]
if old.endswith(".blend"):
    bpy.ops.wm.open_mainfile(filepath=old)
    obj = bpy.data.objects["Stair"]
    before = [tuple(v.co) for v in obj.data.vertices]
    assert obj.stair.is_stair and obj.stair.shape == 'STRAIGHT' and obj.stair.steps == 7
    meshes.rebuild(obj)
    assert before == [tuple(v.co) for v in obj.data.vertices]
    print("OLD FILE OK")

stair_builder.unregister()
print(f"SHAPES PASSED ({checked} meshes checked)")
