"""Bezier handles of a curved stair."""
import bpy
from mathutils import Matrix, Vector

from ...controllers import drag, mouse
from .shapes import ball, ribbon


PROPERTY = {"start": "start_handle", "end": "end_handle"}


class STAIR_GT_bezier(bpy.types.Gizmo):
    """A line from one end of the stair to a knob, like a Bezier handle."""
    bl_idname = "STAIR_GT_bezier"

    __slots__ = ("end", "line", "knob", "initial", "grab", "anchor", "up")

    def setup(self):
        self.line = self.new_custom_shape('TRIS', ribbon(
            [Vector((0.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0))],
            lambda p: Vector((0.0, 1.0, 0.0))))
        self.knob = self.new_custom_shape('TRIS', ball())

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
        drag.finish(context, cancel, lambda: setattr(stair, PROPERTY[self.end], self.initial),
                    tuple(getattr(stair, PROPERTY[self.end])) != self.initial, "Stair Handle")


def register():
    bpy.utils.register_class(STAIR_GT_bezier)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_bezier)
