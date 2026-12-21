"""A circle around a part of the railing: drag away from the part to thicken it.

During the drag, the mouse wheel changes the section vertices.

It lies across the part and grows with it, like a cross section.
"""
import math

import bpy
from bpy.app.translations import pgettext_iface
from mathutils import Vector

from ...controllers import drag, mouse
from ...translations import CONTEXT
from .arrow import SLOW
from .shapes import ribbon

SEGMENTS = 48
# In screen-sized units: the room left around the part, the smallest circle, half the line.
GAP = 0.07
SMALLEST = 0.12
LINE = 0.018
# Radius over thickness: it clears the corners of a square section.
AROUND = 0.75
# How much the measurement grows when the circle does: a thickness grows to both sides.
GROWTH = {"rail_post_thickness": 2.0, "rail_thickness": 2.0}


def radius(thickness, unit):
    """Radius in screen-sized units for a thickness in the scene; `unit` scene units each."""
    return max(thickness * AROUND / unit + GAP, SMALLEST)


class STAIR_GT_circle(bpy.types.Gizmo):
    bl_idname = "STAIR_GT_circle"

    __slots__ = ("name", "initial", "sides", "wanted", "last", "anchor", "axis")

    def _shape(self, context):
        stair = context.active_object.stair
        unit = self.matrix_world.to_scale().x or 1.0
        reach = radius(getattr(stair, "handle_" + self.name), unit)
        points = [Vector((math.cos(a), math.sin(a), 0.0)) * reach
                  for a in (2.0 * math.pi * i / SEGMENTS for i in range(SEGMENTS + 1))]
        # Widened two ways, so that seen edge on it is still a line that can be grabbed.
        flat = ribbon(points, lambda p: p.normalized(), LINE)
        upright = ribbon(points, lambda p: Vector((0.0, 0.0, 1.0)), LINE)
        return self.new_custom_shape('TRIS', flat + upright)

    def draw(self, context):
        self.draw_custom_shape(self._shape(context))

    def draw_select(self, context, select_id):
        self.draw_custom_shape(self._shape(context), select_id=select_id)

    def _reach(self, context, event):
        """Distance from the mouse to the axis of the part."""
        hit = mouse.on_plane(context, event, self.anchor, self.axis)
        if hit is None:
            return None
        away = hit - self.anchor
        return (away - self.axis * away.dot(self.axis)).length

    def invoke(self, context, event):
        stair = context.active_object.stair
        self.initial = getattr(stair, self.name)
        self.sides = stair.rail_sides
        self.wanted = getattr(stair, "handle_" + self.name)  # in scene units
        self.anchor = self.matrix_basis.translation.copy()
        self.axis = self.matrix_basis.to_3x3().col[2].normalized()
        self.last = self._reach(context, event)
        return {'CANCELLED'} if self.last is None else {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        if event.type in {'WHEELUPMOUSE', 'WHEELDOWNMOUSE'}:
            stair = context.active_object.stair
            stair.rail_sides += 1 if event.type == 'WHEELUPMOUSE' else -1
            context.area.header_text_set(
                "%s: %d" % (pgettext_iface("Section Vertices", CONTEXT), stair.rail_sides))
            context.area.tag_redraw()
            return {'RUNNING_MODAL'}
        reach = self._reach(context, event)
        if reach is not None and abs(reach - self.last) > 1e-6:
            step = (reach - self.last) * GROWTH[self.name]
            self.wanted += step * (SLOW if 'PRECISE' in tweak else 1.0)
            self.last = reach
            setattr(context.active_object.stair, "handle_" + self.name, self.wanted)
            context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        stair = context.active_object.stair
        label = stair.bl_rna.properties[self.name].name
        context.area.header_text_set(None)

        def restore():
            setattr(stair, self.name, self.initial)
            stair.rail_sides = self.sides

        changed = getattr(stair, self.name) != self.initial or stair.rail_sides != self.sides
        drag.finish(context, cancel, restore, changed, "Stair " + label)


def register():
    bpy.utils.register_class(STAIR_GT_circle)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_circle)
