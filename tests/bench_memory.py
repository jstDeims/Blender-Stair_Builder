"""Does memory keep growing? 3000 changes of a Bezier stair, with redraws.

blender --factory-startup --python tests/bench_memory.py -- <variant> <output dir>
Variants: all; still (redraw only); blind (changes only); nogizmo; plain (a mesh
rebuilt the same way on a normal object, without the add-on).
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_view import CASES, SIZES, memory, redraw
from sim_common import log, run, setup_scene, stair_builder


VARIANT = sys.argv[-2]


def script():
    name = setup_scene()
    stair = bpy.data.objects[name].stair
    with stair_builder.models.mesh.batch(stair):
        for key, value in {**CASES["bezier"], **SIZES["normal"]}.items():
            setattr(stair, key, value)
    if VARIANT == "nogizmo":
        next(a for a in bpy.context.window_manager.windows[0].screen.areas
             if a.type == 'VIEW_3D').spaces.active.show_gizmo = False
    if VARIANT == "plain":
        shapes = []
        for i in range(10):
            stair.width = 1 + i * 0.01
            shapes.append(stair_builder.models.layout.build(stair))
        bpy.data.objects.remove(bpy.data.objects[name])
        mesh = bpy.data.meshes.new("plain")
        bpy.context.collection.objects.link(bpy.data.objects.new("plain", mesh))
    yield 0.5
    marks = [memory()]
    for block in range(12):
        for i in range(250):
            if VARIANT == "plain":
                mesh.clear_geometry()
                mesh.from_pydata(shapes[i % 10][0], [], shapes[i % 10][1])
                mesh.update()
            elif VARIANT != "still":
                stair.width = 1 + (i % 10) * 0.01
            if VARIANT == "blind":
                bpy.context.view_layer.update()
            else:
                redraw()
        yield 0.05
        marks.append(memory())
    log(VARIANT, "MB", marks)


run(script)
