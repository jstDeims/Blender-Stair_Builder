"""Simulated mouse and keyboard for the tests that need a Blender window.

Set STAIR_SRC to test a copy of the add-on kept in another folder.
"""
import hashlib
import math
import os
import sys
import traceback
from array import array

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

sys.path.insert(0, os.environ.get("STAIR_SRC") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import stair_builder
from stair_builder.models import layout, paths

OUT = sys.argv[-1]
failures = []


def log(*args):
    with open(os.path.join(OUT, "sim.log"), "a", encoding="utf-8") as f:
        print(*args, file=f)


def expect(label, ok, *info):
    log("ok  " if ok else "FAIL", label, *info)
    if not ok:
        failures.append(label)
    return ok


def view():
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    return window, area, next(r for r in area.regions if r.type == 'WINDOW')


def override():
    window, area, region = view()
    return bpy.context.temp_override(window=window, area=area, region=region)


def shot(name):
    with override():
        bpy.ops.screen.screenshot_area(filepath=os.path.join(OUT, name + ".png"))


def px(point):
    _, area, region = view()
    p = view3d_utils.location_3d_to_region_2d(region, area.spaces.active.region_3d, Vector(point))
    return Vector((region.x + p.x, region.y + p.y))


def send(kind, value, xy, **keys):
    view()[0].event_simulate(type=kind, value=value, x=int(xy[0]), y=int(xy[1]), **keys)


def look(axis, location, distance):
    with override():
        bpy.ops.view3d.view_axis(type=axis)
    rv = view()[1].spaces.active.region_3d
    rv.view_perspective = 'ORTHO'
    rv.view_location, rv.view_distance = location, distance


def drag(path, name=None, cancel=False):
    send('MOUSEMOVE', 'NOTHING', path[0] + Vector((2, 0)))
    yield 0.15
    send('MOUSEMOVE', 'NOTHING', path[0])
    yield 0.15
    send('LEFTMOUSE', 'PRESS', path[0])
    yield 0.1
    for a, b in zip(path, path[1:]):
        for i in range(1, 5):
            send('MOUSEMOVE', 'NOTHING', a.lerp(b, i / 4))
            yield 0.04
    if name:
        shot(name)
    if cancel:
        send('ESC', 'PRESS', path[-1])
        yield 0.1
        send('ESC', 'RELEASE', path[-1])
        yield 0.1
    send('LEFTMOUSE', 'RELEASE', path[-1])
    yield 0.2


def until(ready, limit=2.0):
    """Wait for something to happen instead of for a fixed time."""
    waited = 0.0
    while not ready() and waited < limit:
        waited += 0.03
        yield 0.03


def first_click():
    """The first click in a new window is lost: spend it on the header."""
    region = view()[2]
    yield from drag([Vector((region.x + 700, region.y + region.height + 12))] * 2)


def gizmo_size():
    preferences = bpy.context.preferences
    return preferences.view.gizmo_size * preferences.system.ui_scale


# --- State -----------------------------------------------------------------

def parameters(stair):
    values = {}
    for prop in stair.bl_rna.properties:
        if prop.identifier in ("rna_type", "name") or prop.identifier.startswith("handle_"):
            continue
        value = getattr(stair, prop.identifier)
        values[prop.identifier] = tuple(value) if getattr(prop, "is_array", False) else value
    return values


def mesh_digest(mesh):
    coords = array('f', [0.0]) * (3 * len(mesh.vertices))
    mesh.vertices.foreach_get("co", coords)
    loops = array('i', [0]) * len(mesh.loops)
    mesh.loops.foreach_get("vertex_index", loops)
    return hashlib.md5(coords.tobytes() + loops.tobytes()).hexdigest()[:10]


def fingerprint():
    """Everything undo has to bring back."""
    objects = {}
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            objects[obj.name] = (parameters(obj.stair), tuple(map(tuple, obj.matrix_basis)),
                                 mesh_digest(obj.data))
    return bpy.context.scene.get("mark", 0), objects


def difference(a, b):
    """Short text with what changed between two fingerprints."""
    found = []
    if a[0] != b[0]:
        found.append(f"mark {a[0]}->{b[0]}")
    for name in sorted(set(a[1]) | set(b[1])):
        one, two = a[1].get(name), b[1].get(name)
        if one is None or two is None:
            found.append(f"{name} {'appears' if one is None else 'missing'}")
            continue
        found += [f"{name}.{k} {one[0][k]}->{two[0][k]}" for k in one[0] if one[0][k] != two[0][k]]
        found += [f"{name} {w}" for w, i in (("matrix", 1), ("mesh", 2)) if one[i] != two[i]]
    return "; ".join(found)


def mesh_matches(obj):
    """Whether the mesh is the one its parameters describe."""
    vertices, faces = layout.build(obj.stair)
    return len(vertices) == len(obj.data.vertices) and len(faces) == len(obj.data.polygons) and all(
        (Vector(a) - b.co).length < 1e-4 for a, b in zip(vertices, obj.data.vertices))


# --- Handles ---------------------------------------------------------------

ARROWS = {"margin_end": "end_wall"}


def step_pixels(obj):
    """How far on screen one step of the stair is, along its chevron."""
    origin, direction = layout.handles(obj.stair)["steps"]
    matrix = obj.matrix_world
    return (px(matrix @ (origin + direction)) - px(matrix @ origin)).length


def show_stairs_tab(area):
    """Open the tab of the add-on in the sidebar of an area."""
    region = next(r for r in area.regions if r.type == 'UI')
    try:
        region.active_panel_category = "Stairs"
    except AttributeError:
        # Read-only in newer versions: click the tab, the one under Item, Tool, View and Animation.
        tab = Vector((area.x + area.width - 14, area.y + area.height - 290))
        yield from drag([tab, tab])
    yield 0.3


def grips(obj):
    """name -> (screen position of the handle, screen direction to drag it, property)."""
    stair, matrix, size = obj.stair, obj.matrix_world, gizmo_size()
    found = {}

    def towards(a, b):
        d = px(b) - px(a)
        return d.normalized() if d.length > 1e-3 else None

    for name, (origin, direction) in layout.handles(stair).items():
        if name == "steps":
            # A chevron that points the way the steps go on.
            along = towards(matrix @ origin, matrix @ origin + matrix.to_3x3() @ direction)
            if along:
                found[name] = (px(matrix @ origin) + along * size * 0.26, along, "steps")
            continue
        prop = ARROWS.get(name, name)
        value = getattr(stair, prop)
        if name == "width" and stair.shape != 'CIRCULAR':
            value /= 2.0
        at = matrix @ (origin + direction * value)
        along = towards(at, at + matrix.to_3x3() @ direction)
        if along:
            found[name] = (px(at) + along * size * 0.18, along, prop)

    if stair.shape in ('STRAIGHT', 'CORNER'):
        return found
    points = {k: matrix @ p for k, p in layout.points(stair).items()}
    route = layout.path(stair)
    if stair.shape == 'CURVED':
        found["start_ball"] = (px(points["start"]), Vector((-0.8, 0.6)), "length")
        found["end_ball"] = (px(points["end"]), Vector((0.8, 0.6)), "length")
        for end in ("start", "end"):
            for axis, letter in ((Vector((1, 0, 0)), "x"), (Vector((0, 1, 0)), "y"), (Vector((0, 0, 1)), "z")):
                along = towards(points[end], points[end] + axis)
                if along:
                    found[f"{end}_{letter}"] = (px(points[end]) + along * size * 0.9, along, "length" if letter != "z" else "height")
            if stair.bezier:
                tip = points[end] + matrix.to_3x3() @ Vector((*getattr(stair, end + "_handle"), 0))
                found[end + "_handle"] = (px(tip), Vector((0.5, 0.8)), end + "_handle")
            else:
                half = paths.ArcPath(stair.length, stair.width, stair.curvature).angle / 2
                a = (half + math.pi if end == "start" else -half) + getattr(stair, end + "_bend")
                out = Vector((math.cos(a), math.sin(a)))
                found[end + "_bend"] = (px(points[end]) + out * size * 1.5,
                                        Vector((-out.y, out.x)), end + "_bend")
    else:
        bearing = route.bearing(0)
        found["start_ball"] = (px(points["start"]), Vector((-math.sin(bearing), math.cos(bearing))), "start_angle")
        ahead = Vector((*route.direction(route.length), 0))
        found["end_ball"] = (px(points["end"]), towards(points["end"], points["end"] + ahead) or Vector((1, 0)), "sweep")
        spot = matrix @ Vector((-route.inner * 0.6, -route.inner * 0.8, 0))
        found["ring"] = (px(spot), towards(matrix.translation, spot) or Vector((1, 0)), "inner_radius")
    if layout.effective_base(stair) == 'SLAB':
        s = min(stair.margin_start, route.length)
        at = matrix @ Vector((*route.at(s, layout.margin_edge(stair)), 0))
        along = towards(at, at + Vector((*route.direction(s), 0)))
        if along:
            found["margin_start"] = (px(at) + along * size * 0.18, along, "margin_start")
    return found


def setup_scene():
    stair_builder.register()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    with override():
        bpy.ops.mesh.stair_add()
    return bpy.context.active_object.name


def run(script):
    steps = script()

    def tick():
        try:
            return next(steps)
        except StopIteration:
            log("DONE, failures:", failures)
        except Exception:
            log(traceback.format_exc())
        bpy.ops.wm.quit_blender()

    bpy.app.timers.register(tick, first_interval=2.0)
