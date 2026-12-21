"""The steps knob goes one by one, whatever the size of the stair and the zoom.

blender --factory-startup --enable-event-simulate --python tests/sim_steps.py -- <output dir>
"""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim_common import (expect, first_click, grips, look, run, send, setup_scene, stair_builder,
                        step_pixels, view)


def script():
    name = setup_scene()
    obj = lambda: bpy.data.objects[name]
    yield 1.0
    yield from first_click()
    view()[1].spaces.active.clip_end = 10000
    for label, size, scale in (("small", 0.3, 1), ("normal", 4, 1), ("huge", 361, 1), ("scaled", 4, 50)):
        def restore():
            with stair_builder.models.mesh.batch(obj().stair):
                obj().stair.length, obj().stair.height, obj().stair.steps = size, size / 2, 10

        restore()
        obj().scale = (scale,) * 3
        reach = size * scale
        look('FRONT', (reach / 2, 0, reach / 4), reach * 3)
        yield 0.4
        at, along, _ = grips(obj())["steps"]
        # Three steps' worth of travel, as the steps were when the drag began.
        travel = 3.0 * step_pixels(obj())
        for way in (1, -1):
            send('MOUSEMOVE', 'NOTHING', at + Vector((2, 0)))
            yield 0.15
            send('MOUSEMOVE', 'NOTHING', at)
            yield 0.15
            send('LEFTMOUSE', 'PRESS', at)
            yield 0.1
            seen = [obj().stair.steps]
            pixels = max(int(travel), 1)
            for pixel in range(1, pixels + 1):
                send('MOUSEMOVE', 'NOTHING', at + along * way * (travel * pixel / pixels))
                yield 0.02
                seen.append(obj().stair.steps)
            sizes = (obj().stair.length / obj().stair.steps, obj().stair.height / obj().stair.steps)
            send('LEFTMOUSE', 'RELEASE', at + along * way * travel)
            yield 0.2
            jumps = [abs(b - a) for a, b in zip(seen, seen[1:])]
            expect(f"{label} {way:+d} one by one", max(jumps) == 1, "largest jump", max(jumps), seen[::6])
            expect(f"{label} {way:+d} three steps", abs(seen[-1] - seen[0] - 3 * way) <= 1, seen[-1])
            # Every step keeps its size, so the stair grows or shrinks with the count.
            expect(f"{label} {way:+d} same step", abs(sizes[0] - size / 10) < size * 1e-3
                   and abs(sizes[1] - size / 20) < size * 1e-3, sizes)
            restore()
            yield 0.2


run(script)
