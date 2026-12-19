import math

import bpy
from mathutils import Matrix, Quaternion, Vector

from . import geometry, layout, sweep
from .layout import X, Y, Z

COLORS = {
    "length": (1.0, 0.25, 0.3),
    "width": (0.5, 0.85, 0.1),
    "height": (0.2, 0.55, 1.0),
    "offset": (1.0, 0.6, 0.0),
    "steps": (0.85, 0.35, 1.0),
    "inner_radius": (1.0, 0.25, 0.3),
    "curvature": (1.0, 0.9, 0.2),
    "margin_start": (0.1, 0.85, 0.85),
    "margin_end": (0.1, 0.85, 0.85),
    "column_top": (0.95, 0.95, 0.95),
    "column_bottom": (0.95, 0.95, 0.95),
}
COUNTS = ("steps",)
POINT_COLORS = {"start": (0.3, 0.9, 0.4), "end": (1.0, 0.95, 0.85)}
AXES = ((X, (1.0, 0.25, 0.3)), (Y, (0.5, 0.85, 0.1)), (Z, (0.2, 0.55, 1.0)))


def _style(gz, color):
    gz.use_draw_modal = True
    gz.color = color
    gz.alpha = 0.8
    gz.color_highlight = (1.0, 1.0, 1.0)
    gz.alpha_highlight = 1.0


def _faces_view(context, position, axis):
    rv3d = context.region_data
    if rv3d.is_perspective:
        sight = position - rv3d.view_matrix.inverted().translation
    else:
        sight = rv3d.view_rotation @ Z
    return sight.length > 0.0 and abs(sight.normalized().dot(axis)) > 0.97


def _place_angle(gz, stair, matrix, rotation):
    """Center a protractor on an end, zero being the way the plain arc goes."""
    half = sweep.ArcPath(stair.length, stair.width, stair.curvature).angle / 2.0
    # At the start it opens backwards, away from the stair.
    heading = half + math.pi if gz.end == "start" else -half
    gz.matrix_basis = (Matrix.Translation(matrix @ layout.points(stair)[gz.end])
                       @ (rotation @ Quaternion(Z, heading)).to_matrix().to_4x4())


def _place_follower(gz, stair, matrix):
    """Put a handle that slides along the stair; False if this stair has none."""
    if stair.shape == sweep.STRAIGHT:
        return False
    if gz.kind == "end":
        if stair.shape != sweep.CIRCULAR:
            return False
        gz.matrix_basis = Matrix.Translation(matrix @ layout.points(stair)["end"])
        return True
    if layout.effective_base(stair) != geometry.SLAB:
        return False
    # Where the ramp begins, pointing the way the stair goes there.
    route = layout.path(stair)
    s = min(stair.margin_start, route.length)
    position = matrix @ Vector((*route.at(s, stair.width / 2.0), 0.0))
    forward = matrix.to_3x3() @ Vector((*route.direction(s), 0.0))
    aim = Z.rotation_difference(forward)
    gz.matrix_basis = Matrix.Translation(position) @ aim.to_matrix().to_4x4()
    return True


class STAIR_GGT_handles(bpy.types.GizmoGroup):
    bl_idname = "STAIR_GGT_handles"
    bl_label = "Stair Handles"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'WINDOW'
    bl_options = {'3D', 'PERSISTENT'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return (context.mode == 'OBJECT' and obj is not None
                and obj.select_get() and obj.stair.is_stair)

    def setup(self, context):
        self.handles = {}
        for name, color in COLORS.items():
            if name in COUNTS:
                gz = self.gizmos.new("STAIR_GT_count")
                gz.count = name
            else:
                gz = self.gizmos.new("STAIR_GT_arrow")
                gz.name = name
            _style(gz, color)
            self.handles[name] = gz

        self.angles = []
        for end, color in (("start", (0.4, 0.75, 1.0)), ("end", (1.0, 0.55, 0.75))):
            gz = self.gizmos.new("STAIR_GT_angle")
            gz.end = end
            _style(gz, color)
            self.angles.append(gz)

        self.beziers = []
        for end, color in (("start", (0.4, 0.75, 1.0)), ("end", (1.0, 0.55, 0.75))):
            gz = self.gizmos.new("STAIR_GT_bezier")
            gz.end = end
            _style(gz, color)
            self.beziers.append(gz)

        self.ring = self.gizmos.new("STAIR_GT_ring")
        _style(self.ring, (1.0, 0.45, 0.2))

        self.followers = []
        for kind, color in (("end", POINT_COLORS["end"]), ("margin_start", COLORS["margin_start"])):
            gz = self.gizmos.new("STAIR_GT_path")
            gz.assign(kind)
            _style(gz, color)
            self.followers.append(gz)

        self.points = []
        for name, color in POINT_COLORS.items():
            for axis, axis_color in ((None, color), *AXES):
                gz = self.gizmos.new("STAIR_GT_point")
                gz.assign(name, axis)
                _style(gz, axis_color)
                self.points.append(gz)

    def draw_prepare(self, context):
        obj = context.active_object
        stair = obj.stair
        matrix = obj.matrix_world
        rotation = matrix.to_quaternion()

        shown = layout.handles(stair)
        for name, gz in self.handles.items():
            gz.hide = name not in shown
            if gz.hide:
                continue
            origin, direction = shown[name]
            position, aim = matrix @ origin, rotation
            if name in COUNTS:
                # Keep the knob clear of the arrow on top of the column.
                column = "column_top" in shown
                gz.raised = 2.0 if column else 1.0
                if column:
                    position = matrix @ (origin + Z * max(stair.column_top, 0.0))
            else:
                # Arrows point along their local Z axis.
                axis = (matrix.to_3x3() @ direction).normalized()
                aim = Z.rotation_difference(axis)
                position = position + axis * getattr(stair, "handle_" + name)
                # Seen from its tip it can not be dragged.
                gz.hide = not gz.is_modal and _faces_view(context, position, axis)
            gz.matrix_basis = Matrix.Translation(position) @ aim.to_matrix().to_4x4()

        curved = stair.shape == sweep.CURVED
        for gz in self.beziers:
            gz.hide = not (curved and stair.bezier)
            if not gz.hide:
                gz.matrix_basis = Matrix.Translation(matrix @ layout.points(stair)[gz.end])

        self.ring.hide = stair.shape != sweep.CIRCULAR
        self.ring.matrix_basis = Matrix.Translation(matrix.translation)

        for gz in self.angles:
            gz.hide = not curved or stair.bezier
            if not gz.hide:
                _place_angle(gz, stair, matrix, rotation)

        for gz in self.followers:
            gz.hide = not _place_follower(gz, stair, matrix)

        points = layout.points(stair)
        for gz in self.points:
            # A circular stair only has a ball at the start; its end follows the course.
            gz.hide = gz.point not in points or (
                stair.shape == sweep.CIRCULAR and (gz.axis is not None or gz.point == "end"))
            if gz.hide:
                continue
            position = matrix @ points[gz.point]
            gz.matrix_basis = Matrix.Translation(position)
            if gz.axis is not None:
                # An arrow seen from its tip would cover the ball.
                gz.hide = not gz.is_modal and _faces_view(context, position, gz.axis)
                aim = Z.rotation_difference(gz.axis)
                gz.matrix_basis = gz.matrix_basis @ aim.to_matrix().to_4x4()


def register():
    bpy.utils.register_class(STAIR_GGT_handles)


def unregister():
    bpy.utils.unregister_class(STAIR_GGT_handles)
