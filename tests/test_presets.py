"""Presets, concentric stairs up to a full turn, post sinking and sides of the handles.

Run: blender --background --factory-startup --python-exit-code 1 --python tests/test_presets.py
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import stair_builder  # noqa: E402
stair_builder.register()
from stair_builder.models import corner, layout, presets, railing  # noqa: E402

FAILED = []
CHECKS = 0


def check(name, ok, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILED.append("%s %s" % (name, detail))


def solid(obj, label):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    check(label, bool(bm.faces), "no faces")
    check(label, all(e.is_manifold and e.is_contiguous for e in bm.edges), "open or flipped edges")
    check(label, all(f.calc_area() > 1e-9 for f in bm.faces), "empty faces")
    check(label, not bm.faces or bm.calc_volume(signed=True) > 0.0, "inside out")
    bm.free()


def mesh_of(obj):
    return [tuple(round(c, 5) for c in v.co) for v in obj.data.vertices], len(obj.data.polygons)


def new_stair(**values):
    bpy.ops.mesh.stair_add()
    obj = bpy.context.active_object
    for name, value in values.items():
        setattr(obj.stair, name, value)
    return obj


def fresh():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)


# ---- presets
for key in presets.ORDER:
    fresh()
    obj = new_stair()
    bpy.ops.object.stair_preset(preset=key)
    stair = obj.stair
    check("preset " + key, stair.shape == presets.values(key)["shape"], stair.shape)
    solid(obj, "preset " + key)
    check("preset %s built" % key, obj.stair.is_stair and len(obj.data.vertices) > 8)
    from_new = mesh_of(obj)

    # From any other state it gives the same stair.
    other = new_stair(shape='CIRCULAR', steps=40, use_railing=True, rail_posts=9, rail_custom=True,
                      corner_angle=2.0, margin_start=0.9)
    bpy.context.view_layer.objects.active = other
    bpy.ops.object.stair_preset(preset=key)
    check("preset %s same from another stair" % key, mesh_of(other) == from_new)
    bpy.ops.object.stair_preset(preset=key)
    check("preset %s twice" % key, mesh_of(other) == from_new)
    check("preset %s keeps place" % key, tuple(other.location) == tuple(other.stair.home))

# ---- concentric stairs
check("faces 90", corner.min_segments(math.radians(90)) == 1)
check("faces 179", corner.min_segments(math.radians(179)) == 2)
check("faces 180", corner.min_segments(math.pi) == 3)
check("faces 181", corner.min_segments(math.radians(181)) == 4)
check("faces 360", corner.min_segments(math.tau) == 4)
for invert in (False, True):
    for degrees in (10, 45, 90, 170, 179, 180, 181, 270, 359, 360):
        for segments in (1, 5):
            for under in ('SLAB', 'INVERTED', 'SOLID'):
                fresh()
                obj = new_stair(shape='CORNER', corner_invert=invert, base_type=under,
                                corner_angle=math.radians(degrees), corner_segments=segments,
                                corner_extend_a=0.4, corner_extend_b=0.3)
                solid(obj, "concentric %s %d %d %s" % (invert, degrees, segments, under))

fresh()
for degrees in (180, 270):
    one = new_stair(shape='CORNER', corner_angle=math.radians(degrees), corner_extend_a=0.0, corner_extend_b=0.0)
    two = new_stair(shape='CORNER', corner_angle=math.radians(degrees), corner_extend_a=0.7, corner_extend_b=0.5)
    check("no extension from half a turn %d" % degrees, mesh_of(one) == mesh_of(two))
short = new_stair(shape='CORNER', corner_angle=math.radians(120), corner_extend_a=0.0, corner_extend_b=0.0)
long = new_stair(shape='CORNER', corner_angle=math.radians(120), corner_extend_a=0.7, corner_extend_b=0.5)
check("extension below half a turn", mesh_of(short) != mesh_of(long))

# the full turn switch and the railings
fresh()
obj = new_stair(shape='CORNER', use_railing=True, corner_angle=math.radians(120))
stair = obj.stair
check("not full", not stair.corner_full and layout.railing_on(stair))
stair.corner_angle = corner.MAX_ANGLE
check("full by angle", stair.corner_full and not stair.use_railing and not layout.railing_on(stair))
solid(obj, "full turn")
check("full turn has no railings", not any(k.startswith("rail_") for k in layout.handles(stair)))
stair.corner_angle = math.radians(200)
check("opens again", not stair.corner_full and stair.use_railing and layout.railing_on(stair))
stair.corner_full = True
check("full by switch", abs(stair.corner_angle - corner.MAX_ANGLE) < 1e-5 and not stair.use_railing)
stair.corner_full = False
check("back to where it was", abs(stair.corner_angle - math.radians(200)) < 1e-4 and stair.use_railing)

# a stair that had no railings gets none back
stair.use_railing = False
stair.corner_full = True
stair.corner_full = False
check("no railings stay off", not stair.use_railing)
# the railing button does nothing all the way round
stair.corner_full = True
check("button poll", not bpy.ops.object.stair_toggle_railing.poll())
stair.corner_full = False
check("button poll open", bpy.ops.object.stair_toggle_railing.poll())
stair.use_railing = True
stair.corner_full = True
stair.corner_full = False
stair.corner_full = True
# going back when the angle was typed straight from the start
fresh()
obj = new_stair(shape='CORNER')
obj.stair.corner_full = True
obj.stair.corner_full = False
check("back to ninety", abs(obj.stair.corner_angle - math.pi / 2) < 1e-5, obj.stair.corner_angle)

# ---- posts
class Line:
    def sides(self, s, half):
        return (s, half), (s, -half)


for under in ('SLAB', 'INVERTED', 'SOLID'):
    for shape in (railing.RAMP, railing.STEPS):
        base = railing.Base(3.0, 1.5, 0.1, 6, shape, under, 0.1, 0.3)
        vertices, faces = railing.build([Line()], base, base_width=0.1, segments=6, corners=4, posts=3,
                                        post_thickness=0.06, height=0.9, heights=[], rail_thickness=0.05)
        # The last post is the last eight points.
        post = vertices[-8:]
        s = max(v[0] for v in post) - 0.03
        low, high = base.levels(s, base.step_at(s))
        bottom = min(v[2] for v in post)
        check("post sunk %s %s" % (under, shape), bottom < high - 1e-6, (bottom, high))
        check("post inside the base %s %s" % (under, shape), bottom >= low - 1e-6, (bottom, low))

fresh()
obj = new_stair(use_railing=True)
stair = obj.stair
stair.rail_base_width = 0.08
stair.rail_post_thickness = 0.5
check("post limited by base", abs(stair.rail_post_thickness - 0.08) < 1e-6, stair.rail_post_thickness)
stair.rail_base_width = 0.3
stair.rail_post_thickness = 0.2
check("post below base", abs(stair.rail_post_thickness - 0.2) < 1e-6)
stair.rail_base_width = 0.05
check("kept value", abs(stair.rail_post_thickness - 0.2) < 1e-6)
check("drawn limited", abs(layout.post_thickness(stair) - 0.05) < 1e-6)
solid(obj, "thin base")

# ---- sides of the handles
ROUND = ("rail_post_thickness", "rail_thickness", "rail_posts", "rail_count")
FLAT = ("rail_base_offset", "rail_base_rise", "rail_height", "rail_extend_start", "rail_extend_end")
for shape in ('STRAIGHT', 'CURVED', 'CIRCULAR', 'CORNER'):
    for invert in ((False, True) if shape == 'CORNER' else (False,)):
        fresh()
        obj = new_stair(shape=shape, use_railing=True, corner_invert=invert)
        stair = obj.stair
        both = layout.handles(stair)
        label = "%s %s" % (shape, invert)
        sides = layout.railing_sides(stair)
        check("two sides " + label, len(sides) == 2)
        # Circles and chevrons on one side, the rest on the other.
        near_round = [(both[n][0] - both["rail_posts"][0]).length for n in ROUND]
        near_flat = [(both[n][0] - both["rail_posts"][0]).length for n in FLAT]
        check("sides apart " + label, min(near_flat) > 0.3 * stair.width, (near_flat, stair.width))
        check("round together " + label, max(near_round) < min(near_flat) + 4.0 * stair.length)
        check("base thickness is a grip " + label, "rail_base_width" in both)

# on a straight stair the sides are known
fresh()
obj = new_stair(use_railing=True)
stair = obj.stair
found = layout.handles(stair)
check("circle on the left", found["rail_post_thickness"][0].y > 0.0, found["rail_post_thickness"][0])
check("chevron on the left", found["rail_posts"][0].y > 0.0)
check("pad on the right", found["rail_base_offset"][0].y < 0.0)
check("base grip on the right", found["rail_base_width"][0].y < 0.0 and found["rail_base_width"][1].y < 0.0)
check("base grip starts at the stair", abs(found["rail_base_width"][0].y + stair.width / 2.0) < 1e-6,
      found["rail_base_width"][0])
stair.rail_base_width = 0.4
check("base grip stays put", abs(layout.handles(stair)["rail_base_width"][0].y + stair.width / 2.0) < 1e-6)
stair.rail_right = False
check("all on the left", all(found_[0].y > 0.0 for name, found_ in layout.handles(stair).items()
                             if name.startswith("rail_") and name != "rail_height_1"))
stair.rail_right, stair.rail_left = True, False
check("all on the right", all(found_[0].y < 0.0 for name, found_ in layout.handles(stair).items()
                              if name.startswith("rail_")))


# ---- every panel draws, and only with properties and operators that exist
class Recorder:
    """A layout that checks what it is asked to draw."""
    def __init__(self, props):
        self.props = props

    def __getattr__(self, name):
        if name in ("row", "column", "box", "grid_flow", "split"):
            return lambda *a, **k: self
        if name == "prop":
            def prop(data, key, **k):
                check("panel prop " + key, key in data.bl_rna.properties, key)
                self.props.append(key)
            return prop
        if name == "prop_enum":
            def prop_enum(data, key, value, **k):
                check("panel enum " + key, key in data.bl_rna.properties)
            return prop_enum
        if name == "operator":
            def operator(idname, **k):
                module, _, op = idname.partition(".")
                check("panel operator " + idname, hasattr(getattr(bpy.ops, module), op))
                return type("Props", (), {})()
            return operator
        if name == "menu":
            return lambda idname, **k: check("panel menu " + idname, hasattr(bpy.types, idname))
        return lambda *a, **k: None

    def __setattr__(self, name, value):
        object.__setattr__(self, name, value)


from stair_builder.ui import panel  # noqa: E402

CONFIGS = (
    dict(), dict(use_railing=True), dict(use_railing=True, rail_custom=True),
    dict(shape='CURVED', use_railing=True), dict(shape='CURVED', bezier=True),
    dict(shape='CIRCULAR', use_railing=True, use_column=True), dict(shape='CIRCULAR', use_column=False),
    dict(shape='CORNER', use_railing=True), dict(shape='CORNER', corner_angle=corner.MAX_ANGLE),
    dict(base_type='SOLID'), dict(base_type='INVERTED'),
)
for values in CONFIGS:
    fresh()
    new_stair(**values)
    for cls in panel.panels:
        drawn = []
        holder = type("Holder", (), {})()
        holder.layout = Recorder(drawn)
        if cls.poll(bpy.context) if hasattr(cls, "poll") else True:
            cls.draw(holder, bpy.context)
        check("panel drew %s %s" % (cls.__name__, values), True)
    # The railing button is off all the way round.
    if values.get("corner_angle"):
        drawn = []
        holder = type("Holder", (), {})()
        holder.layout = Recorder(drawn)
        panel.STAIR_PT_railing.draw(holder, bpy.context)
        check("no railing fields all the way round", "rail_posts" not in drawn, drawn)

print("checks:", CHECKS)
if FAILED:
    print("FAILED:")
    for line in FAILED[:60]:
        print(" ", line)
    sys.exit(1)
print("PRESETS OK")
