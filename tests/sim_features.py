"""Handles of depths, corner stairs and railings, with a real window.

blender --factory-startup --enable-event-simulate --python tests/sim_features.py -- <output dir>

Every handle is dragged: it must change its property in one undo step.
Screenshots of each case are left in the output folder.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim_common import (difference, drag, expect, fingerprint, first_click, gizmo_size, layout, log, look,
                        mesh_matches, override, px, run, send, setup_scene, shot, until, view)

COUNTS = ("steps", "corner_segments", "rail_count", "rail_posts", "rail_segments")
CIRCLES = ("rail_post_thickness", "rail_thickness")
RAIL = dict(use_railing=True)
CASES = (
    ("depth", dict(), ("start_drop",)),
    ("corner", dict(shape='CORNER', corner_segments=4),
     ("corner_extend_a", "corner_extend_b", "corner_segments", "start_drop")),
    ("rail", dict(RAIL), ("rail_base_width", "rail_base_offset", "rail_base_depth", "rail_post_thickness",
                          "rail_thickness", "rail_height", "rail_count", "rail_posts",
                          "rail_base_rise", "rail_extend_start", "rail_extend_end")),
    ("rail_custom", dict(RAIL, rail_custom=True), ("rail_height_1", "rail_height_2")),
)
VIEWS = (('FRONT', (2, 0, 1.2)), ('TOP', (2, 0, 1)), ('RIGHT', (2, 0, 1.2)))


def screen_grip(obj, name):
    """(where to press, direction to drag) for a handle, or None if unusable here."""
    stair, matrix, size = obj.stair, obj.matrix_world, gizmo_size()
    origin, direction = layout.handles(stair)[name]

    def towards(a, b):
        d = px(b) - px(a)
        return d.normalized() if d.length > size * 0.05 else None

    if name in CIRCLES:
        # Press on the part of the circle seen widest and pull outwards.
        axis = (matrix.to_3x3() @ layout.circle_axis(stair, name)).normalized()
        rotation = view()[1].spaces.active.region_3d.view_rotation
        sight = rotation @ Vector((0, 0, 1))
        radial = axis.cross(sight)
        if radial.length < 0.1:
            radial = rotation @ Vector((1, 0, 0))
        radial.normalize()
        center = px(matrix @ origin)
        thick = px(matrix @ origin + radial * getattr(stair, "handle_" + name) * 0.75) - center
        along = (px(matrix @ origin + radial) - center).normalized()
        return center + along * max(thick.length + size * 0.07, size * 0.12), along
    if name in COUNTS:
        along = towards(matrix @ origin, matrix @ origin + (matrix.to_3x3() @ direction).normalized())
        return None if along is None else (px(matrix @ origin) + along * size * 0.26, along)
    at = matrix @ (origin + direction * getattr(stair, "handle_" + name))
    along = towards(at, at + matrix.to_3x3() @ direction)
    return None if along is None else (px(at) + along * size * 0.18, along)


def script():
    name = setup_scene()
    obj = lambda: bpy.data.objects[name]
    yield 1.0
    yield from first_click()
    with override():
        bpy.ops.ed.undo_push(message="Start")
    for label, values, handles in CASES:
        with override():
            bpy.ops.object.stair_reset()
        for key, value in values.items():
            setattr(obj().stair, key, value)
        obj().select_set(True)
        with override():
            bpy.ops.ed.undo_push(message=label)
        look('FRONT', (2, 0, 1.2), 11)
        yield 0.5
        shot(label)
        for handle in handles:
            for axis, center in VIEWS:
                look(axis, center, 11)
                yield 0.3
                grip = screen_grip(obj(), handle)
                if grip is None:
                    continue
                at, along = grip
                before, value = fingerprint(), getattr(obj().stair, handle)
                yield from drag([at, at + along * 60])
                if getattr(obj().stair, handle) != value:
                    break
                log("    no change from", axis, handle)
            after = getattr(obj().stair, handle)
            if not expect(f"{label} {handle} drags", after != value, value, "->", after):
                continue
            expect(f"{label} {handle} mesh", mesh_matches(obj()))
            changed = fingerprint()
            with override():
                bpy.ops.ed.undo()
            yield from until(lambda: fingerprint() == before)
            expect(f"{label} {handle} one undo", fingerprint() == before)
            with override():
                bpy.ops.ed.redo()
            yield from until(lambda: fingerprint() == changed)
            expect(f"{label} {handle} redo", fingerprint() == changed)
            with override():
                bpy.ops.ed.undo()
            yield from until(lambda: fingerprint() == before)

    # Each choice of handles, and one in the middle of a drag.
    with override():
        bpy.ops.object.stair_reset()
    obj().stair.use_railing = True
    obj().select_set(True)
    look('FRONT', (2, 0, 1.2), 11)
    wm = bpy.context.window_manager
    for choice in ('STAIR', 'RAILING', 'ALL'):
        wm.stair_handles = choice
        yield 0.5
        shot("handles_" + choice.lower())
        for prop, usable in (("height", choice != 'RAILING'), ("rail_height", choice != 'STAIR')):
            grip = screen_grip(obj(), prop)
            before = getattr(obj().stair, prop)
            with override():
                bpy.ops.ed.undo_push(message=choice)
            yield from drag([grip[0], grip[0] + grip[1] * 40], name="dragging_" + prop if choice == 'ALL' else None)
            moved = getattr(obj().stair, prop) != before
            expect(f"{choice} {prop} {'usable' if usable else 'hidden'}", moved == usable)
            if moved:
                with override():
                    bpy.ops.ed.undo()
                yield 0.3
            obj().select_set(True)

    # Dragged steps keep their size, so the stair grows and its end follows the mouse.
    for shape, grown in (('STRAIGHT', "length"), ('CURVED', "length"), ('CIRCULAR', "sweep"), ('CORNER', "length")):
        with override():
            bpy.ops.object.stair_reset()
        obj().stair.shape = shape
        obj().select_set(True)
        with override():
            bpy.ops.ed.undo_push(message="grow")
        for axis, center in (('TOP', (2, 0, 1)), ('FRONT', (2, 0, 1.2))):
            look(axis, center, 16)
            yield 0.4
            if screen_grip(obj(), "steps"):
                break
        stair = obj().stair
        origin, step = layout.handles(stair)["steps"]
        matrix = obj().matrix_world
        at, along = screen_grip(obj(), "steps")
        travel = (px(matrix @ (origin + step * 3)) - px(matrix @ origin)).length
        before = fingerprint()
        each = (stair.height / stair.steps, getattr(stair, grown) / stair.steps)
        yield from drag([at, at + along * travel])
        stair = obj().stair
        expect(f"{shape} grows", stair.steps > 10, stair.steps)
        expect(f"{shape} three steps for three lengths", abs(stair.steps - 13) <= 1, stair.steps)
        now = (stair.height / stair.steps, getattr(stair, grown) / stair.steps)
        expect(f"{shape} same step size", all(abs(x - y) < 1e-4 for x, y in zip(each, now)), each, now)
        expect(f"{shape} mesh", mesh_matches(obj()))
        changed = fingerprint()
        with override():
            bpy.ops.ed.undo()
        yield 0.3
        expect(f"{shape} grow undo", fingerprint() == before)
        with override():
            bpy.ops.ed.redo()
        yield 0.3
        expect(f"{shape} grow redo", fingerprint() == changed)

    # The wheel, while a thickness is being dragged.
    with override():
        bpy.ops.object.stair_reset()
    obj().stair.use_railing = True
    obj().select_set(True)
    with override():
        bpy.ops.ed.undo_push(message="wheel")
    look('FRONT', (2, 0, 1.2), 11)
    yield 0.5
    shot("grips")
    at, along = screen_grip(obj(), "rail_thickness")
    before = fingerprint()
    send('MOUSEMOVE', 'NOTHING', at + Vector((2, 0)))
    yield 0.15
    send('MOUSEMOVE', 'NOTHING', at)
    yield 0.15
    send('LEFTMOUSE', 'PRESS', at)
    yield 0.1
    send('MOUSEMOVE', 'NOTHING', at + along * 10)
    yield 0.1
    for _ in range(3):
        send('WHEELUPMOUSE', 'PRESS', at + along * 10)
        yield 0.1
    send('LEFTMOUSE', 'RELEASE', at + along * 10)
    yield 0.3
    expect("wheel changes the section", obj().stair.rail_sides == 7, obj().stair.rail_sides)
    with override():
        bpy.ops.ed.undo()
    yield 0.3
    expect("wheel and drag undo together", fingerprint() == before)

    # The railing button.
    with override():
        bpy.ops.object.stair_reset()
        bpy.ops.ed.undo_push(message="toggle")
    before = fingerprint()
    with override():
        bpy.ops.object.stair_toggle_railing('EXEC_DEFAULT', True)
    changed = fingerprint()
    expect("button adds railing", obj().stair.use_railing and mesh_matches(obj()))
    with override():
        bpy.ops.ed.undo()
    expect("button undo", fingerprint() == before)
    with override():
        bpy.ops.ed.redo()
    expect("button redo", fingerprint() == changed)

    # The angle of a corner, from above.
    with override():
        bpy.ops.object.stair_reset()
    obj().stair.shape = 'CORNER'
    with override():
        bpy.ops.ed.undo_push(message="angle")
    look('TOP', (1, 1, 1), 16)
    yield 0.5
    radius = obj().stair.width + obj().stair.length
    at = px(obj().matrix_world @ Vector((0, radius, 0)))
    before = fingerprint()
    yield from drag([at, at + Vector((-60, -20)), at + Vector((-120, -50))])
    angle = obj().stair.corner_angle
    expect("angle ball opens", angle > 1.7, angle)
    expect("angle mesh", mesh_matches(obj()))
    shot("corner_wide")
    with override():
        bpy.ops.ed.undo()
    yield from until(lambda: fingerprint() == before)
    expect("angle one undo", fingerprint() == before)

    # All the way round: dragging the ball there turns the railings off, and one undo brings them back.
    with override():
        bpy.ops.object.stair_reset()
    obj().stair.shape = 'CORNER'
    obj().stair.use_railing = True
    obj().stair.corner_angle = 3.0
    with override():
        bpy.ops.ed.undo_push(message="round")
    look('TOP', (0, 0, 0), 14)
    yield 0.5
    radius = obj().stair.width + obj().stair.length
    angles = [3.0 + (math.tau - 3.0) * i / 40 for i in range(41)]
    spots = [px(obj().matrix_world @ Vector((radius * math.cos(a), radius * math.sin(a), 0))) for a in angles]
    before = fingerprint()
    yield from drag(spots)
    stair = obj().stair
    expect("ball reaches a full turn", stair.corner_full, stair.corner_angle)
    expect("full turn has no railings", not stair.use_railing and mesh_matches(obj()))
    shot("full_turn")
    with override():
        bpy.ops.ed.undo()
    yield from until(lambda: fingerprint() == before)
    expect("full turn one undo", fingerprint() == before and obj().stair.use_railing)
    with override():
        bpy.ops.ed.redo()
    yield 0.3
    expect("full turn redo", obj().stair.corner_full and not obj().stair.use_railing)
    with override():
        bpy.ops.ed.undo()
    yield from until(lambda: fingerprint() == before)

    # Presets, one undo step each, and the panel around them.
    area = view()[1]
    area.spaces.active.show_region_ui = False
    with override():
        bpy.ops.object.stair_reset()
    yield 0.3
    expect("reset before presets", obj().stair.shape == 'STRAIGHT' and not obj().stair.use_railing)
    with override():
        bpy.ops.ed.undo_push(message="presets")
    yield 0.5
    for key in ("INTERIOR", "EXTERIOR", "SPIRAL", "CURVED", "CORNER", "ROUND"):
        with override():
            bpy.ops.ed.undo_push(message="before " + key)
        before = fingerprint()
        with override():
            bpy.ops.object.stair_preset('EXEC_DEFAULT', True, preset=key)
        changed = fingerprint()
        with override():
            bpy.ops.ed.undo()
        yield from until(lambda: fingerprint() == before)
        expect("preset %s one undo" % key, fingerprint() == before, difference(before, fingerprint()))
        with override():
            bpy.ops.ed.redo()
        yield from until(lambda: fingerprint() == changed)
        expect("preset %s redo" % key, fingerprint() == changed, difference(changed, fingerprint()))
        yield 0.4
        expect("preset %s builds" % key, mesh_matches(obj()))
        look('FRONT' if key != "ROUND" else 'TOP', (2, 0, 1.2), 11)
        yield 0.4
        shot("preset_" + key.lower())
        with override():
            bpy.ops.ed.undo()
        yield from until(lambda: fingerprint() == before)

    # The sidebar, drawn with a stair selected.
    area.spaces.active.show_region_ui = True
    yield 0.5
    # The tab of the add-on, on the right edge of the sidebar.
    tab = Vector((area.x + area.width - 14, area.y + area.height - 290))
    yield from drag([tab, tab])
    with override():
        bpy.ops.object.stair_preset('EXEC_DEFAULT', True, preset="INTERIOR")
    look('FRONT', (2, 0, 1.2), 11)
    yield 0.8
    shot("panel")


run(script)
