"""Run with: blender --background --factory-startup --python-exit-code 1 --python tests/test_stairs.py"""
import os
import sys
import tempfile

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import stair_builder
from stair_builder.models import geometry

TYPES = ('SLAB', 'INVERTED', 'SOLID')
checked = 0


def polygon_area(points):
    return abs(sum(a[0] * b[1] - b[0] * a[1]
                   for a, b in zip(points, points[1:] + points[:1]))) / 2


def check_mesh(obj, label):
    global checked
    s = obj.stair
    mesh = obj.data
    assert not mesh.validate(), label + " invalid mesh"
    bm = bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_manifold for e in bm.edges), label + " open mesh"
    assert all(e.is_contiguous for e in bm.edges), label + " flipped normals"
    assert all(f.calc_area() > 1e-9 for f in bm.faces), label + " degenerate face"
    assert all(e.calc_length() > 1e-7 for e in bm.edges), label + " degenerate edge"
    volume = bm.calc_volume(signed=True)
    bm.free()

    profile = geometry.build_profile(s.length, s.height, s.offset, s.steps, s.base_type,
                                     s.margin_start, s.margin_end)
    area = polygon_area(profile)
    assert volume > 0, label + " inward normals"
    assert abs(volume - area * s.width) < 1e-4 * max(1, volume), (label, volume, area * s.width)

    # The side n-gons must tessellate without overlaps.
    mesh.calc_loop_triangles()
    side = sum(t.area for t in mesh.loop_triangles
               if abs(t.normal.y) > 0.9)
    assert abs(side - 2 * area) < 1e-4 * max(1, area), (label, "tessellation", side, 2 * area)

    xs, ys, zs = zip(*(v.co for v in mesh.vertices))
    top = s.height + geometry.base_lift(s.offset, s.base_type)
    for got, want in ((min(xs), 0), (max(xs), s.length), (min(ys), -s.width / 2),
                      (max(ys), s.width / 2), (min(zs), 0), (max(zs), top)):
        assert abs(got - want) < 1e-5, (label, got, want)
    checked += 1


stair_builder.register()
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

scene.cursor.location = (1, 2, 3)
assert bpy.ops.mesh.stair_add() == {'FINISHED'}
obj = bpy.context.active_object
assert tuple(obj.location) == (1, 2, 3) and obj.select_get()

for base in TYPES:
    for steps in (1, 2, 3, 10, 37, 200):
        for offset in (0.0, 0.01, 0.2, 0.4, 2.0, 2.0000005, 1.999999, 5.0):
            for length, height, width in ((3, 2, 1), (0.1, 0.05, 0.05), (20, 10, 10), (0.5, 8, 2)):
                s = obj.stair
                s.base_type, s.steps, s.offset = base, steps, offset
                s.length, s.height, s.width = length, height, width
                check_mesh(obj, f"{base} n={steps} off={offset} {length}x{height}x{width}")

s = obj.stair
# Margins
for steps in (1, 3, 10, 200):
    for offset in (0.0, 0.2, 5.0):
        for ms in (0.0, 0.5, 2.9999999, 3.0, 9.0):
            for me in (-9.0, -0.2, -0.1, 0.0, 0.5, 2.0, 9.0):
                s.base_type, s.steps, s.offset = 'SLAB', steps, offset
                s.length, s.height, s.width = 3, 2, 1
                s.margin_start, s.margin_end = ms, me
                check_mesh(obj, f"margins n={steps} off={offset} {ms}/{me}")

s.margin_start, s.margin_end = 0, 0

s.base_type, s.steps, s.offset, s.length, s.height, s.width = 'SLAB', 10, 0.2, 3, 2, 1

# End margin reaches the top whatever the offset
for offset in (0.0, 0.2, 3.0):
    s.offset = offset
    lift = max(offset, 0.01)
    s.end_wall = 0
    assert abs(s.end_wall) < 1e-5
    assert any(abs(v.co.x - 3) < 1e-5 and abs(v.co.z - (2 + lift)) < 1e-5 for v in obj.data.vertices)
    check_mesh(obj, f"top margin {offset}")
    s.end_wall = 99
    assert abs(s.end_wall - (2 + lift)) < 1e-5
s.offset, s.margin_end = 0.2, 0

# Step handle
from stair_builder.controllers.drag import steps_after_drag
assert [steps_after_drag(10, d) for d in (0.0, 0.53, -0.3, -40, 40)] == [10, 15, 7, 1, 200]

# Handles
obj.scale = (2, 3, 4)
for name, expected in (("length", 6), ("height", 8), ("width", 1.5), ("offset", 0.8)):
    assert abs(getattr(s, "handle_" + name) - expected) < 1e-5, name
s.handle_width = 3.0
assert abs(s.width - 2) < 1e-5
obj.scale = (1, 1, 1)
s.steps, s.width = 10, 1

# Materials survive rebuilding
material = bpy.data.materials.new("m")
obj.data.materials.append(material)
s.length = 4
assert list(obj.data.materials) == [material]

# Linked duplicate gets its own mesh
linked = obj.copy()
scene.collection.objects.link(linked)
linked.stair.length = 7
assert linked.data != obj.data
assert abs(max(v.co.x for v in obj.data.vertices) - 4) < 1e-5, "original changed"
assert abs(max(v.co.x for v in linked.data.vertices) - 7) < 1e-5, "copy not rebuilt"

# Save and reopen
path = os.path.join(tempfile.mkdtemp(), "stairs.blend")
name = obj.name
bpy.ops.wm.save_as_mainfile(filepath=path)
bpy.ops.wm.open_mainfile(filepath=path)
obj = bpy.data.objects[name]
assert obj.stair.is_stair and abs(obj.stair.length - 4) < 1e-6
obj.stair.steps = 5
check_mesh(obj, "reopened")

# Convert to mesh
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
count = len(obj.data.vertices)
assert bpy.ops.object.stair_to_mesh() == {'FINISHED'}
assert not obj.stair.is_stair and len(obj.data.vertices) == count
obj.stair.steps = 20
assert len(obj.data.vertices) == count

# Translations
view = bpy.context.preferences.view
view.language = "es"
view.use_translate_interface = True
assert bpy.app.translations.pgettext_iface("Length") == "Longitud"
from stair_builder.translations import SPANISH
for prop in stair_builder.models.properties.StairProperties.bl_rna.properties:
    if not prop.name.startswith(("handle_", "is_")) and prop.identifier not in (
            "rna_type", "name", "margin_end", "sweep", "bezier_ready",
            "rail_custom_ready", "corner_before", "corner_railed", "corner_closed", "home"):
        texts = [(prop.name, prop.translation_context), (prop.description, "*")]
        if prop.type == 'ENUM':
            texts += [(item.name, prop.translation_context) for item in prop.enum_items]
        for text, context in texts:
            got = bpy.app.translations.pgettext_iface(text, context)
            assert got == SPANISH[text], (prop.identifier, text, got)
view.language = "en_US"

stair_builder.unregister()
stair_builder.register()
stair_builder.unregister()
print(f"ALL TESTS PASSED ({checked} meshes checked)")
