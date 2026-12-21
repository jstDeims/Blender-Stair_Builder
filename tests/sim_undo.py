"""Undo and redo, with a simulated mouse and keyboard.

blender --factory-startup --enable-event-simulate --python tests/sim_undo.py -- <section> <output dir>
Sections: flat, curved, bezier, circular (add :TOP or :FRONT for one view), chain, arrows, reset,
panel (add :flat, :curved, :bezier or :circular for one shape)
"""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim_common import (show_stairs_tab, step_pixels, difference, drag, expect, failures, fingerprint, first_click, grips, log,
                        look, mesh_matches, parameters, override, px, run, send, setup_scene, shot,
                        stair_builder, until, view)

SECTION, _, ONLY_VIEW = sys.argv[-2].partition(":")
NAME = None
CURVED = dict(base_type='SLAB', shape='CURVED', length=4, height=2.5, curvature=0.8, width=1, offset=0.4,
              margin_start=0.3, end_wall=0.9, steps=10)
CIRCULAR = dict(base_type='SLAB', shape='CIRCULAR', inner_radius=1.2, width=1, sweep=4.2, height=3, offset=0.4, steps=14,
                margin_start=0.4, end_wall=0.9, use_column=True, column_auto=False, reverse=False, column_top=0.5, column_bottom=0.5)
SETUPS = {
    "flat": dict(base_type='SLAB', shape='STRAIGHT', length=4, height=2.5, width=1, offset=0.4, margin_start=0.5,
                 end_wall=0.9, steps=10),
    "curved": dict(CURVED, bezier=False, start_bend=0.2, end_bend=-0.2),
    "bezier": dict(CURVED, bezier=True, start_handle=(0.8, 1.6), end_handle=(-0.6, 1.4)),
    "circular": CIRCULAR,
}
VIEWS = {
    "TOP": {"length", "width", "curvature", "inner_radius", "start_ball", "end_ball", "ring", "start_bend",
            "end_bend", "start_handle", "end_handle", "margin_start", "start_x", "start_y", "end_x", "end_y"},
    "FRONT": {"height", "offset", "steps", "margin_end", "column_top", "column_bottom", "start_z", "end_z"},
}
if SECTION in ("curved", "bezier", "circular"):
    # Seen from the side, its chevron lies under the end of the stair, which gets the click.
    VIEWS["FRONT"] = VIEWS["FRONT"] - {"steps"}
    VIEWS["TOP"] = VIEWS["TOP"] | {"steps"}


def obj():
    return bpy.data.objects[NAME]


def apply(values, name=None):
    target = bpy.data.objects[name or NAME]
    with stair_builder.models.mesh.batch(target.stair):
        for key, value in values.items():
            setattr(target.stair, key, value)


def push(text="Setup"):
    """A step of our own, so that one undo too many is noticed."""
    bpy.context.scene["mark"] = bpy.context.scene.get("mark", 0) + 1
    with override():
        bpy.ops.ed.undo_push(message=text)


def undo():
    with override():
        return bpy.ops.ed.undo.poll() and bpy.ops.ed.undo()


def redo():
    with override():
        return bpy.ops.ed.redo.poll() and bpy.ops.ed.redo()


def face(which):
    look(which, (1.5, 0.3, 1.5) if obj().stair.shape != 'CIRCULAR' else (0, 0, 1.5), 15)


def change(name, pixels=34, cancel=False):
    at, along, _ = grips(obj())[name]
    if name == "steps" and pixels:
        # Three steps' worth, wherever the camera is.
        pixels = 3.0 * step_pixels(obj())
    yield from drag([at, at + along * pixels], cancel=cancel)


def round_trip(label, before, after):
    undo()
    yield 0.1
    back = fingerprint()
    ok = expect(label + " undo", back == before, difference(before, back))
    redo()
    yield 0.1
    again = fingerprint()
    expect(label + " redo", again == after, difference(after, again))
    expect(label + " mesh matches", mesh_matches(obj()))
    return ok


def handles_section():
    apply(SETUPS[SECTION])
    push()
    for which, wanted in VIEWS.items():
        if ONLY_VIEW and which != ONLY_VIEW:
            continue
        face(which)
        yield 0.8
        shot(which)
        for name in sorted(wanted & set(grips(obj()))):
            apply(SETUPS[SECTION])
            obj().matrix_basis.identity()
            push()
            yield 0.4
            # Its tip and the curvature one are close: zoom in to tell them apart.
            view()[1].spaces.active.region_3d.view_distance = 7 if name == "width" else 15
            yield 0.1
            prop = grips(obj())[name][2]
            before = fingerprint()
            yield from change(name)
            after = fingerprint()
            values = [f[1][NAME][0][prop] for f in (before, after)]
            if not expect(f"{name} moves", values[0] != values[1], difference(before, after)):
                shot("miss_" + name)
                continue
            yield from round_trip(name, before, after)

            # Still usable after undo and redo
            state = fingerprint()
            yield from change(name, -20)
            final = fingerprint()
            expect(f"{name} again", final[1][NAME][0][prop] != state[1][NAME][0][prop])
            undo()
            yield 0.1
            expect(f"{name} again undo", fingerprint() == state, difference(state, fingerprint()))

            # Cancelling or just clicking leaves no step
            for kind, pixels, cancel in (("cancel", 30, True), ("click", 0, False)):
                push()
                yield 0.2
                state = fingerprint()
                yield from change(name, pixels, cancel)
                now = fingerprint()
                expect(f"{name} {kind} keeps", now == state, difference(state, now))
                undo()
                yield 0.1
                expect(f"{name} {kind} no step", fingerprint()[0] == state[0] - 1, fingerprint()[0], state[0])
                redo()
                yield 0.1


def chain_section():
    with override():
        bpy.ops.ed.undo_push(message="Chain")
    history = [fingerprint()]

    def record():
        history.append(fingerprint())

    def edit(**values):
        apply(values)
        push("Edit")

    face('FRONT')
    yield 0.6
    plan = []
    for name in ("length", "height", "steps", "offset"):
        plan.append(("drag", name))
    plan += [("edit", dict(base_type='SOLID')), ("edit", dict(shape='CURVED')), ("top", None)]
    plan += [("drag", n) for n in ("end_ball", "start_ball", "curvature", "width", "end_bend", "start_bend")]
    plan += [("edit", dict(bezier=True))]
    plan += [("drag", n) for n in ("start_handle", "end_handle")]
    plan += [("edit", dict(shape='CIRCULAR', base_type='SLAB', use_column=True)), ("top", None)]
    plan += [("drag", n) for n in ("ring", "end_ball", "start_ball", "margin_start", "inner_radius")]
    plan += [("edit", dict(column_segments=9, column_auto=True)), ("edit", dict(smoothness=9)),
             ("edit", dict(shape='STRAIGHT')), ("convert", None)]
    for kind, what in plan:
        if kind == "top":
            face('TOP')
            yield 0.6
            continue
        if kind == "drag":
            yield from change(what, 24)
            expect(f"chain {what} moved", fingerprint() != history[-1])
        elif kind == "edit":
            edit(**what)
            yield 0.1
        else:
            with override():
                bpy.ops.object.stair_to_mesh('EXEC_DEFAULT', True)
            yield 0.1
        record()
    log("chain of", len(history) - 1)
    expect("converted", not obj().stair.is_stair)
    for lap in (1, 2):
        for i in range(len(history) - 2, -1, -1):
            undo()
            yield 0.05
            if fingerprint() != history[i]:
                expect(f"lap {lap} undo to {i}", False, plan_name(plan, i), difference(history[i], fingerprint()))
        expect(f"lap {lap} undone", fingerprint() == history[0])
        for i in range(1, len(history)):
            redo()
            yield 0.05
            if fingerprint() != history[i]:
                expect(f"lap {lap} redo to {i}", False, plan_name(plan, i - 1), difference(history[i], fingerprint()))
        expect(f"lap {lap} redone", fingerprint() == history[-1])

    # Real shortcuts
    middle = px((6, -3, 0))
    send('MOUSEMOVE', 'NOTHING', middle)
    yield 0.1
    send('Z', 'PRESS', middle, ctrl=True)
    send('Z', 'RELEASE', middle, ctrl=True)
    yield 0.6
    expect("Ctrl Z", fingerprint() == history[-2], difference(history[-2], fingerprint()))
    send('Z', 'PRESS', middle, ctrl=True, shift=True)
    send('Z', 'RELEASE', middle, ctrl=True, shift=True)
    yield 0.6
    expect("Ctrl Shift Z", fingerprint() == history[-1], difference(history[-1], fingerprint()))

    # A new change after undoing drops what could be redone
    for _ in range(3):
        undo()
        yield 0.1
    edit(width=2.2)
    yield 0.1
    branch = fingerprint()
    redo()
    yield 0.1
    expect("new branch", fingerprint() == branch, difference(branch, fingerprint()))
    undo()
    yield 0.1
    expect("new branch undo", fingerprint() == history[-4], difference(history[-4], fingerprint()))

    # Creating a stair
    before = fingerprint()
    with override():
        bpy.ops.mesh.stair_add('EXEC_DEFAULT', True)
    yield 0.1
    after = fingerprint()
    undo()
    yield 0.1
    expect("create undo", fingerprint() == before, difference(before, fingerprint()))
    redo()
    yield 0.1
    expect("create redo", fingerprint() == after, difference(after, fingerprint()))

    # A linked duplicate (Alt+D) and its original
    first = bpy.data.objects[NAME]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    first.select_set(True)
    bpy.context.view_layer.objects.active = first
    apply(dict(shape='STRAIGHT', length=3))
    push()
    with override():
        bpy.ops.object.duplicate('EXEC_DEFAULT', True, linked=True)
    copy = bpy.context.active_object.name
    expect("linked", bpy.data.objects[copy].data == bpy.data.objects[NAME].data and copy != NAME)
    states = [fingerprint()]
    for target, length in ((copy, 5), (NAME, 6), (copy, 7)):
        apply(dict(length=length), target)
        push()
        yield 0.2
        states.append(fingerprint())
    expect("copies differ", bpy.data.objects[copy].data != bpy.data.objects[NAME].data)
    for i in (2, 1, 0):
        undo()
        yield 0.2
        expect(f"two stairs undo {i}", fingerprint() == states[i], difference(states[i], fingerprint()))
    for i in (1, 2, 3):
        redo()
        yield 0.2
        expect(f"two stairs redo {i}", fingerprint() == states[i], difference(states[i], fingerprint()))


def arrows_section():
    """The arrows stay under the mouse, go slower with Shift and do not jump at a limit."""
    for which in SETUPS:
        for side, names in (("TOP", ("length", "width", "curvature", "inner_radius")),
                            ("FRONT", ("height", "offset", "margin_end", "column_top"))):
            apply(SETUPS[which])
            obj().matrix_basis.identity()
            obj().scale = (1.5, 0.8, 1.2)
            obj().rotation_euler.z = 0.4
            push()
            face(side)
            yield 0.4
            for name in names:
                if name not in grips(obj()):
                    continue
                apply(SETUPS[which])
                push()
                yield 0.2
                label = f"{which} {name}"
                # Its tip and the curvature one are close: zoom in to tell them apart.
                view()[1].spaces.active.region_3d.view_distance = 7 if name == "width" else 15
                yield 0.1
                at, along, prop = grips(obj())[name]
                old = getattr(obj().stair, prop)
                others = {k: getattr(obj().stair, k) for k in ("length", "width", "height", "curvature") if k != prop}
                yield from drag([at, at + along * 40])
                expect(label + " is the one that moves", getattr(obj().stair, prop) != old
                       and all(getattr(obj().stair, k) == v for k, v in others.items()))
                moved = (grips(obj())[name][0] - at).dot(along)
                expect(label + " follows the mouse", abs(moved - 40) < 2, round(moved, 1))
                undo()
                yield 0.2
                value = getattr(obj().stair, prop)
                yield from drag([at, at - along * 300, at])
                back = getattr(obj().stair, prop)
                expect(label + " past a limit and back", abs(back - value) < 0.03, value, back)
                apply(SETUPS[which])
                push()
                yield 0.2
                send('MOUSEMOVE', 'NOTHING', at + Vector((2, 0)))
                yield 0.15
                send('MOUSEMOVE', 'NOTHING', at)
                yield 0.15
                send('LEFTMOUSE', 'PRESS', at)
                yield 0.1
                send('LEFT_SHIFT', 'PRESS', at, shift=True)
                yield 0.05
                for i in range(1, 6):
                    send('MOUSEMOVE', 'NOTHING', at + along * 20 * i, shift=True)
                    yield 0.04
                send('LEFT_SHIFT', 'RELEASE', at + along * 100)
                send('LEFTMOUSE', 'RELEASE', at + along * 100)
                yield 0.2
                moved = (grips(obj())[name][0] - at).dot(along)
                expect(label + " slow with Shift", 2 < moved < 8, round(moved, 1))


RESET = 122  # row of the reset button, as in PANEL


def press_reset(times=1):
    area = view()[1]
    at = Vector((area.x + 775, area.y + area.height - RESET))
    send('MOUSEMOVE', 'NOTHING', at + Vector((3, 0)))
    yield 0.1
    send('MOUSEMOVE', 'NOTHING', at)
    yield 0.15
    for _ in range(times):
        send('LEFTMOUSE', 'PRESS', at)
        yield 0.05
        send('LEFTMOUSE', 'RELEASE', at)
        yield 0.05
    yield 0.3


def keys(redoing=False):
    """The real shortcut, with the mouse over the scene."""
    at = px((6, -3, 0))
    send('MOUSEMOVE', 'NOTHING', at)
    yield 0.1
    send('Z', 'PRESS', at, ctrl=True, shift=redoing)
    send('Z', 'RELEASE', at, ctrl=True, shift=redoing)
    yield 0.4


def reset_section():
    """The button of the panel brings back a new stair, in exactly one step."""
    global NAME
    bpy.data.objects.remove(obj())
    bpy.context.scene.cursor.location = (0.6, -0.4, 0.3)
    with override():
        bpy.ops.mesh.stair_add()
    NAME = bpy.context.active_object.name
    home = fingerprint()[1][NAME][1]
    expect("initial margin", abs(obj().stair.margin_start - 0.2) < 1e-6 and mesh_matches(obj()))
    initial = parameters(obj().stair)
    new_mesh = fingerprint()[1][NAME][2]
    push()
    area = view()[1]
    area.spaces.active.show_region_ui = True
    yield 0.5
    yield from show_stairs_tab(area)
    face('FRONT')
    for which in SETUPS:
        apply(SETUPS[which])
        # Every other parameter too, where the panel keeps its size.
        apply(dict(smoothness=7, column_segments=9, column_radius=0.4, reverse=True))
        obj().location, obj().rotation_euler, obj().scale = (1, 0.5, 0.2), (0, 0, 0.3), (1, 1.1, 0.9)
        push()
        yield 0.4
        # The action before the reset is a real one: it must not be lost with it.
        start = fingerprint()
        yield from change("offset", 20)
        before = fingerprint()
        expect(f"{which} offset dragged", before != start)
        shot("before_" + which)
        yield from press_reset()
        after = fingerprint()
        shot("after_" + which)
        stair, matrix, mesh = after[1][NAME]
        expect(f"{which} reset values", stair == initial,
               {k: (v, stair[k]) for k, v in initial.items() if stair[k] != v})
        expect(f"{which} reset mesh", mesh == new_mesh and mesh_matches(obj()))
        expect(f"{which} reset goes home", matrix == home != before[1][NAME][1], matrix)
        for lap in range(3):
            yield from round_trip(f"{which} reset lap {lap}", before, after)
        yield from keys()
        expect(f"{which} reset Ctrl Z", fingerprint() == before, difference(before, fingerprint()))
        yield from keys()
        expect(f"{which} action before, Ctrl Z", fingerprint() == start, difference(start, fingerprint()))
        yield from keys(True)
        expect(f"{which} action before, redo", fingerprint() == before, difference(before, fingerprint()))
        yield from keys(True)
        expect(f"{which} reset redo", fingerprint() == after, difference(after, fingerprint()))

        # Pressed again, or twice in a row, it adds nothing to undo
        yield from press_reset(2)
        undo()
        yield 0.1
        expect(f"{which} second press adds no step", fingerprint() == before, difference(before, fingerprint()))
        yield from press_reset(2)
        expect(f"{which} double click resets", fingerprint() == after, difference(after, fingerprint()))
        undo()
        yield 0.1
        expect(f"{which} double click is one step", fingerprint() == before, difference(before, fingerprint()))

        # After undoing it, the stair can still be edited and that drops the redo
        yield from change("offset", -15)
        edited = fingerprint()
        expect(f"{which} editable after undo", edited != before and mesh_matches(obj()))
        redo()
        yield 0.1
        expect(f"{which} nothing left to redo", fingerprint() == edited)
        undo()
        yield 0.1
        expect(f"{which} edit undone", fingerprint() == before, difference(before, fingerprint()))

    # Placing an end of a curve moves and turns the whole object
    face('TOP')
    for which, balls in (("curved", ("start_ball", "end_ball")), ("bezier", ("start_ball", "end_ball")),
                         ("circular", ("start_ball",))):
        for ball in balls:
            yield from press_reset()
            apply(SETUPS[which])
            push()
            # Away from the panel, which covers the right side
            look('TOP', (3.5, 0.3, 1.5) if which != "circular" else (1, 0, 1.5), 15)
            yield 0.5
            start = fingerprint()
            yield from change(ball, 45)
            before = fingerprint()
            expect(f"{which} {ball} placed", before != start)
            if which != "circular":
                expect(f"{which} {ball} turned it", before[1][NAME][1] != start[1][NAME][1])
            yield from press_reset()
            after = fingerprint()
            expect(f"{which} {ball} reset", after[1][NAME] == (initial, home, new_mesh), after[1][NAME][1])
            yield from round_trip(f"{which} {ball} reset", before, after)
            undo()
            yield 0.3
            expect(f"{which} {ball} reset undone", fingerprint() == before)

    # Only moved: every value is at its default, but it is not where it was
    yield from press_reset()
    for mode in ('XYZ', 'QUATERNION', 'AXIS_ANGLE'):
        obj().rotation_mode = mode
        obj().location = (3, 1, 2)
        obj().rotation_euler = (0.1, 0.2, 0.3)
        obj().rotation_quaternion = (0.9, 0.1, 0.2, 0.3)
        obj().rotation_axis_angle = (0.5, 0, 1, 0)
        push()
        yield 0.2
        before = fingerprint()
        yield from press_reset()
        after = fingerprint()
        expect(f"moved {mode} reset", after[1][NAME][1] == home, after[1][NAME][1])
        yield from round_trip(f"moved {mode} reset", before, after)
    obj().rotation_mode = 'XYZ'

    # Changes made by hand to the mesh, with every value already at its default
    apply({k: v for k, v in initial.items() if k not in ("turns", "pitch", "end_wall", "curved_base", "home")})
    obj().data.vertices[0].co.z -= 0.5
    obj().data.update()
    push()
    yield 0.3
    before = fingerprint()
    expect("retouched", before[1][NAME][2] != new_mesh)
    yield from press_reset()
    after = fingerprint()
    expect("retouched reset", after[1][NAME][2] == new_mesh)
    yield from round_trip("retouched reset", before, after)

    # A linked duplicate keeps its own shape
    apply(SETUPS["curved"])
    push()
    with override():
        bpy.ops.object.duplicate('EXEC_DEFAULT', True, linked=True)
    copy = bpy.context.active_object.name
    yield 0.3
    before = fingerprint()
    yield from press_reset()
    after = fingerprint()
    expect("copy reset alone", after[1][copy][2] == new_mesh and after[1][NAME] == before[1][NAME])
    yield from round_trip("copy reset", before, after)

    # Not while editing the mesh
    with override():
        bpy.ops.object.mode_set(mode='EDIT')
        expect("not in edit mode", not bpy.ops.object.stair_reset.poll())
        bpy.ops.object.mode_set(mode='OBJECT')


def plan_name(plan, i):
    steps = [p for p in plan if p[0] != "top"]
    return str(steps[i]) if i < len(steps) else "?"


# Rows of the panel, in pixels below the top of the area minus 25. Only the section of the
# dimensions is open: the others start closed and hold the same kinds of field.
# kind: "number" types a value, "check" clicks.
PANEL = {
    "flat": {"length": (302, "number"), "height": (324, "number"), "width": (346, "number"),
             "offset": (368, "number"), "steps": (390, "number")},
    "curved": {"length": (302, "number"), "bezier": (324, "check"), "curvature": (346, "number"),
               "start_bend": (368, "number"), "end_bend": (390, "number"), "height": (412, "number"),
               "width": (434, "number"), "offset": (456, "number"), "steps": (478, "number"),
               "smoothness": (500, "number")},
    "bezier": {"bezier": (324, "check"), "start_handle": (346, "number"), "end_handle": (408, "number")},
    "circular": {"inner_radius": (302, "number"), "turns": (324, "number"), "pitch": (346, "number"),
                 "start_angle": (368, "number"), "reverse": (390, "check")},
}


def panel_section():
    _, area, _ = view()
    area.spaces.active.show_region_ui = True
    yield 0.5
    yield from show_stairs_tab(area)
    for which, rows in PANEL.items():
        if ONLY_VIEW and which != ONLY_VIEW:
            continue
        for prop, (row, kind) in rows.items():
            apply(SETUPS[which])
            push()
            yield 0.3
            area = view()[1]
            at = Vector((area.x + (830 if kind == "check" else 880), area.y + area.height - row - 25))
            before = fingerprint()
            changed = lambda: fingerprint() != before
            send('MOUSEMOVE', 'NOTHING', at + Vector((3, 0)))
            yield 0.1
            send('MOUSEMOVE', 'NOTHING', at)
            yield 0.15
            if kind == "menu":
                send('WHEELDOWNMOUSE', 'PRESS', at, ctrl=True)
            elif kind == "check":
                send('LEFTMOUSE', 'PRESS', at)
                yield 0.05
                send('LEFTMOUSE', 'RELEASE', at)
            else:
                send('RET', 'PRESS', at)
                send('RET', 'RELEASE', at)
                yield 0.1
                send('THREE', 'PRESS', at, unicode="3")
                send('THREE', 'RELEASE', at)
                yield 0.05
                send('RET', 'PRESS', at)
                send('RET', 'RELEASE', at)
            yield from until(changed)
            yield 0.15
            after = fingerprint()
            label = f"panel {which} {prop}"
            old, new = (f[1][NAME][0][prop] for f in (before, after))
            if expect(label + " changes", old != new, old):
                yield from round_trip(label, before, after)
            else:
                shot("miss_" + which + "_" + prop)


def script():
    global NAME
    NAME = setup_scene()
    push("Start")
    yield 1.5
    yield from first_click()
    yield from {"chain": chain_section, "arrows": arrows_section, "reset": reset_section, "panel": panel_section}.get(SECTION, handles_section)()


run(script)
