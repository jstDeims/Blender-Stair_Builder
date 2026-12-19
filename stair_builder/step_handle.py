"""Handles for counts: a knob on a sliding stick, both spring back on release.

The built-in arrow gizmo keeps its own copy of the dragged value, so it stays
where it was dropped. This one owns its displacement and clears it on release.
"""
import bpy
from bpy.app.translations import pgettext_iface
from mathutils import Matrix

from . import mouse
from .properties import CONTEXT, steps_after_drag

HALF_STICK = 1.0
STICK_SPEED = 0.5  # the stick trails the knob
# Furthest the knob can be drawn without leaving the end of the stick.
REACH = HALF_STICK / (1.0 - STICK_SPEED)
KNOB = 0.09

# Property -> (value after a drag, label, text)
COUNTS = {
    "steps": (steps_after_drag, "Steps", "%s: %d"),
}


class STAIR_GT_count(bpy.types.Gizmo):
    bl_idname = "STAIR_GT_count"

    __slots__ = ("stick", "knob", "count", "drag", "grab", "anchor", "axis", "initial", "height", "raised", "size")

    def setup(self):
        thin = 0.012
        self.stick = self.new_custom_shape('TRIS', [
            (v.z, v.y, v.x) for v in mouse.box(thin, thin, -HALF_STICK, HALF_STICK)])
        self.knob = self.new_custom_shape('TRIS', mouse.box(KNOB, KNOB, -KNOB, KNOB))
        self.count = "steps"
        self.drag = 0.0
        self.raised = 1.0

    def _draw(self, select_id=None):
        shift = min(max(self.drag, -REACH), REACH)
        height = self.raised
        extra = {} if select_id is None else {"select_id": select_id}
        for shape, move in ((self.stick, shift * STICK_SPEED), (self.knob, shift)):
            self.draw_custom_shape(
                shape,
                matrix=self.matrix_world @ Matrix.Translation((move, 0.0, height)),
                **extra)

    def draw(self, context):
        self._draw()

    def draw_select(self, context, select_id):
        self._draw(select_id)

    def invoke(self, context, event):
        stair = context.active_object.stair
        self.initial = getattr(stair, self.count)
        self.height = stair.height
        self.anchor = self.matrix_basis.translation.copy()
        self.axis = self.matrix_basis.to_3x3().col[0].normalized()
        # Scene units in one unit of the shapes, which keep their size on screen.
        self.size = self.matrix_world.to_scale().x or 1.0
        self.grab = mouse.along_axis(context, event, self.anchor, self.axis) or 0.0
        self.drag = 0.0
        return {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        stair = context.active_object.stair
        after_drag, label, text = COUNTS[self.count]
        position = mouse.along_axis(context, event, self.anchor, self.axis)
        if position is not None:
            self.drag = (position - self.grab) / self.size
        value = after_drag(self.initial, self.drag)
        if abs(value - getattr(stair, self.count)) > 1e-4:
            setattr(stair, self.count, value)
        context.area.header_text_set(
            text % (pgettext_iface(label, CONTEXT), getattr(stair, self.count)))
        context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        self.drag = 0.0
        context.area.header_text_set(None)
        stair = context.active_object.stair
        if cancel:
            setattr(stair, self.count, self.initial)
            stair.height = self.height
        elif abs(getattr(stair, self.count) - self.initial) > 1e-4:
            bpy.ops.ed.undo_push(message="Stair " + COUNTS[self.count][1])
        context.area.tag_redraw()


def register():
    bpy.utils.register_class(STAIR_GT_count)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_count)
