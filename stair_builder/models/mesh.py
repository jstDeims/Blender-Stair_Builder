"""Writes the mesh of a stair object, the only place that touches its geometry."""
from array import array
from contextlib import contextmanager
from itertools import chain

import bpy

from . import layout


_batched = set()
# Stairs changed while in Edit Mode, waiting to leave it (by session_uid).
pending = set()


def _coordinates(vertices):
    return array('f', chain.from_iterable(vertices))


def _read(points, attribute="co", size=3, kind='f'):
    found = array(kind, [0]) * (size * len(points))
    points.foreach_get(attribute, found)
    return found


def _same_topology(mesh, vertices, faces):
    """Whether the mesh already has these faces, so only its vertices have to move."""
    return (len(mesh.vertices) == len(vertices) and len(mesh.polygons) == len(faces)
            and len(mesh.loops) == sum(map(len, faces))
            and _read(mesh.polygons, "loop_total", 1, 'i') == array('i', map(len, faces))
            and _read(mesh.loops, "vertex_index", 1, 'i') == array('i', chain.from_iterable(faces)))


def _replace(mesh, vertices, faces):
    """New geometry, with flat shading. UVs and other attributes can not be carried over."""
    used = set(_read(mesh.polygons, "material_index", 1, 'i'))
    mesh.clear_geometry()
    # Blender marks the faces as flat one by one, which takes longer than all the rest.
    mesh.from_pydata(vertices, [], faces, shade_flat=False)
    flat = mesh.attributes.get("sharp_face") or mesh.attributes.new("sharp_face", 'BOOLEAN', 'FACE')
    flat.data.foreach_set("value", [True] * len(faces))
    # A material given to the whole stair stays; one for each face has no face to go to.
    if len(used) == 1 and 0 not in used:
        mesh.polygons.foreach_set("material_index", array('i', used) * len(faces))


def _move_shape_keys(mesh, coordinates):
    """Carry the keys along with the stair, keeping what each one changes."""
    keys = mesh.shape_keys
    if not keys or 3 * len(keys.reference_key.data) != len(coordinates):
        # With another number of steps they can not be matched; they are kept as they are.
        return
    old = _read(keys.reference_key.data)
    shift = [new - was for new, was in zip(coordinates, old)]
    for block in keys.key_blocks:
        block.data.foreach_set("co", array('f', (v + d for v, d in zip(_read(block.data), shift))))


def _fill(mesh, vertices, faces):
    """Give a mesh this geometry, keeping what the user added to it when possible."""
    coordinates = _coordinates(vertices)
    if not _same_topology(mesh, vertices, faces):
        _replace(mesh, vertices, faces)
    mesh.vertices.foreach_set("co", coordinates)
    _move_shape_keys(mesh, coordinates)
    mesh.update()


def _matches(mesh, vertices, faces):
    return (len(mesh.vertices) == len(vertices) and len(mesh.polygons) == len(faces)
            and _read(mesh.vertices) == _coordinates(vertices))


def rebuild(obj, only_if_changed=False):
    """Regenerate the mesh of a stair object from its parameters."""
    stair = obj.stair
    if not stair.is_stair or obj.type != 'MESH' or obj.library:
        return
    if obj.mode == 'EDIT':
        pending.add(obj.session_uid)
        return
    vertices, faces = layout.build(stair)
    if only_if_changed and _matches(obj.data, vertices, faces):
        return
    if obj.data.library or obj.data.users - obj.data.use_fake_user > 1:
        # Linked duplicates have their own parameters, so they need their own mesh.
        obj.data = obj.data.copy()
    _fill(obj.data, vertices, faces)


def rebuild_pending():
    """Rebuild the stairs that have left Edit Mode since they were changed."""
    for obj in bpy.data.objects:
        if obj.session_uid in pending and obj.mode != 'EDIT':
            pending.discard(obj.session_uid)
            rebuild(obj)


def on_change(self, _context):
    if self.id_data.as_pointer() not in _batched:
        rebuild(self.id_data)


@contextmanager
def batch(stair):
    """Change several values and rebuild the mesh only once."""
    key = stair.id_data.as_pointer()
    if key in _batched:
        yield
        return
    _batched.add(key)
    try:
        yield
    finally:
        _batched.discard(key)
    rebuild(stair.id_data)


def is_built(stair):
    """Whether the mesh is as its parameters say, without changes made by hand."""
    return _matches(stair.id_data.data, *layout.build(stair))
