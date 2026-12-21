"""The ring for the center distance of a circular stair."""
import math

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

from ...controllers import drag, mouse
from ...models import layout
from .shapes import ribbon


RING_SEGMENTS = 72
# The ring stays big enough to be grabbed when the distance is almost zero.
MIN_RING = 0.15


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
        band = ribbon([(p - center) / size for p in points], lambda p: p.normalized(), 0.025)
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
        drag.finish(context, cancel, lambda: setattr(stair, "inner_radius", self.initial),
                    stair.inner_radius != self.initial, "Stair Center Distance")


def register():
    bpy.utils.register_class(STAIR_GT_ring)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_ring)
