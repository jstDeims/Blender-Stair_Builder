import math
from array import array
from contextlib import contextmanager
from itertools import chain

import bpy
from bpy.props import (BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty,
                       IntProperty, PointerProperty)

from . import geometry, layout, sweep

MAX_STEPS = 200
MIN_LENGTH = 0.1
MIN_HEIGHT = 0.05
FULL_TURN = 2.0 * math.pi
# Keeps Blender's own translations of common words from overriding ours.
CONTEXT = "StairBuilder"
# Distance the step-count handle travels for each step, in screen-sized units: it is
# the same for any stair and any zoom.
STEP_HANDLE_SPACING = 0.1

# What a new stair has that is not the default of its property. Files do not store
# values left at the default, so changing a default would change old stairs.
INITIAL = {"margin_start": 0.2}

_batched = set()


def _fill(mesh, vertices, faces):
    """Replace the geometry of a mesh, with flat shading."""
    mesh.clear_geometry()
    # Blender marks the faces as flat one by one, which takes longer than all the rest.
    mesh.from_pydata(vertices, [], faces, shade_flat=False)
    flat = mesh.attributes.get("sharp_face") or mesh.attributes.new("sharp_face", 'BOOLEAN', 'FACE')
    flat.data.foreach_set("value", [True] * len(faces))
    mesh.update()


def rebuild(obj):
    """Regenerate the mesh of a stair object from its parameters."""
    stair = obj.stair
    if not stair.is_stair or obj.type != 'MESH' or obj.mode == 'EDIT':
        return
    if obj.data.users > 1:
        # Linked duplicates have their own parameters, so they need their own mesh.
        obj.data = obj.data.copy()
    vertices, faces = layout.build(stair)
    _fill(obj.data, vertices, faces)


def _update(self, _context):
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


def _go_home(obj):
    """Place a stair as when it was created: placing its ends moves and turns it."""
    obj.location = obj.stair.home
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
    obj.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)


def set_initial(stair):
    """Values of a new stair, over the defaults. It also builds the mesh."""
    with batch(stair):
        for name, value in INITIAL.items():
            setattr(stair, name, value)


def reset(stair):
    """Leave a stair as it was created. Returns whether anything changed."""
    obj = stair.id_data
    # The skipped ones are worked out from the others.
    names = [prop.identifier for prop in stair.bl_rna.properties
             if prop.identifier not in {"rna_type", "name", "is_stair", "home"} and not prop.is_skip_save]

    def values():
        return [tuple(v) if hasattr(v, "__len__") and not isinstance(v, str) else v
                for v in (getattr(stair, name) for name in names)]

    before, placed, built = values(), obj.matrix_basis.copy(), _is_built(stair)
    for name in names:
        stair.property_unset(name)
    set_initial(stair)
    _go_home(obj)
    if values() == before and obj.matrix_basis == placed and built:
        return False
    return True


def _is_built(stair):
    """Whether the mesh is as its parameters say, without changes made by hand."""
    mesh = stair.id_data.data
    vertices, faces = layout.build(stair)
    if len(mesh.vertices) != len(vertices) or len(mesh.polygons) != len(faces):
        return False
    found = array('f', [0.0]) * (3 * len(vertices))
    mesh.vertices.foreach_get("co", found)
    return found == array('f', chain.from_iterable(vertices))


def _handle(prop, name=None):
    """Value of an arrow, in world units."""
    name = name or prop

    def factor(self):
        # Flat and curved stairs grow to both sides, circular ones only outwards.
        half = name == "width" and self.shape != sweep.CIRCULAR
        return layout.handle_scale(self, name) * (0.5 if half else 1.0)

    def get(self):
        return getattr(self, prop) * factor(self)

    def set_(self, value):
        setattr(self, prop, value / factor(self))

    return FloatProperty(get=get, set=set_, options={'HIDDEN', 'SKIP_SAVE'})


def _set_bezier(self, context):
    # The first time, the handles copy the curve there was, so nothing jumps.
    if self.bezier and not self.bezier_ready:
        route = sweep.ArcPath(self.length, self.width, self.curvature)
        if self.start_bend or self.end_bend:
            route = sweep.BentPath(self.length, self.width, self.curvature,
                                   self.start_bend, self.end_bend)
        with batch(self):
            self.start_handle, self.end_handle = sweep.handles_of(route)
            self.bezier_ready = True
    else:
        _update(self, context)


def _get_turns(self):
    return self.sweep / FULL_TURN


def _set_turns(self, value):
    """More or fewer turns at the same distance from each other."""
    pitch = self.pitch
    with batch(self):
        self.sweep = min(max(value * FULL_TURN, sweep.MIN_SWEEP), sweep.MAX_TURNS * FULL_TURN)
        self.height = pitch * self.turns


def _get_pitch(self):
    return self.height * FULL_TURN / self.sweep


def _set_pitch(self, value):
    self.height = value * self.sweep / FULL_TURN


_CURVED_BASES = (geometry.SLAB, geometry.INVERTED)


def _get_curved_base(self):
    # The field is only shown for circular stairs; elsewhere the base may be solid.
    base = layout.effective_base(self)
    return _CURVED_BASES.index(base) if base in _CURVED_BASES else 0


def _set_curved_base(self, value):
    self.base_type = _CURVED_BASES[value]


def _get_end_wall(self):
    lift = layout.lift(self)
    return lift + min(max(self.margin_end, -lift), self.height)


def _set_end_wall(self, value):
    lift = layout.lift(self)
    self.margin_end = min(max(value, 0.0), lift + self.height) - lift


def steps_after_drag(start, distance):
    """Step count once the handle has been dragged `distance` from where it rests."""
    return min(max(start + round(distance / STEP_HANDLE_SPACING), 1), MAX_STEPS)


class StairProperties(bpy.types.PropertyGroup):
    is_stair: BoolProperty(options={'HIDDEN'})
    # Where it was created. Stairs from before 1.10.1 go to the origin of the scene.
    home: FloatVectorProperty(size=3, options={'HIDDEN'})

    shape: EnumProperty(
        name="Shape", translation_context=CONTEXT, description="Path followed by the stair",
        items=(
            (sweep.STRAIGHT, "Flat", "Straight stair"),
            (sweep.CURVED, "Curved", "Arc between a start and an end point"),
            (sweep.CIRCULAR, "Circular", "Spiral around a center"),
        ),
        default=sweep.STRAIGHT, update=_update)
    curvature: FloatProperty(
        name="Curvature", translation_context=CONTEXT,
        description="How far the middle moves to the side. Negative curves the other way",
        default=0.8, soft_min=-10.0, soft_max=10.0, unit='LENGTH', update=_update)
    start_bend: FloatProperty(
        name="Start Direction", translation_context=CONTEXT,
        description="Turns the direction the stair leaves its start",
        default=0.0, min=-sweep.MAX_BEND, max=sweep.MAX_BEND, unit='ROTATION', update=_update)
    end_bend: FloatProperty(
        name="End Direction", translation_context=CONTEXT,
        description="Turns the direction the stair arrives at its end",
        default=0.0, min=-sweep.MAX_BEND, max=sweep.MAX_BEND, unit='ROTATION', update=_update)
    bezier: BoolProperty(
        name="Bezier Mode", translation_context=CONTEXT,
        description="Shape the curve with a handle at each end", default=False, update=_set_bezier)
    bezier_ready: BoolProperty(options={'HIDDEN'})
    start_handle: FloatVectorProperty(
        name="Start Handle", translation_context=CONTEXT,
        description="From the start point to its control point",
        size=2, default=(1.0, 0.0), subtype='XYZ', unit='LENGTH', update=_update)
    end_handle: FloatVectorProperty(
        name="End Handle", translation_context=CONTEXT,
        description="From the end point to its control point",
        size=2, default=(-1.0, 0.0), subtype='XYZ', unit='LENGTH', update=_update)
    inner_radius: FloatProperty(
        name="Center Distance", translation_context=CONTEXT,
        description="Distance from the center to the inner edge of the steps",
        default=0.5, min=0.0, unit='LENGTH', update=_update)
    start_angle: FloatProperty(
        name="Start Angle", translation_context=CONTEXT,
        description="Where the stair starts around the center",
        default=0.0, unit='ROTATION', update=_update)
    sweep: FloatProperty(
        default=FULL_TURN, min=sweep.MIN_SWEEP, max=sweep.MAX_TURNS * FULL_TURN,
        options={'HIDDEN'}, update=_update)
    turns: FloatProperty(
        name="Turns", translation_context=CONTEXT,
        description="Number of turns, keeping the distance between them",
        min=0.03, max=sweep.MAX_TURNS, options={'SKIP_SAVE'}, get=_get_turns, set=_set_turns)
    pitch: FloatProperty(
        name="Turn Distance", translation_context=CONTEXT,
        description="Height between one turn and the next",
        min=0.01, soft_max=10.0, unit='LENGTH', options={'SKIP_SAVE'},
        get=_get_pitch, set=_set_pitch)
    reverse: BoolProperty(
        name="Reverse Direction", translation_context=CONTEXT,
        description="Go up clockwise", default=False, update=_update)
    use_column: BoolProperty(
        name="Center Column", translation_context=CONTEXT,
        description="Add a column in the center", default=False, update=_update)
    column_auto: BoolProperty(
        name="Fill to Stairs", translation_context=CONTEXT,
        description="Make the column reach the inner edge of the steps",
        default=False, update=_update)
    column_radius: FloatProperty(
        name="Column Radius", translation_context=CONTEXT,
        description="Radius of the column. It can go through the stair",
        default=0.25, min=0.01, unit='LENGTH', update=_update)
    column_segments: IntProperty(
        name="Column Vertices", translation_context=CONTEXT,
        description="Vertices around the column",
        default=sweep.COLUMN_SEGMENTS, min=3, max=256, update=_update)
    column_top: FloatProperty(
        name="Column Top", translation_context=CONTEXT,
        description="How far the column rises above the stair. Negative ends it lower",
        default=0.0, soft_min=-5.0, soft_max=10.0, unit='LENGTH', update=_update)
    column_bottom: FloatProperty(
        name="Column Bottom", translation_context=CONTEXT,
        description="How far the column goes below the stair. Negative starts it higher",
        default=0.0, soft_min=-5.0, soft_max=10.0, unit='LENGTH', update=_update)
    smoothness: IntProperty(
        name="Smoothness", translation_context=CONTEXT,
        description="Sections of each step. 1 makes straight edges",
        default=4, min=1, max=16, update=_update)

    length: FloatProperty(
        name="Length", description="Total horizontal run of the stair",
        default=3.0, min=MIN_LENGTH, soft_max=20.0, unit='LENGTH', update=_update)
    height: FloatProperty(
        name="Height", description="Total rise of the steps",
        default=2.0, min=MIN_HEIGHT, soft_max=10.0, unit='LENGTH', update=_update)
    width: FloatProperty(
        name="Width", description="Total width of the stair",
        default=1.0, min=0.05, soft_max=10.0, unit='LENGTH', update=_update)
    offset: FloatProperty(
        name="Offset", translation_context=CONTEXT, description="Thickness of the base, or distance to the ground",
        default=0.2, min=0.0, soft_max=3.0, unit='LENGTH', update=_update)
    margin_start: FloatProperty(
        name="Start Margin", description="Horizontal flat base before the ramp starts",
        default=0.0, min=0.0, soft_max=10.0, unit='LENGTH', update=_update)
    # Stored relative to the offset so raising the stair keeps its shape.
    margin_end: FloatProperty(default=0.0, options={'HIDDEN'}, update=_update)
    # What the user edits: height of the wall, measured from the top of the stair.
    end_wall: FloatProperty(
        name="End Margin", description="Vertical wall below the top of the far end",
        min=0.0, soft_max=10.0, unit='LENGTH', options={'SKIP_SAVE'},
        get=_get_end_wall, set=_set_end_wall)
    steps: IntProperty(
        name="Steps", translation_context=CONTEXT, description="Number of steps",
        default=10, min=1, max=MAX_STEPS, update=_update)
    base_type: EnumProperty(
        name="Base Type", description="Shape below the steps",
        items=(
            (geometry.SLAB, "Sloped Slab", "Smooth ramp below the steps"),
            (geometry.INVERTED, "Inverted Steps", "Inverted copy of the steps below"),
            (geometry.SOLID, "Solid Base", "Raised stair filled down to the ground"),
        ),
        default=geometry.SLAB, update=_update)

    curved_base: EnumProperty(
        name="Base Type", description="Shape below the steps",
        items=(
            (geometry.SLAB, "Sloped Slab", "Smooth ramp below the steps"),
            (geometry.INVERTED, "Inverted Steps", "Inverted copy of the steps below"),
        ),
        options={'SKIP_SAVE'}, get=_get_curved_base, set=_set_curved_base)

    handle_length: _handle("length")
    handle_height: _handle("height")
    handle_width: _handle("width")
    handle_offset: _handle("offset")
    handle_curvature: _handle("curvature")
    handle_inner_radius: _handle("inner_radius")
    handle_column_top: _handle("column_top")
    handle_column_bottom: _handle("column_bottom")
    handle_margin_start: _handle("margin_start")
    handle_margin_end: _handle("end_wall", "margin_end")


def register():
    bpy.utils.register_class(StairProperties)
    bpy.types.Object.stair = PointerProperty(type=StairProperties)


def unregister():
    del bpy.types.Object.stair
    bpy.utils.unregister_class(StairProperties)
