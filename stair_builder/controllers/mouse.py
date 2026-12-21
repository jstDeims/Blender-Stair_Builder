"""From the mouse to a point in the scene."""
from bpy_extras import view3d_utils
from mathutils import Vector
from mathutils.geometry import intersect_line_line, intersect_line_plane


def _ray(context, event):
    region, rv3d = context.region, context.region_data
    mouse = (event.mouse_region_x, event.mouse_region_y)
    return (view3d_utils.region_2d_to_origin_3d(region, rv3d, mouse),
            view3d_utils.region_2d_to_vector_3d(region, rv3d, mouse))


def along_axis(context, event, anchor, axis):
    """Distance from `anchor`, along `axis`, of the point closest to the mouse."""
    origin, ray = _ray(context, event)
    hit = intersect_line_line(origin, origin + ray, anchor, anchor + axis)
    return (hit[1] - anchor).dot(axis) if hit else None


def on_plane(context, event, anchor, normal=None):
    """Point under the mouse on a plane; on the plane of the view by default."""
    origin, ray = _ray(context, event)
    facing = context.region_data.view_rotation @ Vector((0.0, 0.0, 1.0))
    if normal is None or abs(ray.dot(normal)) < 0.1:
        normal = facing
    return intersect_line_plane(origin, origin + ray, anchor, normal)
