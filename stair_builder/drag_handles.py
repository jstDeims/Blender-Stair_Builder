"""Bezier handles of a curved stair and the ring for the center distance of a circular one."""
import math

import bpy
from bpy_extras import view3d_utils
from mathutils import Matrix, Vector

from . import layout, mouse
from .point_handle import _ball

PROPERTY = {"start": "start_handle", "end": "end_handle"}
RING_SEGMENTS = 72
# The ring stays big enough to be grabbed when the distance is almost zero.
MIN_RING = 0.15


def _ribbon(points, side, half):
    triangles = []
    for a, b in zip(points, points[1:]):
        a0, a1 = a - side(a) * half, a + side(a) * half
        b0, b1 = b - side(b) * half, b + side(b) * half
        triangles += [a0, b0, b1, a0, b1, a1]
    return triangles


class STAIR_GT_bezier(bpy.types.Gizmo):
    """A line from one end of the stair to a knob, like a Bezier handle."""
    bl_idname = "STAIR_GT_bezier"

    __slots__ = ("end", "line", "knob", "initial", "grab", "anchor", "up")

    def setup(self):
        self.line = self.new_custom_shape('TRIS', _ribbon(
            [Vector((0.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0))],
            lambda p: Vector((0.0, 1.0, 0.0)), 0.012))
        self.knob = self.new_custom_shape('TRIS', _ball())

    def _tip(self, obj):
        """From the end of the stair to the knob, in gizmo units."""
        x, y = getattr(obj.stair, PROPERTY[self.end])
        size = self.matrix_world.to_scale().x or 1.0
        return obj.matrix_world.to_3x3() @ Vector((x, y, 0.0)) / size

    def draw(self, context):
        tip = self._tip(context.active_object)
        aim = Vector((1.0, 0.0, 0.0)).rotation_difference(tip).to_matrix().to_4x4()
        self.draw_custom_shape(
            self.line, matrix=self.matrix_world @ aim @ Matrix.Diagonal((tip.length, 1, 1, 1)))
        self.draw_custom_shape(self.knob, matrix=self.matrix_world @ Matrix.Translation(tip))

    def draw_select(self, context, select_id):
        tip = self._tip(context.active_object)
        self.draw_custom_shape(
            self.knob, matrix=self.matrix_world @ Matrix.Translation(tip), select_id=select_id)

    def _locate(self, context, event):
        return mouse.on_plane(context, event, self.anchor, self.up)

    def invoke(self, context, event):
        obj = context.active_object
        self.initial = tuple(getattr(obj.stair, PROPERTY[self.end]))
        self.up = obj.matrix_world.to_3x3().col[2].normalized()
        tip = obj.matrix_world.to_3x3() @ Vector((*self.initial, 0.0))
        self.anchor = self.matrix_basis.translation + tip
        self.grab = self._locate(context, event)
        return {'CANCELLED'} if self.grab is None else {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        obj = context.active_object
        hit = self._locate(context, event)
        if hit is not None:
            move = obj.matrix_world.to_3x3().inverted_safe() @ (hit - self.grab)
            setattr(obj.stair, PROPERTY[self.end],
                    (self.initial[0] + move.x, self.initial[1] + move.y))
            context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        stair = context.active_object.stair
        if cancel:
            setattr(stair, PROPERTY[self.end], self.initial)
        elif tuple(getattr(stair, PROPERTY[self.end])) != self.initial:
            bpy.ops.ed.undo_push(message="Stair Handle")
        context.area.tag_redraw()


class STAIR_GT_ring(bpy.types.Gizmo):
    """A ring on the inner edge: drag any part of it away from or to the center."""
    bl_idname = "STAIR_GT_ring"

    __slots__ = ("initial", "grab", "center", "outward")

    def _draw(self, context, select_id=None):
        # A thin band in the size of the stair, rebuilt as the distance changes.
        obj = context.active_object
        radius = max(layout.path(obj.stair).inner, MIN_RING)
        size = self.matrix_world.to_scale().x or 1.0
        matrix = obj.matrix_world
        points = [matrix @ Vector((radius * math.cos(a), radius * math.sin(a), 0.0))
                  for a in (2.0 * math.pi * i / RING_SEGMENTS for i in range(RING_SEGMENTS + 1))]
        center = matrix.translation
        band = _ribbon([(p - center) / size for p in points], lambda p: p.normalized(), 0.025)
        shape = self.new_custom_shape('TRIS', band)
        extra = {} if select_id is None else {"select_id": select_id}
        self.draw_custom_shape(shape, matrix=self.matrix_world, **extra)

    def draw(self, context):
        self._draw(context)

    def draw_select(self, context, select_id):
        self._draw(context, select_id)

    def invoke(self, context, event):
        obj = context.active_object
        matrix = obj.matrix_world
        radius = max(layout.path(obj.stair).inner, MIN_RING)
        click = Vector((event.mouse_region_x, event.mouse_region_y))

        def on_screen(angle):
            point = view3d_utils.location_3d_to_region_2d(
                context.region, context.region_data,
                matrix @ Vector((radius * math.cos(angle), radius * math.sin(angle), 0.0)))
            return math.inf if point is None else (point - click).length

        # The part of the ring under the mouse says which way is outwards.
        angle = min((2.0 * math.pi * i / 180 for i in range(180)), key=on_screen)
        self.center = matrix.translation.copy()
        direction = matrix.to_3x3() @ Vector((math.cos(angle), math.sin(angle), 0.0))
        self.outward = (direction.normalized(), direction.length or 1.0)
        self.initial = obj.stair.inner_radius
        self.grab = mouse.along_axis(context, event, self.center, self.outward[0])
        return {'CANCELLED'} if self.grab is None else {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        axis, scale = self.outward
        position = mouse.along_axis(context, event, self.center, axis)
        if position is not None:
            stair = context.active_object.stair
            stair.inner_radius = max(self.initial + (position - self.grab) / scale, 0.0)
            context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        stair = context.active_object.stair
        if cancel:
            stair.inner_radius = self.initial
        elif stair.inner_radius != self.initial:
            bpy.ops.ed.undo_push(message="Stair Center Distance")
        context.area.tag_redraw()


classes = (STAIR_GT_bezier, STAIR_GT_ring)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
