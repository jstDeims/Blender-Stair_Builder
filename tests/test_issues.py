"""Cases that used to fail: animation, user data on the mesh, Edit Mode, parents, linked files.

blender --background --factory-startup --python-exit-code 1 --python tests/test_issues.py
"""
import os
import sys
import tempfile

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import stair_builder
from stair_builder.models import layout, mesh, rules

stair_builder.register()
context = bpy.context


def new():
    bpy.ops.mesh.stair_add()
    return context.active_object


def clear():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)


def top(obj):
    return round(max(v.co.z for v in obj.data.vertices), 3)


def built(obj):
    return mesh.is_built(obj.stair)


def animation():
    clear()
    obj = new()
    stair = obj.stair
    for frame, height in ((1, 2.0), (20, 4.0)):
        stair.height = height
        stair.keyframe_insert("height", frame=frame)
    for frame, height in ((1, 2.0), (20, 4.0), (1, 2.0)):
        context.scene.frame_set(frame)
        assert built(obj) and top(obj) == round(height + 0.2, 3), (frame, top(obj))
    # Keys that change the number of faces
    obj = new()
    for frame, steps in ((1, 8), (20, 16)):
        obj.stair.steps = steps
        obj.stair.keyframe_insert("steps", frame=frame)
    for frame, steps in ((1, 8), (20, 16), (1, 8)):
        context.scene.frame_set(frame)
        assert obj.stair.steps == steps and built(obj), ("steps", frame)
    # Driven by the frame
    obj = new()
    obj.stair.driver_add("width").driver.expression = "1 + frame / 10"
    for frame in (5, 15):
        context.scene.frame_set(frame)
        assert abs(obj.stair.width - 1 - frame / 10) < 1e-5 and built(obj), ("driver", frame, obj.stair.width)
    # Animating the place only does not touch hand-made mesh edits.
    obj = new()
    obj.keyframe_insert("location", frame=1)
    obj.data.vertices[0].co.z = -1.0
    context.scene.frame_set(3)
    assert obj.data.vertices[0].co.z == -1.0


def user_data():
    clear()
    obj = new()
    data = obj.data
    data.uv_layers.new(name="UV")
    data.uv_layers["UV"].uv[0].vector = (0.25, 0.75)
    group = obj.vertex_groups.new(name="g")
    group.add([0], 1.0, 'REPLACE')
    data.materials.append(None)
    data.materials.append(None)
    for polygon in data.polygons:
        polygon.material_index = polygon.index % 2
    indices = [p.material_index for p in data.polygons]
    # Same steps: everything stays.
    obj.stair.length, obj.stair.height, obj.stair.width = 5, 3, 2
    assert built(obj) and "UV" in data.uv_layers
    assert tuple(data.uv_layers["UV"].uv[0].vector) == (0.25, 0.75)
    assert [p.material_index for p in data.polygons] == indices
    assert data.vertices[0].groups[0].weight == 1.0
    # Other steps: a material given to the whole stair stays.
    for polygon in data.polygons:
        polygon.material_index = 1
    obj.stair.steps = 15
    assert built(obj) and {p.material_index for p in data.polygons} == {1}
    assert not any(p.use_smooth for p in data.polygons) and not data.validate()


def shape_keys():
    clear()
    obj = new()
    obj.shape_key_add(name="Basis")
    key = obj.shape_key_add(name="K")
    key.data[0].co.z += 0.5
    key.value = 1.0

    def offset():
        keys = obj.data.shape_keys
        return (keys.key_blocks["K"].data[0].co - keys.reference_key.data[0].co).z

    def evaluated():
        shown = obj.evaluated_get(context.evaluated_depsgraph_get())
        return max(v.co.x for v in shown.data.vertices)

    obj.stair.length = 6
    assert abs(offset() - 0.5) < 1e-5 and abs(evaluated() - 6) < 1e-5, (offset(), evaluated())
    assert "Shape keys no longer match the steps" not in rules.warnings(obj.stair)
    steps = obj.stair.steps
    obj.stair.steps = steps + 5
    assert "Shape keys no longer match the steps" in rules.warnings(obj.stair)
    obj.stair.length = 4
    obj.stair.steps = steps
    assert abs(offset() - 0.5) < 1e-5 and abs(evaluated() - 4) < 1e-5, (offset(), evaluated())


def edit_mode():
    clear()
    obj = new()
    bpy.ops.object.mode_set(mode='EDIT')
    obj.stair.height = 5
    assert mesh.pending
    bpy.ops.object.mode_set(mode='OBJECT')
    context.view_layer.update()
    assert built(obj) and top(obj) == 5.2 and not mesh.pending, top(obj)


def parented():
    clear()
    context.scene.cursor.location = (1, 2, 3)
    obj = new()
    parent = bpy.data.objects.new("P", None)
    context.collection.objects.link(parent)
    parent.location, parent.rotation_euler, parent.scale = (5, 0, 0), (0, 0, 1.0), (2, 2, 2)
    context.view_layer.update()
    obj.parent = parent
    context.view_layer.update()
    obj.stair.length = 5
    assert bpy.ops.object.stair_reset() == {'FINISHED'}
    context.view_layer.update()
    world = obj.matrix_world
    assert (world.translation - context.scene.cursor.location).length < 1e-4, world.translation
    assert all(abs(s - 1) < 1e-4 for s in world.to_scale())
    # Nothing left to reset: no undo step
    assert bpy.ops.object.stair_reset() == {'CANCELLED'}
    context.scene.cursor.location = (0, 0, 0)


def fake_user():
    clear()
    obj = new()
    obj.data.use_fake_user = True
    data, count = obj.data, len(bpy.data.meshes)
    obj.stair.length = 5
    assert obj.data == data and len(bpy.data.meshes) == count


def linked():
    clear()
    obj = new()
    obj.name = "Linked"
    path = os.path.join(tempfile.mkdtemp(), "library.blend")
    bpy.data.libraries.write(path, {obj})
    clear()
    with bpy.data.libraries.load(path, link=True) as (_source, target):
        target.objects = ["Linked"]
    obj = target.objects[0]
    context.collection.objects.link(obj)
    context.view_layer.objects.active = obj
    obj.select_set(True)
    assert obj.stair.is_stair and obj.library and not rules.is_editable_stair(obj)
    assert not bpy.ops.object.stair_reset.poll() and not bpy.ops.object.stair_to_mesh.poll()
    before = top(obj)
    mesh.rebuild(obj)
    assert top(obj) == before


def handlers():
    lists = [getattr(bpy.app.handlers, name) for name in
             ("frame_change_post", "depsgraph_update_post", "load_post")]
    with_addon = [len(x) for x in lists]
    stair_builder.unregister()
    without = [len(x) for x in lists]
    stair_builder.register()
    assert [a - b for a, b in zip(with_addon, without)] == [1, 1, 1]
    assert [len(x) for x in lists] == with_addon


failed = []
for case in (animation, user_data, shape_keys, edit_mode, parented, fake_user, linked, handlers):
    try:
        case()
        print("ok  ", case.__name__)
    except Exception as error:
        failed.append(case.__name__)
        print("FAIL", case.__name__, type(error).__name__, error)
stair_builder.unregister()
assert not failed, failed
print("ISSUES PASSED")
