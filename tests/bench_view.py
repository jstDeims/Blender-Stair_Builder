"""How long each mouse move and each redraw take in a real window.

blender --factory-startup --enable-event-simulate --python tests/bench_view.py -- <output dir>
Writes view.json. Nothing else should be running.
"""
import ctypes
import json
import math
import os
import statistics
import sys
from ctypes import wintypes
from time import perf_counter

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim_common import (OUT, drag, first_click, grips, layout, log, look, override, run,
                        setup_scene, stair_builder, until)

TURN = 2 * math.pi
ARC = dict(shape='CURVED', length=4, height=3, width=1, curvature=0.8, bezier=False, start_bend=0, end_bend=0)
CASES = {
    "plana": dict(shape='STRAIGHT', length=4, height=3, width=1),
    "arco": ARC,
    "girada": dict(ARC, start_bend=0.4, end_bend=-0.4),
    "al limite": dict(ARC, length=1.5, width=2, start_bend=1.5, end_bend=1.5),
    "bezier": dict(ARC, bezier=True, start_handle=(1, 2), end_handle=(-1, 2)),
    "circular": dict(shape='CIRCULAR', inner_radius=1.2, width=1, height=3, sweep=0.7 * TURN, use_column=True),
    "plana baranda": dict(shape='STRAIGHT', length=4, height=3, width=1, use_railing=True, rail_posts=20),
    "arco baranda": dict(ARC, use_railing=True, rail_posts=20),
    "circular baranda": dict(shape='CIRCULAR', inner_radius=1.2, width=1, height=3, sweep=0.7 * TURN,
                             use_column=True, use_railing=True, rail_posts=20),
    "concentrica": dict(shape='CORNER', length=1.5, width=0.8, height=1.0, corner_angle=TURN,
                        corner_segments=32),
}
SIZES = {"normal": dict(steps=12, smoothness=4), "extrema": dict(steps=200, smoothness=16)}
spent = {}


def timed(cls, name):
    original = getattr(cls, name)

    def run_timed(*args):
        start = perf_counter()
        try:
            return original(*args)
        finally:
            spent.setdefault(f"{cls.__name__}.{name}", []).append(1000 * (perf_counter() - start))

    # Blender checks how many arguments these functions take.
    wrappers = {2: lambda self, context: run_timed(self, context),
                3: lambda self, context, select_id: run_timed(self, context, select_id),
                4: lambda self, context, event, tweak: run_timed(self, context, event, tweak)}
    setattr(cls, name, wrappers[original.__code__.co_argcount - (1 if original.__defaults__ else 0)])


class Counters(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
        (n, ctypes.c_size_t) for n in ("peak", "working", "a", "b", "c", "d", "pagefile", "e")]


def memory():
    """Private memory of this Blender, in MB."""
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    kernel.K32GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb)
    return round(counters.pagefile / 2 ** 20, 1)


def redraw():
    with override():
        bpy.ops.wm.redraw_timer(type='DRAW_WIN', iterations=1)


def times(work, count=15):
    work()
    found = []
    for i in range(count):
        start = perf_counter()
        work()
        found.append(1000 * (perf_counter() - start))
    return [round(statistics.median(found), 2), round(max(found), 2)]


def script():
    handles = stair_builder
    arrow_handle = handles.ui.gizmos.arrow
    for cls, names in (
            *([(arrow_handle.STAIR_GT_arrow, ("modal",))] if arrow_handle else []),
            (handles.ui.gizmos.step.STAIR_GT_count, ("modal",)), (handles.ui.gizmos.point.STAIR_GT_point, ("modal",)),
            (handles.ui.gizmos.path.STAIR_GT_path, ("modal",)), (handles.ui.gizmos.angle.STAIR_GT_angle, ("modal",)),
            (handles.ui.gizmos.bezier.STAIR_GT_bezier, ("modal",)),
            (handles.ui.gizmos.ring.STAIR_GT_ring, ("modal", "draw", "draw_select")),
            (handles.ui.gizmos.group.STAIR_GGT_handles, ("draw_prepare",)), (handles.ui.panel.STAIR_PT_panel, ("draw",))):
        for name in names:
            timed(cls, name)
    calls = [0]
    original = layout.path

    def counted(stair):
        calls[0] += 1
        return original(stair)

    layout.path = counted
    name = setup_scene()
    obj = lambda: bpy.data.objects[name]
    yield 1.0
    yield from first_click()
    space = next(a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'VIEW_3D').spaces.active
    # Blender 4.2 crashes in redraw_timer with the sidebar open, with or without add-ons.
    space.show_region_ui = bpy.app.version >= (4, 3, 0)
    yield 0.3
    result = {"redraw": {}, "arrows": {}, "drags": {}, "memory": {}}
    for case, values in CASES.items():
        for size, detail in SIZES.items():
            label = f"{case} {size}"
            stair = obj().stair

            def reset():
                stair = obj().stair
                with stair_builder.models.mesh.batch(stair):
                    for key, value in {"use_railing": False, **values, **detail, "offset": 0.3, "margin_start": 0.3}.items():
                        setattr(stair, key, value)
                obj().matrix_basis.identity()

            reset()
            look('TOP', (1.5, 0.3, 0) if "circular" not in case and case != "concentrica" else (0, 0, 0), 11)
            yield 0.2
            spent.clear()
            calls[0] = 0
            with_handles = times(redraw)
            parts = {k: round(statistics.median(v), 2) for k, v in spent.items()}
            paths = calls[0] / 16
            space.show_gizmo = False
            without = times(redraw)
            space.show_gizmo = True
            result["redraw"][label] = {"total": with_handles, "sin gizmos": without, "partes": parts, "path() por redibujado": paths}

            for arrow in layout.handles(stair):
                if arrow in ("steps", "corner_segments", "rail_count", "rail_posts", "rail_segments"):
                    # Counts have no value in world units to move.
                    continue
                prop = "handle_" + arrow

                def move():
                    value = getattr(stair, prop)
                    setattr(stair, prop, value * 1.0001)
                    redraw()

                calls[0] = 0
                result["arrows"][f"{label} {arrow}"] = times(move, 9) + [calls[0] / 10]

            for grip in ("start_ball", "end_ball", "start_bend", "end_bend", "start_handle", "end_handle", "ring",
                         "margin_start", "width"):
                reset()
                yield 0.1
                found = grips(obj())
                if grip not in found:
                    continue
                at, along, _ = found[grip]
                spent.clear()
                yield from drag([at, at + along * 30])
                modal = [v for k, v in spent.items() if k.endswith(".modal")]
                if modal:
                    result["drags"][f"{label} {grip}"] = [
                        round(statistics.median(modal[0]), 2), round(max(modal[0]), 2), len(modal[0])]
                else:
                    log("no drag", label, grip)
            reset()
            look('FRONT', (1.5, 0.3, 1.5), 15)
            yield 0.1
            at, along, _ = grips(obj())["steps"]
            spent.clear()
            yield from drag([at, at + along * 30])
            modal = spent.get("STAIR_GT_count.modal")
            if modal:
                result["drags"][f"{label} steps"] = [
                    round(statistics.median(modal), 2), round(max(modal), 2), len(modal)]
            else:
                log("no drag", label, "steps")
            reset()

    # 500 changes in a row, with redraws: does memory or time grow?
    for case in ("bezier", "circular"):
        stair = obj().stair
        with stair_builder.models.mesh.batch(stair):
            for key, value in {"use_railing": False, **CASES[case], **SIZES["normal"]}.items():
                setattr(stair, key, value)
        yield 0.3
        marks, pace = [memory()], []
        for block in range(10):
            start = perf_counter()
            for i in range(50):
                stair.width = 1 + (i % 10) * 0.01
                redraw()
            pace.append(round(1000 * (perf_counter() - start) / 50, 2))
            yield 0.05
            marks.append(memory())
        result["memory"][case] = {"MB": marks, "ms por cambio": pace, "mallas": len(bpy.data.meshes)}

    with open(os.path.join(OUT, "view.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)


if __name__ == "__main__":
    run(script)
