import math

import bpy
from mathutils import Matrix, Quaternion, Vector

from ...models import geometry, layout, paths, rules
from ...models.layout import X, Y, Z
from ...translations import CONTEXT
from .circle import GROWTH as CIRCLES
from .step import COUNTS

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
    "start_drop": (0.1, 0.5, 1.0),
    "corner_segments": (0.55, 0.45, 1.0),
    "corner_extend_a": (1.0, 0.55, 0.75),
    "corner_extend_b": (1.0, 0.55, 0.75),
    "rail_base_width": (0.95, 0.8, 0.25),
    "rail_base_offset": (0.35, 0.9, 0.5),
    "rail_base_depth": (0.65, 0.5, 0.95),
    "rail_base_rise": (0.95, 0.4, 0.55),
    "rail_extend_start": (0.8, 0.9, 0.95),
    "rail_extend_end": (0.8, 0.9, 0.95),
    "rail_post_thickness": (0.6, 0.75, 0.8),
    "rail_thickness": (0.8, 0.9, 0.95),
    "rail_height": (0.3, 0.9, 0.65),
    **{"rail_height_%d" % i: (0.3, 0.9, 0.65) for i in range(1, 9)},
    "rail_count": (0.3, 0.9, 0.65),
    "rail_posts": (0.6, 0.75, 0.8),
    "rail_segments": (0.95, 0.85, 0.5),
}
# Another handle can cover these; Blender 4.2 would give it the click.
CROWDED = ("margin_start", "curvature")
POINT_COLORS = {"start": (0.3, 0.9, 0.4), "end": (1.0, 0.95, 0.85)}
AXES = ((X, (1.0, 0.25, 0.3)), (Y, (0.5, 0.85, 0.1)), (Z, (0.2, 0.55, 1.0)))


def _style(gz, color):
    gz.use_draw_modal = True
    gz.color = color
    gz.alpha = 0.8
    gz.color_highlight = (1.0, 1.0, 1.0)
    gz.alpha_highlight = 1.0


def _eye(context):
    """The viewpoint, read once for every handle of a redraw: (position, or the direction if orthographic)."""
    rv3d = context.region_data
    if rv3d.is_perspective:
        return True, rv3d.view_matrix.inverted().translation
    return False, rv3d.view_rotation @ Z


def _faces_view(eye, position, axis):
    perspective, where = eye
    sight = position - where if perspective else where
    return sight.length > 0.0 and abs(sight.normalized().dot(axis)) > 0.97


def _place_angle(gz, stair, matrix, rotation):
    """Center a protractor on an end, zero being the way the plain arc goes."""
    half = paths.ArcPath(stair.length, stair.width, stair.curvature).angle / 2.0
    # At the start it opens backwards, away from the stair.
    heading = half + math.pi if gz.end == "start" else -half
    gz.matrix_basis = (Matrix.Translation(matrix @ layout.points(stair)[gz.end])
                       @ (rotation @ Quaternion(Z, heading)).to_matrix().to_4x4())


def _place_follower(gz, stair, matrix):
    """Put a handle that slides along the stair; False if this stair has none."""
    if gz.kind == "corner_angle":
        if stair.shape != paths.CORNER:
            return False
        radius = stair.width + stair.length
        gz.matrix_basis = Matrix.Translation(matrix @ Vector((
            radius * math.cos(stair.corner_angle), radius * math.sin(stair.corner_angle), 0.0)))
        return True
    if stair.shape in (paths.STRAIGHT, paths.CORNER):
        return False
    if gz.kind == "end":
        if stair.shape != paths.CIRCULAR:
            return False
        gz.matrix_basis = Matrix.Translation(matrix @ layout.points(stair)["end"])
        return True
    if layout.effective_base(stair) != geometry.SLAB:
        return False
    # Where the ramp begins, pointing the way the stair goes there.
    route = layout.path(stair)
    s = min(stair.margin_start, route.length)
    position = matrix @ Vector((*route.at(s, layout.margin_edge(stair)), 0.0))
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
        return context.mode == 'OBJECT' and rules.is_editable_stair(obj) and obj.select_get()

    def setup(self, context):
        self.handles = {}
        for name, color in COLORS.items():
            if name in COUNTS:
                gz = self.gizmos.new("STAIR_GT_count")
                gz.count = name
                # Where it lies over another handle, the other one gets the click.
                gz.select_bias = -1.0
            else:
                gz = self.gizmos.new("STAIR_GT_circle" if name in CIRCLES else "STAIR_GT_arrow")
                gz.name = name
                if name in CROWDED:
                    gz.select_bias = 1.0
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
        for kind, color in (("end", POINT_COLORS["end"]), ("margin_start", COLORS["margin_start"]),
                            ("corner_angle", (1.0, 0.45, 0.2))):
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
        # Everything that shapes the stair itself and is not in `handles`.
        self.stair_only = [*self.angles, *self.beziers, self.ring, *self.followers, *self.points]

    def draw_prepare(self, context):
        obj = context.active_object
        stair = obj.stair
        matrix = obj.matrix_world
        rotation = matrix.to_quaternion()

        eye = _eye(context)
        shown = layout.handles(stair)
        for name, gz in self.handles.items():
            gz.hide = name not in shown
            if gz.hide:
                continue
            origin, direction = shown[name]
            position, aim = matrix @ origin, rotation
            if name in COUNTS:
                # It points the way the row grows.
                along = matrix.to_3x3() @ direction
                gz.step = along.length
                aim = Z.rotation_difference(along.normalized())
                gz.hide = not gz.is_modal and _faces_view(eye, position, along.normalized())
            elif name in CIRCLES:
                # Across the part it goes around, whatever the view.
                along = matrix.to_3x3() @ layout.circle_axis(stair, name)
                aim = Z.rotation_difference(along.normalized())
            else:
                # Grips lie across their local Z axis.
                axis = (matrix.to_3x3() @ direction).normalized()
                aim = Z.rotation_difference(axis)
                position = position + axis * getattr(stair, "handle_" + name)
                # Seen from its tip it can not be dragged.
                gz.hide = not gz.is_modal and _faces_view(eye, position, axis)
            gz.matrix_basis = Matrix.Translation(position) @ aim.to_matrix().to_4x4()

        curved = stair.shape == paths.CURVED
        for gz in self.beziers:
            gz.hide = not (curved and stair.bezier)
            if not gz.hide:
                gz.matrix_basis = Matrix.Translation(matrix @ layout.points(stair)[gz.end])

        self.ring.hide = stair.shape != paths.CIRCULAR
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
                stair.shape == paths.CIRCULAR and (gz.axis is not None or gz.point == "end"))
            if gz.hide:
                continue
            position = matrix @ points[gz.point]
            gz.matrix_basis = Matrix.Translation(position)
            if gz.axis is not None:
                # An arrow seen from its tip would cover the ball.
                gz.hide = not gz.is_modal and _faces_view(eye, position, gz.axis)
                aim = Z.rotation_difference(gz.axis)
                gz.matrix_basis = gz.matrix_basis @ aim.to_matrix().to_4x4()

        self._thin_out(context, stair)

    def _thin_out(self, context, stair):
        """Hide the handles not asked for, and every other one during a drag."""
        wanted = context.window_manager.stair_handles if stair.use_railing else 'ALL'
        for name, gz in self.handles.items():
            if wanted != 'ALL' and name.startswith("rail_") != (wanted == 'RAILING'):
                gz.hide = True
        if wanted == 'RAILING':
            for gz in self.stair_only:
                gz.hide = True
        everything = [*self.handles.values(), *self.stair_only]
        if any(gz.is_modal for gz in everything):
            for gz in everything:
                gz.hide = not gz.is_modal


def _redraw_views(self, context):
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def register():
    # A way of looking at the scene, so it is neither saved with it nor undone.
    bpy.types.WindowManager.stair_handles = bpy.props.EnumProperty(
        name="Handles", translation_context=CONTEXT, description="Which handles to show in the viewport",
        items=(('STAIR', "Stair", "Only the handles of the stair"),
               ('RAILING', "Railing", "Only the handles of the railing"),
               ('ALL', "All", "Every handle")),
        default='ALL', update=_redraw_views)
    bpy.utils.register_class(STAIR_GGT_handles)


def unregister():
    bpy.utils.unregister_class(STAIR_GGT_handles)
    del bpy.types.WindowManager.stair_handles
