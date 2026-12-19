"""A protractor at each end of a curved stair: turn the knob to aim that end."""
import math

import bpy
from bpy_extras import view3d_utils
from mathutils import Matrix, Vector

from . import sweep
from .point_handle import _ball

RADIUS = 1.5  # beyond the arrows of the point it surrounds, in screen-sized units
PROPERTY = {"start": "start_bend", "end": "end_bend"}


def _band(points, side, half=0.012):
    """Triangles of a flat ribbon through `points`, widened along `side(point)`."""
    triangles = []
    for a, b in zip(points, points[1:]):
        a0, a1 = a - side(a) * half, a + side(a) * half
        b0, b1 = b - side(b) * half, b + side(b) * half
        triangles += [a0, b0, b1, a0, b1, a1]
    return triangles


def _around(angle):
    return Vector((math.cos(angle), math.sin(angle), 0.0))


class STAIR_GT_angle(bpy.types.Gizmo):
    bl_idname = "STAIR_GT_angle"

    __slots__ = ("end", "ring", "spoke", "knob", "value", "initial", "grab")

    def setup(self):
        self.value = 0.0
        arc = [_around(sweep.MAX_BEND * (i / 24.0 - 1.0)) * RADIUS for i in range(49)]
        self.ring = self.new_custom_shape('TRIS', _band(arc, lambda p: p.normalized()))
        self.spoke = self.new_custom_shape('TRIS', _band(
            [Vector((0.2, 0.0, 0.0)), Vector((RADIUS, 0.0, 0.0))],
            lambda p: Vector((0.0, 1.0, 0.0))))
        self.knob = self.new_custom_shape('TRIS', _ball())

    def _draw(self, value, select_id=None):
        extra = {} if select_id is None else {"select_id": select_id}
        turn = self.matrix_world @ Matrix.Rotation(value, 4, 'Z')
        self.draw_custom_shape(self.ring, matrix=self.matrix_world, **extra)
        self.draw_custom_shape(self.spoke, matrix=turn, **extra)
        self.draw_custom_shape(
            self.knob, matrix=turn @ Matrix.Translation((RADIUS, 0.0, 0.0)), **extra)

    def draw(self, context):
        self._draw(getattr(context.active_object.stair, PROPERTY[self.end]))

    def draw_select(self, context, select_id):
        self._draw(getattr(context.active_object.stair, PROPERTY[self.end]), select_id)

    def _screen(self, context, value):
        point = view3d_utils.location_3d_to_region_2d(
            context.region, context.region_data, self.matrix_world @ (_around(value) * RADIUS))
        return None if point is None else tuple(point)

    def invoke(self, context, event):
        self.value = self.initial = getattr(context.active_object.stair, PROPERTY[self.end])
        here = self._screen(context, self.value)
        if here is None:
            return {'CANCELLED'}
        self.grab = (event.mouse_region_x - here[0], event.mouse_region_y - here[1])
        return {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        stair = context.active_object.stair
        target = (event.mouse_region_x - self.grab[0], event.mouse_region_y - self.grab[1])
        value = sweep.follow(self.value, target, lambda v: self._screen(context, v),
                             -sweep.MAX_BEND, sweep.MAX_BEND, math.radians(3.0))
        if value != self.value:
            self.value = value
            setattr(stair, PROPERTY[self.end], value)
            context.area.header_text_set("%.1f°" % math.degrees(value))
            context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        stair = context.active_object.stair
        context.area.header_text_set(None)
        if cancel:
            setattr(stair, PROPERTY[self.end], self.initial)
        elif abs(getattr(stair, PROPERTY[self.end]) - self.initial) > 1e-6:
            bpy.ops.ed.undo_push(message="Stair Direction")
        context.area.tag_redraw()


def register():
    bpy.utils.register_class(STAIR_GT_angle)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_angle)
