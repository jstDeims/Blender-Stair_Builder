"""How long each part of an edit takes, without a window.

blender --background --factory-startup --python tests/bench.py -- <output.json>
"""
import cProfile
import io
import json
import math
import os
import pstats
import statistics
import sys
from time import perf_counter

import bpy

sys.path.insert(0, os.environ.get("STAIR_SRC") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import stair_builder
from stair_builder.models import layout, mesh as meshes

stair_builder.register()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

TURN = 2 * math.pi
FLAT = dict(shape='STRAIGHT', length=4, height=3, width=1)
ARC = dict(shape='CURVED', length=4, height=3, width=1, curvature=0.8, start_bend=0, end_bend=0, bezier=False)
BENT = dict(ARC, start_bend=0.5, end_bend=-0.4)
LIMIT = dict(ARC, length=1.5, width=2, start_bend=1.5, end_bend=1.5)
BEZIER = dict(ARC, bezier=True, start_handle=(1, 2), end_handle=(-1, 2))
HUGE = dict(BEZIER, start_handle=(300, 500), end_handle=(-400, 600))
ROUND = dict(shape='CIRCULAR', inner_radius=0.5, width=1, height=3, sweep=TURN, use_column=False)

CASES = {}
for name, base in (("plana", FLAT), ("arco", ARC), ("girada", BENT), ("al limite", LIMIT),
                   ("bezier", BEZIER), ("bezier enorme", HUGE), ("circular", ROUND)):
    for steps, smooth in ((10, 4), (50, 4), (200, 4)) + (() if base is FLAT else ((200, 1), (200, 16))):
        CASES[f"{name} {steps}x{smooth}"] = dict(base, steps=steps, smoothness=smooth)
for base_type in ('INVERTED', 'SOLID'):
    CASES[f"plana {base_type} 200"] = dict(FLAT, steps=200, base_type=base_type)
    CASES[f"bezier {base_type} 200x4"] = dict(BEZIER, steps=200, base_type=base_type)
RAILED = dict(use_railing=True)
CORNER = dict(shape='CORNER', length=1.5, width=0.8, height=1.0)
for label, values in (
        ("baranda plana 50x5 postes", dict(FLAT, steps=50, **RAILED)),
        ("baranda plana 200x50 postes", dict(FLAT, steps=200, rail_posts=50, **RAILED)),
        ("baranda plana 8 palos redondos", dict(FLAT, steps=200, rail_posts=100, rail_count=8, rail_sides=32, **RAILED)),
        ("baranda arco 200x24 seg", dict(ARC, steps=200, **RAILED)),
        ("baranda arco 200x200 seg", dict(ARC, steps=200, rail_segments=200, rail_posts=50, **RAILED)),
        ("baranda circular 200x200 seg", dict(ROUND, steps=200, smoothness=16, rail_segments=200, rail_posts=100, **RAILED)),
        ("concentrica 90", dict(CORNER, steps=20)),
        ("concentrica 360x64", dict(CORNER, steps=200, corner_angle=TURN, corner_segments=64)),
        ("concentrica baranda 90x50", dict(CORNER, steps=50, rail_posts=50, **RAILED))):
    CASES[label] = values
for turns in (5, 20):
    CASES[f"circular {turns} vueltas 200x16"] = dict(ROUND, steps=200, smoothness=16, sweep=turns * TURN, height=turns * 3)
for sides in (48, 256):
    CASES[f"circular columna {sides}"] = dict(ROUND, steps=10, use_column=True, column_segments=sides)


def measure(work):
    """(median, worst) in milliseconds."""
    work()
    times, total = [], 0.0
    while len(times) < 7 or (total < 0.25 and len(times) < 60):
        start = perf_counter()
        work()
        times.append(perf_counter() - start)
        total += times[-1]
    return [round(1000 * v, 3) for v in (statistics.median(times), max(times))]


def use(stair, values):
    defaults = dict(base_type='SLAB', smoothness=4, offset=0.2, margin_start=0.2, use_railing=False,
                    rail_posts=5, rail_count=2, rail_segments=24, rail_sides=4, corner_angle=1.5707964,
                    corner_segments=1, corner_extend_a=0.0, corner_extend_b=0.0)
    with meshes.batch(stair):
        for key, value in {**defaults, **values}.items():
            setattr(stair, key, value)


bpy.ops.mesh.stair_add()
obj = bpy.context.active_object
stair = obj.stair
results, profiles = {}, {}


def upload(mesh, data):
    if hasattr(meshes, "_fill"):
        meshes._fill(mesh, *data)
        return
    mesh.clear_geometry()
    mesh.from_pydata(data[0], [], data[1])
    mesh.update()


def edit():
    """One mouse move on an arrow: read its value, write another, update the scene."""
    stair.handle_width = stair.handle_width * 1.0001
    bpy.context.view_layer.update()


def fresh_path():
    """Work out the curve, instead of finding it remembered."""
    remembered = getattr(layout, "_route", None)
    if remembered:
        remembered.cache_clear()
    layout.path(stair)


def placing():
    """What drawing the handles asks for, at the least."""
    layout.handles(stair)
    layout.points(stair)
    if stair.shape != 'STRAIGHT':
        layout.path(stair)


def panel():
    route = layout.path(stair)
    if stair.shape == 'CURVED':
        layout.path(stair)
        if stair.bezier:
            layout.path(stair).crosses(stair.width)
    return route.length


for name, values in CASES.items():
    use(stair, values)
    data = layout.build(stair)
    scratch = bpy.data.meshes.new("scratch")
    results[name] = {
        "vertices": len(data[0]),
        "recorrido": measure(fresh_path),
        "geometria": measure(lambda: layout.build(stair)),
        "malla": measure(lambda: upload(scratch, data)),
        "gizmos": measure(placing),
        "panel": measure(panel),
        "edicion": measure(edit),
    }
    bpy.data.meshes.remove(scratch)

for name in ("plana 200x4", "girada 10x4", "al limite 10x4", "bezier 10x4", "bezier 200x16", "circular 200x16"):
    use(stair, CASES[name])
    profiler = cProfile.Profile()
    profiler.enable()
    for _ in range(5):
        edit()
    profiler.disable()
    text = io.StringIO()
    pstats.Stats(profiler, stream=text).sort_stats("tottime").print_stats(9)
    lines = [l for l in text.getvalue().splitlines() if l.strip()]
    profiles[name] = lines[3:]

# Scenes with many stairs: editing one of them
many = {}
use(stair, CASES["bezier 50x4"])
for total in (1, 20, 100):
    while len(bpy.data.objects) < total:
        other = obj.copy()
        other.data = obj.data.copy()
        bpy.context.collection.objects.link(other)
    bpy.context.view_layer.update()
    many[total] = measure(edit)

with open(sys.argv[-1], "w", encoding="utf-8") as f:
    json.dump({"cases": results, "profiles": profiles, "many": many}, f, indent=1)
