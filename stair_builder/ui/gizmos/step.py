"""Counts: a double chevron at the end of what they repeat.

Drag it onwards to add more and back to remove them. The steps keep their size, so
the stair grows or shrinks with them and its end follows the mouse.
"""
import bpy
from bpy.app.translations import pgettext_iface

from ...controllers import drag, mouse
from ...models.state import resize, size_of
from ...translations import CONTEXT
from .shapes import chevrons

# Property -> label; the limits are those of the property
COUNTS = {
    "steps": "Steps",
    "corner_segments": "Subdivisions",
    "rail_count": "Rails",
    "rail_posts": "Posts",
    "rail_segments": "Segments",
}
# Travel for one more, in screen-sized units. Steps go by their own size instead.
SPACING = 0.2


class STAIR_GT_count(bpy.types.Gizmo):
    bl_idname = "STAIR_GT_count"

    __slots__ = ("shape", "count", "step", "spacing", "grab", "anchor", "axis", "initial", "size")

    def setup(self):
        self.shape = self.new_custom_shape('TRIS', chevrons())
        self.count = "steps"
        self.step = 0.0

    def draw(self, context):
        self.draw_custom_shape(self.shape)

    def draw_select(self, context, select_id):
        self.draw_custom_shape(self.shape, select_id=select_id)

    def invoke(self, context, event):
        stair = context.active_object.stair
        self.initial = getattr(stair, self.count)
        self.size = size_of(stair)
        self.anchor = self.matrix_basis.translation.copy()
        self.axis = self.matrix_basis.to_3x3().col[2].normalized()
        # `step` is the length of one step in the scene; the others follow the screen.
        unit = self.matrix_world.to_scale().x or 1.0
        self.spacing = self.step if self.count == "steps" and self.step > 0.0 else SPACING * unit
        self.grab = mouse.along_axis(context, event, self.anchor, self.axis)
        return {'CANCELLED'} if self.grab is None else {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        stair = context.active_object.stair
        limits = stair.bl_rna.properties[self.count]
        position = mouse.along_axis(context, event, self.anchor, self.axis)
        if position is not None:
            moved = round((position - self.grab) / self.spacing)
            value = min(max(self.initial + moved, limits.hard_min), limits.hard_max)
            if value != getattr(stair, self.count):
                if self.count == "steps":
                    resize(stair, self.size, value)
                else:
                    setattr(stair, self.count, value)
        context.area.header_text_set(
            "%s: %d" % (pgettext_iface(COUNTS[self.count], CONTEXT), getattr(stair, self.count)))
        context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        context.area.header_text_set(None)
        stair = context.active_object.stair

        def restore():
            if self.count == "steps":
                resize(stair, self.size, self.initial)
            else:
                setattr(stair, self.count, self.initial)

        drag.finish(context, cancel, restore, getattr(stair, self.count) != self.initial,
                    "Stair " + COUNTS[self.count])


def register():
    bpy.utils.register_class(STAIR_GT_count)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_count)
