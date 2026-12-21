"""The meshes are the same as those of another version of the add-on.

blender --background --factory-startup --python tests/test_same.py -- <folder with the other stair_builder>
"""
import importlib.util
import itertools
import math
import os
import random
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import stair_builder
from stair_builder.models import layout, mesh as meshes

folder = os.path.join(sys.argv[-1], "stair_builder")
spec = importlib.util.spec_from_file_location("other_builder", os.path.join(folder, "__init__.py"),
                                              submodule_search_locations=[folder])
other = importlib.util.module_from_spec(spec)
sys.modules["other_builder"] = other
spec.loader.exec_module(other)
# Versions up to 1.10.2 kept every module at the top of the package.
nested = os.path.isdir(os.path.join(folder, "models"))
other_layout = importlib.import_module("other_builder.models.layout" if nested else "other_builder.layout")

stair_builder.register()
bpy.ops.mesh.stair_add()
obj = bpy.context.active_object
stair = obj.stair
random.seed(4)
r = random.uniform
count = worst = 0
for shape, base, _ in itertools.product(('STRAIGHT', 'CURVED', 'CIRCULAR'), ('SLAB', 'INVERTED', 'SOLID'), range(150)):
    with meshes.batch(stair):
        for key, value in dict(
                shape=shape, base_type=base, length=r(0.3, 8), height=r(0.2, 5), width=r(0.2, 3), offset=r(0, 1),
                steps=random.randint(1, 25), smoothness=random.randint(1, 7), margin_start=r(0, 2),
                margin_end=r(-1, 2), curvature=r(-4, 4), bezier=random.random() < 0.5,
                start_bend=random.choice((0, r(-1.57, 1.57))), end_bend=random.choice((0, r(-1.57, 1.57))),
                start_handle=random.choice(((0, 0), (r(-5, 5), r(-5, 5)))), end_handle=(r(-5, 5), r(-5, 5)),
                inner_radius=r(0, 3), sweep=r(0.2, 20), start_angle=r(-3, 3), reverse=random.random() < 0.5,
                use_column=random.random() < 0.5, column_auto=random.random() < 0.5).items():
            setattr(stair, key, value)
    (va, fa), (vb, fb) = layout.build(stair), other_layout.build(stair)
    label = {k: getattr(stair, k) for k in ("shape", "base_type", "bezier", "steps")}
    assert fa == fb and len(va) == len(vb), label
    worst = max(worst, max(math.dist(a, b) for a, b in zip(va, vb)))
    assert worst < 1e-3, (label, worst)
    if shape == 'CURVED' and stair.bezier:
        one, two = layout.path(stair), other_layout.path(stair)
        assert one.crosses(stair.width) == two.crosses(stair.width), label
    # What reaches Blender is what from_pydata would make
    plain = bpy.data.meshes.new("plain")
    plain.from_pydata(va, [], fa)
    mesh = obj.data
    assert [tuple(p.vertices) for p in mesh.polygons] == [tuple(p.vertices) for p in plain.polygons]
    assert [tuple(v.co) for v in mesh.vertices] == [tuple(v.co) for v in plain.vertices]
    assert [e.vertices[:] for e in mesh.edges] == [e.vertices[:] for e in plain.edges]
    assert not any(p.use_smooth for p in mesh.polygons)
    assert not mesh.validate(), label
    bpy.data.meshes.remove(plain)
    count += 1
print(f"SAME AS BEFORE ({count} meshes, largest difference {worst:.2g} m)")
