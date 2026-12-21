"""Margins, depths, corner stairs and railings.

Run: blender --background --factory-startup --python-exit-code 1 --python tests/test_features.py
"""
import itertools
import math
import sys
from pathlib import Path

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import stair_builder  # noqa: E402

FAILED = []


def check(name, ok, detail=""):
    if not ok:
        FAILED.append("%s %s" % (name, detail))


def solid(obj, label):
    """Every piece is closed, has no flat faces and faces outwards."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    check(label, all(e.is_manifold and e.is_contiguous for e in bm.edges), "open or flipped edges")
    check(label, all(f.calc_area() > 1e-9 for f in bm.faces), "empty faces")
    check(label, not bm.faces or bm.calc_volume(signed=True) > 0.0, "inside out")
    bm.free()


def new_stair(**values):
    bpy.ops.mesh.stair_add()
    obj = bpy.context.active_object
    for name, value in values.items():
        setattr(obj.stair, name, value)
    return obj


def bottom(obj):
    return min(v.co.z for v in obj.data.vertices)


stair_builder.register()
count = 0

bases = ('SLAB', 'INVERTED', 'SOLID')
shapes = ('STRAIGHT', 'CURVED', 'CIRCULAR', 'CORNER')

# Depths
for shape, base, offset, steps in itertools.product(shapes, bases, (0.0, 0.25), (1, 2, 7)):
    obj = new_stair(shape=shape, base_type=base, offset=offset, steps=steps)
    plain = bottom(obj)
    obj.stair.start_drop = 0.5
    slab = base == 'SLAB' or (shape == 'CIRCULAR' and base == 'SOLID')
    check("start depth %s %s %s %s" % (shape, base, offset, steps),
          bottom(obj) < plain - 0.4 if slab else bottom(obj) == plain, bottom(obj))
    solid(obj, "drop %s %s %s %d" % (shape, base, offset, steps))
    obj.stair.use_railing = True
    solid(obj, "drop with railing %s %s %s %d" % (shape, base, offset, steps))
    count += 1
    bpy.data.objects.remove(obj)

# Corner
for base, angle, segments, invert, extend, offset, margin in itertools.product(
        bases, (10, 90, 135, 170), (1, 2, 12), (False, True), (0.0, 0.7), (0.0, 0.2), (0.0, 0.4)):
    obj = new_stair(shape='CORNER', base_type=base, corner_angle=math.radians(angle),
                    corner_segments=segments, corner_invert=invert, offset=offset, margin_start=margin,
                    corner_extend_a=extend, corner_extend_b=extend / 2.0)
    solid(obj, "corner %s %d %d %s %s %s %s" % (base, angle, segments, invert, extend, offset, margin))
    count += 1
    bpy.data.objects.remove(obj)

# Railings
for shape, top, under, offset, depth, steps, corners in itertools.product(
        shapes, ('RAMP', 'STEPS'), bases, (-0.3, 0.0, 0.3), (0.05, 0.6), (1, 9), (4, 12)):
    obj = new_stair(shape=shape, steps=steps)
    bare = len(obj.data.vertices)
    obj.stair.use_railing = True
    obj.stair.rail_base_type = top
    obj.stair.rail_base_under = under
    obj.stair.rail_base_offset = offset
    obj.stair.rail_base_depth = depth
    obj.stair.rail_sides = corners
    label = "railing %s %s %s %s %s %d %d" % (shape, top, under, offset, depth, steps, corners)
    check(label, len(obj.data.vertices) > bare, "nothing added")
    solid(obj, label)
    count += 1
    bpy.data.objects.remove(obj)

# Extensions, top offset, segments and the corner faces
for shape in shapes:
    obj = new_stair(shape=shape, use_railing=True)
    stair = obj.stair
    low = bottom(obj)
    stair.rail_extend_start = stair.rail_extend_end = 0.4
    stair.rail_base_rise = 0.3
    check("rise keeps the start " + shape, abs(bottom(obj) - low) < 0.2, (low, bottom(obj)))
    solid(obj, "extended " + shape)
    stair.rail_segments = 40
    curved = shape in ('CURVED', 'CIRCULAR')
    from stair_builder.models import layout
    check("segments " + shape, layout.rail_segments(stair) == (40 if curved else 1))
    check("segments kept " + shape, stair.rail_segments == 40)
    bpy.ops.object.stair_toggle_railing()
    check("toggle off " + shape, not stair.use_railing)
    bpy.ops.object.stair_toggle_railing()
    check("toggle on " + shape, stair.use_railing)

obj = new_stair()
obj.stair.use_railing, obj.stair.rail_base_width = True, 0.4
ys = [v.co.y for v in obj.data.vertices]
check("base beside the stair", abs(max(ys) - (obj.stair.width / 2 + 0.4)) < 1e-4, max(ys))
obj = new_stair(shape='CORNER', length=3.0)
check("corner has two faces", len({(round(v.co.x, 4), round(v.co.y, 4)) for v in obj.data.vertices
                                   if abs((v.co.x ** 2 + v.co.y ** 2) ** 0.5 - 2 ** 0.5 * (3.0 + obj.stair.width)) < 1e-3}) == 1)

# Railing settings
obj = new_stair()
bare = len(obj.data.polygons)
stair = obj.stair
stair.use_railing = True
stair.rail_left = stair.rail_right = False
check("no sides", len(obj.data.polygons) == bare)
stair.rail_left = True
one = len(obj.data.polygons)
stair.rail_right = True
check("two sides", len(obj.data.polygons) - bare == 2 * (one - bare))
stair.rail_count = 3
stair.rail_custom = True
heights = [stair.rail_height_1, stair.rail_height_2, stair.rail_height_3]
check("custom starts even", all(abs(a - b) < 1e-5 for a, b in zip(heights, (0.3, 0.6, 0.9))), heights)
stair.rail_height_3 = 1.7
check("custom height", max(v.co.z for v in obj.data.vertices) > stair.height + 1.6)
stair.rail_count, stair.rail_posts = 0, 0
solid(obj, "base only")
bpy.ops.object.stair_reset()
check("reset", not obj.stair.use_railing and not obj.stair.rail_custom_ready)

# Symmetric margins
for shape, offset, margin in itertools.product(shapes, (0.1, 0.5), (0.0, 0.3, 50.0)):
    obj = new_stair(shape=shape, offset=offset, margin_start=margin)
    bpy.ops.object.stair_mirror_margins()
    stair = obj.stair
    wanted = min(max(margin, offset), offset + stair.height)
    check("mirror %s %s %s" % (shape, offset, margin), abs(stair.end_wall - wanted) < 1e-5,
          (stair.end_wall, wanted))
    check("mirror again", bpy.ops.object.stair_mirror_margins() == {'CANCELLED'})

# Every handle moves what it edits
for shape in shapes:
    obj = new_stair(shape=shape, base_type='SLAB', use_railing=True, rail_custom=True)
    obj.scale = (2.0, 2.0, 2.0)
    from stair_builder.models import layout
    for name in layout.handles(obj.stair):
        prop = "handle_" + name
        if prop not in obj.stair.bl_rna.properties:
            continue
        before = getattr(obj.stair, prop)
        setattr(obj.stair, prop, before + 0.5)
        check("handle %s %s" % (shape, name), abs(getattr(obj.stair, prop) - before - 0.5) < 1e-4,
              (before, getattr(obj.stair, prop)))
    solid(obj, "after handles " + shape)

stair_builder.unregister()
print("checked %d meshes" % count)
if FAILED:
    print("\n".join(FAILED[:40]))
    raise SystemExit("%d FAILURES" % len(FAILED))
print("FEATURES OK")
