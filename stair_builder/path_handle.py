"""Handles that slide along the course of a curved or circular stair.

"end" is the ball at the top of a circular stair: it makes the stair longer or
shorter at the same slope. "margin_start" is the arrow where the ramp begins.
"""
import math

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

from . import layout, sweep
from .point_handle import _arrow, _ball
from .properties import FULL_TURN, MIN_HEIGHT, batch


class STAIR_GT_path(bpy.types.Gizmo):
    bl_idname = "STAIR_GT_path"

    __slots__ = ("shape", "kind", "value", "initial", "grab", "pitch")

    def setup(self):
        self.shape = None
        self.value = 0.0

    def assign(self, kind):
        self.kind = kind
        self.shape = self.new_custom_shape('TRIS', _ball() if kind == "end" else _arrow())

    def draw(self, context):
        self.draw_custom_shape(self.shape)

    def draw_select(self, context, select_id):
        self.draw_custom_shape(self.shape, select_id=select_id)

    def _point(self, obj, value, route):
        """World position of the handle for a value of what it edits."""
        stair = obj.stair
        if self.kind == "end":
            route = sweep.HelixPath(stair.inner_radius, stair.width, stair.start_angle,
                                    value, stair.reverse)
            z = layout.lift(stair) + self.pitch * value / FULL_TURN
            return obj.matrix_world @ Vector((*route.at(route.length), z))
        return obj.matrix_world @ Vector((*route.at(value, stair.width / 2.0), 0.0))

    def _screen(self, context, obj, value, route):
        point = view3d_utils.location_3d_to_region_2d(
            context.region, context.region_data, self._point(obj, value, route))
        return None if point is None else tuple(point)

    def invoke(self, context, event):
        obj = context.active_object
        stair = obj.stair
        self.pitch = stair.pitch
        route = layout.path(stair)
        self.value = stair.sweep if self.kind == "end" else min(stair.margin_start, route.length)
        self.initial = (stair.sweep, stair.height, stair.margin_start)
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
        if self.kind == "end":
            low = max(sweep.MIN_SWEEP, MIN_HEIGHT * FULL_TURN / self.pitch)
            high, step = sweep.MAX_TURNS * FULL_TURN, math.radians(2.0)
        else:
            low, high = 0.0, route.length
            step = high / 200.0
        value = sweep.follow(
            self.value, target, lambda v: self._screen(context, obj, v, route), low, high, step)
        if value != self.value:
            self.value = value
            if self.kind == "end":
                with batch(stair):
                    stair.sweep = value
                    stair.height = self.pitch * value / FULL_TURN
                text = "%s: %.2f" % (bpy.app.translations.pgettext_iface("Turns", "StairBuilder"),
                                     stair.turns)
                context.area.header_text_set(text)
            else:
                stair.margin_start = value
            context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        stair = context.active_object.stair
        context.area.header_text_set(None)
        turns, height, margin = self.initial
        if cancel:
            with batch(stair):
                stair.sweep, stair.height, stair.margin_start = turns, height, margin
        elif (stair.sweep, stair.height, stair.margin_start) != self.initial:
            bpy.ops.ed.undo_push(message="Stair Edit")
        context.area.tag_redraw()


def register():
    bpy.utils.register_class(STAIR_GT_path)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_path)
