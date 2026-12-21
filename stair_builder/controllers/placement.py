"""Move the start or the end of a stair and work out its measurements."""
import math

from mathutils import Matrix, Quaternion, Vector

from ..models import layout, paths
from ..models.geometry import MIN_HEIGHT, MIN_LENGTH
from ..models.mesh import batch

SAVED = ("length", "height", "curvature", "inner_radius", "start_angle", "sweep", "steps")


def _set_rotation(obj, rotation):
    if obj.rotation_mode == 'QUATERNION':
        obj.rotation_quaternion = rotation
    elif obj.rotation_mode == 'AXIS_ANGLE':
        axis, angle = rotation.to_axis_angle()
        obj.rotation_axis_angle = (angle, *axis)
    else:
        obj.rotation_euler = rotation.to_euler(obj.rotation_mode, obj.rotation_euler)


class Drag:
    """One drag of a point. Every move starts from the state at the beginning."""

    def __init__(self, obj):
        self.obj = obj
        stair = obj.stair
        self.saved = {name: getattr(stair, name) for name in SAVED}
        self.handles = {name: tuple(getattr(stair, name)) for name in ("start_handle", "end_handle")}
        self.world = obj.matrix_world.copy()
        self.to_parent = obj.matrix_basis @ self.world.inverted_safe()
        self.location, self.rotation, self.scale = obj.matrix_basis.decompose()
        self.rotation_values = (
            obj.rotation_euler.copy(), obj.rotation_quaternion.copy(),
            tuple(obj.rotation_axis_angle))
        # Not limited, so that dragging past a limit and back does not jump.
        self.sweep = stair.sweep
        self.points = {name: self.world @ point
                       for name, point in layout.points(stair).items()}

    def move(self, name, target):
        """Take the point `name` to `target`, in world space."""
        if self.obj.stair.shape == paths.CIRCULAR:
            self._move_circular(name, self.world.inverted_safe() @ target)
        else:
            self._move_curved(name, target)

    def _move_curved(self, name, target):
        obj, stair = self.obj, self.obj.stair
        ends = dict(self.points)
        ends[name] = target
        start = self.to_parent @ ends["start"]
        end = self.to_parent @ ends["end"]
        scale = [s or 1.0 for s in self.scale]

        span = self.rotation.inverted() @ (end - start)
        flat = Vector((span.x, span.y)) * (1.0 if scale[0] > 0 else -1.0)
        turn = math.atan2(flat.y, flat.x) if flat.length > 1e-6 else 0.0
        length = max(flat.length / abs(scale[0]), MIN_LENGTH)
        base = layout.lift(stair)
        height = max(span.z / scale[2] - base, MIN_HEIGHT)

        rotation = self.rotation @ Quaternion((0.0, 0.0, 1.0), turn)
        if name == "start":
            # With a limit reached, the end still has to stay where it was.
            reach = Vector((length * scale[0], 0.0, (height + base) * scale[2]))
            start = end - rotation @ reach
        obj.location = start
        _set_rotation(obj, rotation)
        with batch(stair):
            stair.length = length
            stair.height = height
            # Same arc, at another size.
            stair.curvature = self.saved["curvature"] * length / self.saved["length"]
            # As in a Bezier curve, the handles keep pointing where they did.
            for name, (x, y) in self.handles.items():
                flat = Vector((x * scale[0], y * scale[1]))
                flat.rotate(Matrix.Rotation(-turn, 2))
                setattr(stair, name, (flat.x / scale[0], flat.y / scale[1]))

    def _move_circular(self, name, point):
        """Only the start: it goes around the center while the end stays."""
        stair = self.obj.stair
        sign = -1.0 if stair.reverse else 1.0
        end = self.saved["start_angle"] + sign * self.saved["sweep"]
        if math.hypot(point.x, point.y) > 1e-6:
            # Closest angle to the last one, so that going around adds turns.
            wanted = sign * (end - math.atan2(point.y, point.x))
            self.sweep += math.remainder(wanted - self.sweep, 2.0 * math.pi)
        limited = min(max(self.sweep, paths.MIN_SWEEP), paths.MAX_TURNS * 2.0 * math.pi)
        with batch(stair):
            stair.sweep = limited
            stair.start_angle = math.remainder(end - sign * limited, 2.0 * math.pi)

    def cancel(self):
        obj = self.obj
        obj.location = self.location
        obj.rotation_euler, obj.rotation_quaternion, obj.rotation_axis_angle = \
            self.rotation_values
        with batch(obj.stair):
            for name, value in (*self.saved.items(), *self.handles.items()):
                setattr(obj.stair, name, value)
