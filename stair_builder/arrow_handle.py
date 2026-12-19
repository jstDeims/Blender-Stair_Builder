"""Arrow that edits one measurement along its direction.

The built-in arrow gizmo leaves no undo step, so undoing it also lost the change
made before. This one adds a single step on release, and none if nothing changed.
"""
import bpy

from . import mouse
from .point_handle import _arrow

LENGTH = 1.25  # in screen-sized units
SLOW = 0.05  # how much of the movement counts while Shift is held


class STAIR_GT_arrow(bpy.types.Gizmo):
    bl_idname = "STAIR_GT_arrow"

    __slots__ = ("shape", "name", "initial", "wanted", "last", "anchor", "axis", "moved")

    def setup(self):
        self.shape = self.new_custom_shape('TRIS', _arrow(0.0, LENGTH))

    def draw(self, context):
        self.draw_custom_shape(self.shape)

    def draw_select(self, context, select_id):
        self.draw_custom_shape(self.shape, select_id=select_id)

    def invoke(self, context, event):
        stair = context.active_object.stair
        self.initial = getattr(stair, self.name)
        self.wanted = getattr(stair, "handle_" + self.name)  # in scene units
        self.anchor = self.matrix_basis.translation.copy()
        self.axis = self.matrix_basis.to_3x3().col[2].normalized()
        self.last = mouse.along_axis(context, event, self.anchor, self.axis)
        self.moved = False
        return {'CANCELLED'} if self.last is None else {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        position = mouse.along_axis(context, event, self.anchor, self.axis)
        if position is not None:
            step = position - self.last
            if self.moved or abs(step) > 1e-6:
                # Not limited, so that dragging past a limit and back does not jump.
                self.wanted += step * (SLOW if 'PRECISE' in tweak else 1.0)
                self.last = position
                self.moved = True
                setattr(context.active_object.stair, "handle_" + self.name, self.wanted)
                context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        stair = context.active_object.stair
        if cancel:
            setattr(stair, self.name, self.initial)
        elif getattr(stair, self.name) != self.initial:
            label = stair.bl_rna.properties[self.name].name or "Margin"
            bpy.ops.ed.undo_push(message="Stair " + label)
        context.area.tag_redraw()


def register():
    bpy.utils.register_class(STAIR_GT_arrow)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_arrow)
