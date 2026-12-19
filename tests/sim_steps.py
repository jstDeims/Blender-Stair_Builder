"""The steps knob goes one by one, whatever the size of the stair and the zoom.

blender --factory-startup --enable-event-simulate --python tests/sim_steps.py -- <output dir>
"""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim_common import expect, first_click, grips, look, run, send, setup_scene, stair_builder, view


def script():
    name = setup_scene()
    obj = lambda: bpy.data.objects[name]
    yield 1.0
    yield from first_click()
    view()[1].spaces.active.clip_end = 10000
    for label, size, scale in (("small", 0.3, 1), ("normal", 4, 1), ("huge", 361, 1), ("scaled", 4, 50)):
        with stair_builder.properties.batch(obj().stair):
            obj().stair.length, obj().stair.height, obj().stair.steps = size, size / 2, 10
        obj().scale = (scale,) * 3
        reach = size * scale
        look('FRONT', (reach / 2, 0, reach / 4), reach * 3)
        yield 0.4
        at, along, _ = grips(obj())["steps"]
        for way in (1, -1):
            send('MOUSEMOVE', 'NOTHING', at + Vector((2, 0)))
            yield 0.15
            send('MOUSEMOVE', 'NOTHING', at)
            yield 0.15
            send('LEFTMOUSE', 'PRESS', at)
            yield 0.1
            seen = [obj().stair.steps]
            for pixel in range(1, 61):
                send('MOUSEMOVE', 'NOTHING', at + along * way * pixel)
                yield 0.02
                seen.append(obj().stair.steps)
            end = at + along * way * 60
            send('LEFTMOUSE', 'RELEASE', end)
            yield 0.2
            jumps = [abs(b - a) for a, b in zip(seen, seen[1:])]
            expect(f"{label} {way:+d} one by one", max(jumps) == 1, "largest jump", max(jumps), seen[::6])
            expect(f"{label} {way:+d} same travel", abs(seen[-1] - seen[0] - 8 * way) <= 1, seen[-1])
            obj().stair.steps = 10
            yield 0.2


run(script)
