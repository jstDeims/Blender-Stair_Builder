"""Keeps meshes up to date when no property callback runs."""
import bpy
from bpy.app.handlers import persistent

from ..models import mesh


def _curves(action):
    if hasattr(action, "fcurves"):  # Blender 4.2 and 4.3
        return action.fcurves
    return [curve for layer in action.layers for strip in layer.strips
            for bag in strip.channelbags for curve in bag.fcurves]


def _is_animated(obj):
    """Whether keys or drivers change the settings of this stair."""
    data = obj.animation_data
    if data is None:
        return False
    actions = [data.action] + [strip.action for track in data.nla_tracks for strip in track.strips]
    curves = list(data.drivers) + [c for action in actions if action for c in _curves(action)]
    return any(curve.data_path.startswith("stair.") for curve in curves)


@persistent
def _after_frame(scene, _depsgraph=None):
    for obj in scene.objects:
        if obj.type == 'MESH' and obj.stair.is_stair and _is_animated(obj):
            mesh.rebuild(obj, only_if_changed=True)


@persistent
def _after_update(_scene, _depsgraph=None):
    if mesh.pending:
        mesh.rebuild_pending()


@persistent
def _after_load(_path):
    mesh.pending.clear()


HANDLERS = (("frame_change_post", _after_frame), ("depsgraph_update_post", _after_update),
            ("load_post", _after_load))


def register():
    for name, handler in HANDLERS:
        getattr(bpy.app.handlers, name).append(handler)


def unregister():
    for name, handler in HANDLERS:
        getattr(bpy.app.handlers, name).remove(handler)
    mesh.pending.clear()
