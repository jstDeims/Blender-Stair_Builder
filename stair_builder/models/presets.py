"""Ready-made stairs: the values each one sets. Pure Python.

Applying one first brings every setting back to what a new stair has, so the result
does not depend on what the stair was before. Places and sizes are in meters.
"""
import math

from .corner import MAX_ANGLE

# key -> (label, description, values); the order of the values is the order they are set in
PRESETS = {
    "INTERIOR": (
        "Interior", "Straight stair between floors, with railings on both sides",
        {"shape": "STRAIGHT", "length": 3.9, "width": 0.9, "height": 2.7, "steps": 15,
         "use_railing": True, "rail_posts": 6}),
    "EXTERIOR": (
        "Exterior", "Wide, low steps on a solid base, without railings",
        {"shape": "STRAIGHT", "length": 2.48, "width": 1.5, "height": 1.2, "steps": 8,
         "base_type": "SOLID"}),
    "SPIRAL": (
        "Spiral", "One turn around a center column, with a railing on the outside",
        {"shape": "CIRCULAR", "inner_radius": 0.15, "width": 0.8, "sweep": math.tau, "height": 2.66,
         "steps": 14, "use_column": True, "column_auto": True, "use_railing": True,
         "rail_right": False}),
    "CURVED": (
        "Curved", "Gentle arc with railings on both sides",
        {"shape": "CURVED", "length": 4.0, "width": 1.1, "curvature": 1.0, "height": 2.4, "steps": 15,
         "use_railing": True, "rail_posts": 8}),
    "CORNER": (
        "Corner", "Steps around a corner, 90 degrees",
        {"shape": "CORNER", "corner_angle": math.pi / 2.0, "corner_segments": 2, "length": 1.4,
         "width": 0.5, "height": 0.85, "steps": 5}),
    "ROUND": (
        "Round Platform", "Steps all the way round a center, without railings",
        {"shape": "CORNER", "corner_angle": MAX_ANGLE, "corner_segments": 12, "length": 1.2,
         "width": 0.8, "height": 0.6, "steps": 4}),
}
ORDER = tuple(PRESETS)


def label(key):
    return PRESETS[key][0]


def description(key):
    return PRESETS[key][1]


def values(key):
    return dict(PRESETS[key][2])
