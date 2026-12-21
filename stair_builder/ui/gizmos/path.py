"""Handles that slide along the course of a curved or circular stair.

"end" is the ball at the top of a circular stair: it makes the stair longer or
shorter at the same slope. "margin_start" is the grip where the ramp begins.
"corner_angle" is the ball that opens or closes a corner stair.
"""
import math

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

from ...controllers import drag
from ...models import corner, layout, paths
from ...models.geometry import FULL_TURN, MIN_HEIGHT
from ...models.mesh import batch
from ...translations import CONTEXT
from .shapes import ball, grip


class STAIR_GT_path(bpy.types.Gizmo):
    bl_idname = "STAIR_GT_path"

    __slots__ = ("shape", "kind", "value", "initial", "grab", "pitch")

    def setup(self):
        self.shape = None
        self.value = 0.0

    def assign(self, kind):
        self.kind = kind
        self.shape = self.new_custom_shape('TRIS', grip() if kind == "margin_start" else ball())

    def draw(self, context):
        self.draw_custom_shape(self.shape)

    def draw_select(self, context, select_id):
        self.draw_custom_shape(self.shape, select_id=select_id)

    def _point(self, obj, value, route):
        """World position of the handle for a value of what it edits."""
        stair = obj.stair
        if self.kind == "corner_angle":
            radius = stair.width + stair.length
            return obj.matrix_world @ Vector((radius * math.cos(value), radius * math.sin(value), 0.0))
        if self.kind == "end":
            route = paths.HelixPath(stair.inner_radius, stair.width, stair.start_angle,
                                    value, stair.reverse)
            z = layout.lift(stair) + self.pitch * value / FULL_TURN
            return obj.matrix_world @ Vector((*route.at(route.length), z))
        return obj.matrix_world @ Vector((*route.at(value, layout.margin_edge(stair)), 0.0))

    def _screen(self, context, obj, value, route):
        point = view3d_utils.location_3d_to_region_2d(
            context.region, context.region_data, self._point(obj, value, route))
        return None if point is None else tuple(point)

    def invoke(self, context, event):
        obj = context.active_object
        stair = obj.stair
        self.pitch = stair.pitch
        route = layout.path(stair)
        if self.kind == "corner_angle":
            self.value = stair.corner_angle
        else:
            self.value = stair.sweep if self.kind == "end" else min(stair.margin_start, route.length)
        self.initial = self._edited(stair)
        here = self._screen(context, obj, self.value, route)
        if here is None:
            return {'CANCELLED'}
        self.grab = (event.mouse_region_x - here[0], event.mouse_region_y - here[1])
        return {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        obj = context.active_object
        stair = obj.stair
        target = (event.mouse_region_x - self.grab[0], event.mouse_region_y - self.grab[1])
        # Looked up once: moving the margin does not change the curve.
        route = layout.path(stair)
        if self.kind == "corner_angle":
            low, high, step = corner.MIN_ANGLE, corner.MAX_ANGLE, math.radians(2.0)
        elif self.kind == "end":
            low = max(paths.MIN_SWEEP, MIN_HEIGHT * FULL_TURN / self.pitch)
            high, step = paths.MAX_TURNS * FULL_TURN, math.radians(2.0)
        else:
            low, high = 0.0, route.length
            step = high / 200.0
        value = paths.follow(
            self.value, target, lambda v: self._screen(context, obj, v, route), low, high, step)
        if value != self.value:
            self.value = value
            if self.kind == "corner_angle":
                stair.corner_angle = value
                context.area.header_text_set("%s: %.0f\u00b0" % (
                    bpy.app.translations.pgettext_iface("Angle", CONTEXT), math.degrees(value)))
            elif self.kind == "end":
                with batch(stair):
                    stair.sweep = value
                    stair.height = self.pitch * value / FULL_TURN
                text = "%s: %.2f" % (bpy.app.translations.pgettext_iface("Turns", CONTEXT),
                                     stair.turns)
                context.area.header_text_set(text)
            else:
                stair.margin_start = value
            context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        stair = context.active_object.stair
        context.area.header_text_set(None)

        def restore():
            sweep, height, margin, angle = self.initial
            with batch(stair):
                stair.sweep, stair.height, stair.margin_start = sweep, height, margin
                # Setting it again would only note it, even if nothing changed.
                if stair.corner_angle != angle:
                    stair.corner_angle = angle

        drag.finish(context, cancel, restore, self._edited(stair) != self.initial, "Stair Edit")

    @staticmethod
    def _edited(stair):
        return stair.sweep, stair.height, stair.margin_start, stair.corner_angle


def register():
    bpy.utils.register_class(STAIR_GT_path)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_path)
