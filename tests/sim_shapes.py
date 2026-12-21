"""Simulated drags on the handles of curved and circular stairs.

blender --factory-startup --enable-event-simulate --python tests/sim_shapes.py -- <output dir>
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim_common import (drag, expect, grips, layout, log, look, override, px, run, shot, stair_builder,
                        step_pixels, view)


def script():
    stair_builder.register()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with override():
        bpy.ops.mesh.stair_add()
    name = bpy.context.active_object.name
    stair = lambda: bpy.data.objects[name].stair
    world = lambda which: bpy.data.objects[name].matrix_world @ layout.points(stair())[which]
    stair().shape = 'CURVED'
    look('TOP', (1.5, 0.5, 0), 11)
    with override():
        bpy.ops.ed.undo_push(message="Start")
    yield 1.5
    # The first click in a new window is lost: spend it on the header.
    region = view()[2]
    yield from drag([Vector((region.x + 700, region.y + region.height + 12))] * 2)
    unit = (px((1, 0, 0)) - px((0, 0, 0))).x
    gizmo = bpy.context.preferences.view.gizmo_size * bpy.context.preferences.system.ui_scale
    log("pixels per unit", unit)
    shot("curved_rest")

    start, end = world("start"), world("end")
    yield from drag([px(end), px(end + Vector((1, 1, 0)))], "curved_end")
    got = world("end")
    expect("curved end ball", (got - end - Vector((1, 1, 0))).length < 0.05, got)
    expect("curved start stays", (world("start") - start).length < 1e-3)
    with override():
        bpy.ops.ed.undo()
    yield 0.5
    expect("undo", (world("end") - end).length < 1e-3, world("end"))

    yield from drag([px(end) + Vector((gizmo * 0.9, 0)), px(end) + Vector((gizmo * 0.9 + unit, unit))])
    got = world("end")
    expect("curved end X arrow", abs(got.x - end.x - 1) < 0.05 and abs(got.y - end.y) < 1e-3, got)

    end = world("end")
    yield from drag([px(start), px(start + Vector((-1, 0.5, 0)))])
    got = world("start")
    expect("curved start ball", (got - start - Vector((-1, 0.5, 0))).length < 0.05, got)
    expect("curved end stays", (world("end") - end).length < 1e-3)

    before = world("start")
    yield from drag([px(before), px(before + Vector((-0.5, 1, 0)))], cancel=True)
    expect("cancel", (world("start") - before).length < 1e-3, world("start"))

    obj = bpy.data.objects[name]
    s = stair()
    up = (obj.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
    middle = obj.matrix_world @ Vector((s.length / 2, s.curvature, 0))
    side = Vector((up.x, up.y)).normalized()
    tip = px(middle) + side * gizmo * 0.18
    before = s.curvature
    yield from drag([tip, tip + side * unit * 0.5])
    expect("curvature or width arrow", abs(stair().curvature - before - 0.5) < 0.06,
           before, stair().curvature, "width", stair().width)

    # From the front: the end goes up
    look('FRONT', (1.5, 0, 1.2), 11)
    yield 0.5
    end, height = world("end"), stair().height
    tip = px(end) + Vector((0, gizmo * 0.9))
    yield from drag([tip, tip + Vector((0, unit * 0.5))])
    expect("curved end Z arrow", abs(stair().height - height - 0.5) < 0.05, stair().height)

    # Direction of each end; top view
    obj = bpy.data.objects[name]
    obj.matrix_basis.identity()
    s = stair()
    s.length, s.height, s.curvature, s.width = 3, 2, 0.6, 1
    look('TOP', (1.5, 0, 0), 14)
    yield 0.8
    size = gizmo * 1.5
    half = layout.path(stair()).angle / 2  # of the plain arc: no end is aimed yet
    with override():
        bpy.ops.ed.undo_push(message="Aim setup")
    for which, prop, base in (("end", "end_bend", -half), ("start", "start_bend", half + math.pi)):
        def knob(bend):
            return px(world(which)) + Vector((math.cos(base + bend), math.sin(base + bend))) * size
        points = [world("start"), world("end")]
        yield from drag([knob(d * 0.1) for d in range(9)], which + "_direction")
        expect(which + " direction", abs(getattr(stair(), prop) - 0.8) < 0.06, getattr(stair(), prop))
        expect(which + " points stay", (world("start") - points[0]).length < 1e-3
               and (world("end") - points[1]).length < 1e-3)
        with override():
            bpy.ops.ed.undo()
        yield 0.5
        expect(which + " undo", abs(getattr(stair(), prop)) < 1e-3, getattr(stair(), prop))
        yield from drag([knob(0), knob(-0.5)])
        expect(which + " other side", abs(getattr(stair(), prop) + 0.5) < 0.06, getattr(stair(), prop))
        yield from drag([knob(-0.5), knob(0.3)], cancel=True)
        expect(which + " cancel", abs(getattr(stair(), prop) + 0.5) < 0.06, getattr(stair(), prop))
    shot("curved_aimed")

    # Bezier handles; top view
    s = stair()
    s.start_bend, s.end_bend = 0, 0
    s.bezier = True
    with override():
        bpy.ops.ed.undo_push(message="Bezier setup")
    yield 0.8
    shot("bezier_rest")
    for which, prop in (("start", "start_handle"), ("end", "end_handle")):
        def tip():
            obj = bpy.data.objects[name]
            return world(which) + obj.matrix_world.to_3x3() @ Vector((*getattr(stair(), prop), 0))
        first, grip, points = Vector(getattr(stair(), prop)), tip(), [world("start"), world("end")]
        yield from drag([px(grip), px(grip + Vector((0.3, 0.8, 0)))], which + "_handle")
        got = Vector(getattr(stair(), prop))
        expect(which + " handle", (got - first - Vector((0.3, 0.8))).length < 0.06, got)
        expect(which + " handle keeps points", (world("start") - points[0]).length < 1e-3
               and (world("end") - points[1]).length < 1e-3)
        with override():
            bpy.ops.ed.undo()
        yield 0.5
        expect(which + " handle undo", (Vector(getattr(stair(), prop)) - first).length < 1e-4)
        grip = tip()
        yield from drag([px(grip), px(grip + Vector((1, -1, 0)))], cancel=True)
        expect(which + " handle cancel", (Vector(getattr(stair(), prop)) - first).length < 1e-4)
    stair().bezier = False

    # Circular
    bpy.data.objects[name].matrix_basis.identity()
    s = stair()
    s.shape, s.inner_radius, s.width, s.height, s.steps = 'CIRCULAR', 0.5, 1, 2.5, 14
    s.sweep, s.start_angle = math.radians(300), 0
    look('TOP', (0, 0, 0), 11)
    yield 0.8
    shot("circular_rest")
    center = bpy.data.objects[name].matrix_world.translation.copy()

    def around(degrees, radius=1.0):
        a = math.radians(degrees)
        return px(center + Vector((radius * math.cos(a), radius * math.sin(a), 0)))

    def on_course(turn_degrees):
        """Screen point of the end if the stair had this many degrees, same slope."""
        s = stair()
        a = math.radians(turn_degrees)
        radius = s.inner_radius + s.width / 2
        z = layout.lift(s) + pitch * a / (2 * math.pi)
        return px(center + Vector((radius * math.cos(a), radius * math.sin(a), z)))

    pitch = stair().pitch
    yield from drag([on_course(d) for d in range(300, 481, 20)], "circular_end")
    expect("end follows the course", abs(stair().turns - 480 / 360) < 0.02 and abs(stair().pitch - pitch) < 1e-3,
           stair().turns, stair().pitch, stair().height)
    expect("steps stay", stair().steps == 14)
    yield from drag([on_course(d) for d in range(480, 199, -20)])
    expect("end goes back down", abs(stair().turns - 200 / 360) < 0.02, stair().turns)
    with override():
        bpy.ops.ed.undo()
    yield 0.5
    expect("undo end", abs(stair().turns - 480 / 360) < 0.02, stair().turns)
    before = stair().turns
    yield from drag([on_course(480), on_course(420)], cancel=True)
    expect("cancel end", abs(stair().turns - before) < 1e-3, stair().turns)

    # Distance arrow, outwards from the end; top view
    end = world("end")
    away = Vector((end.x - center.x, end.y - center.y)).normalized()
    tip, along, _ = grips(bpy.data.objects[name])["inner_radius"]
    radius = stair().inner_radius
    yield from drag([tip, tip + along * unit * 0.6])
    expect("distance arrow", abs(stair().inner_radius - radius - 0.6) < 0.06, stair().inner_radius)

    # Margin arrow follows the curve
    s = stair()
    s.margin_start = 0.0
    yield 0.5

    def on_margin(metres):
        route = layout.path(stair())
        return px(center + Vector((*route.at(metres, stair().width / 2), 0)))

    def arrow_tip(metres):
        ahead = on_margin(metres + 0.05) - on_margin(metres)
        return ahead.normalized() * gizmo * 0.18

    grip = arrow_tip(0.0)
    yield from drag([on_margin(m) + grip for m in (0.0, 0.5, 1.0, 1.5, 2.0)], "margin_curve")
    expect("margin follows the curve", abs(stair().margin_start - 2.0) < 0.1, stair().margin_start)

    shot("ring")
    for label, delta in (("ring out", 0.7), ("ring in", -0.5)):
        radius = stair().inner_radius
        yield from drag([around(150, radius), around(150, radius + delta)])
        expect(label, abs(stair().inner_radius - radius - delta) < 0.06, stair().inner_radius)
    radius = stair().inner_radius
    yield from drag([around(200, radius), around(200, radius + 1)], cancel=True)
    expect("ring cancel", abs(stair().inner_radius - radius) < 1e-4, stair().inner_radius)

    # Seen from above, where nothing covers it.
    yield 0.3
    knob, along, _ = grips(bpy.data.objects[name])["steps"]
    log("chevron at", knob, along)
    shot("steps_chevron")
    yield from drag([knob, knob + along * 3.0 * step_pixels(bpy.data.objects[name])])
    expect("steps chevron", abs(stair().steps - 17) <= 1, stair().steps)
    stair().steps = 14
    yield 0.5
    look('FRONT', (0, 0, 2), 14)
    yield 0.8
    shot("circular_front")
    unit = (px((1, 0, 0)) - px((0, 0, 0))).x
    end, height, turns = world("end"), stair().height, stair().turns
    tip, along, _ = grips(bpy.data.objects[name])["height"]
    yield from drag([tip, tip + along * unit * 0.5])
    expect("height arrow", abs(stair().height - height - 0.5) < 0.05 and abs(stair().turns - turns) < 1e-4,
           "height", height, "->", stair().height, "turns", turns, "->", stair().turns)
    stair().use_column = True
    yield 0.5
    for prop in ("column_top", "column_bottom"):
        tip, along, _ = grips(bpy.data.objects[name])[prop]
        yield from drag([tip, tip + along * unit * 0.6])
        expect(prop + " arrow", abs(getattr(stair(), prop) - 0.6) < 0.06, getattr(stair(), prop))
    shot("column_long")
    stair().column_auto = True
    rv = view()[1].spaces.active.region_3d
    from mathutils import Euler
    rv.view_perspective, rv.view_rotation = 'PERSP', Euler((1.0, 0, 0.6)).to_quaternion()
    yield 0.6
    shot("circular_persp")


run(script)
