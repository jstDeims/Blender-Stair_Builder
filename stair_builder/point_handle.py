"""Handle that places the start or the end of a stair.

Each point is drawn by several of these: a ball that moves freely and, when the
point has three axes, one arrow for each of them.
"""
import math

import bpy
from mathutils import Vector

from . import mouse, sweep
from .placement import Drag

BALL = 0.13


def _ball():
    """Triangles of a low resolution sphere."""
    def point(i, j):
        a, b = math.pi * i / 8, math.pi * j / 8
        return Vector((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a))) * BALL

    triangles = []
    for i in range(8):
        for j in range(16):
            a, b, c, d = point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1)
            if i < 7:
                triangles += [a, b, c]
            if i > 0:
                triangles += [a, c, d]
    return triangles


def _arrow(start=BALL, end=1.0):
    tip, base = Vector((0.0, 0.0, end)), end - 0.2
    rim = [Vector((0.07 * math.cos(math.pi * i / 6), 0.07 * math.sin(math.pi * i / 6), base))
           for i in range(12)]
    triangles = mouse.box(0.012, 0.012, start, base)
    for a, b in zip(rim, rim[1:] + rim[:1]):
        triangles += [a, b, tip, b, a, Vector((0.0, 0.0, base))]
    return triangles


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
        self.shape = self.new_custom_shape('TRIS', _ball() if axis is None else _arrow())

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
        if self.point == "start" and obj.stair.shape == sweep.CIRCULAR:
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
        if cancel:
            self.session.cancel()
        elif self.moved:
            bpy.ops.ed.undo_push(message="Stair " + self.point.capitalize())
        self.session = None
        context.area.tag_redraw()


def register():
    bpy.utils.register_class(STAIR_GT_point)


def unregister():
    bpy.utils.unregister_class(STAIR_GT_point)
