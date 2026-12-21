"""Handle that places the start or the end of a stair.

Each point is drawn by several of these: a ball that moves freely and, when the
point has three axes, one arrow for each of them.
"""
import bpy
from mathutils import Vector

from ...controllers import drag, mouse
from ...controllers.placement import Drag
from ...models import paths
from .shapes import arrow, ball



class STAIR_GT_point(bpy.types.Gizmo):
    bl_idname = "STAIR_GT_point"

    __slots__ = ("shape", "point", "axis", "session", "anchor", "grab", "moved")

    def setup(self):
        self.shape = None
        self.session = None

    def assign(self, point, axis):
        """Set the point it moves, and the world axis or None for the ball."""
        self.point = point
        self.axis = axis
        self.shape = self.new_custom_shape('TRIS', ball() if axis is None else arrow())

    def draw(self, context):
        self.draw_custom_shape(self.shape)

    def draw_select(self, context, select_id):
        self.draw_custom_shape(self.shape, select_id=select_id)

    def _locate(self, context, event):
        """Position of the mouse relative to where the point started."""
        if self.axis is not None:
            distance = mouse.along_axis(context, event, self.anchor, self.axis)
            return None if distance is None else self.axis * distance
        normal = None
        obj = context.active_object
        if self.point == "start" and obj.stair.shape == paths.CIRCULAR:
            # It only goes around the center, so it follows the floor.
            normal = obj.matrix_world.to_3x3().col[2].normalized()
        hit = mouse.on_plane(context, event, self.anchor, normal)
        return None if hit is None else hit - self.anchor

    def invoke(self, context, event):
        self.session = Drag(context.active_object)
        self.anchor = self.session.points[self.point].copy()
        self.grab = self._locate(context, event) or Vector()
        self.moved = False
        return {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        position = self._locate(context, event)
        if position is not None:
            move = position - self.grab
            if move.length > 1e-6 or self.moved:
                self.moved = True
                self.session.move(self.point, self.anchor + move)
                context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        drag.finish(context, cancel, self.session.cancel, self.moved, "Stair " + self.point.capitalize())
        self.session = None


def register():
    bpy.utils.register_class(STAIR_GT_point)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_point)
