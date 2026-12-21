"""Stored settings of the railings, mixed into StairProperties."""
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty

from ..translations import CONTEXT
from . import derived, geometry, railing
from .mesh import on_change


def _bool(name, description, default=False, update=on_change):
    return BoolProperty(name=name, translation_context=CONTEXT, description=description,
                        default=default, update=update)


def _size(name, description, default, **limits):
    return FloatProperty(name=name, translation_context=CONTEXT, description=description,
                         default=default, unit='LENGTH', update=on_change, **limits)


def _count(name, description, default, minimum, maximum):
    return IntProperty(name=name, translation_context=CONTEXT, description=description,
                       default=default, min=minimum, max=maximum, update=on_change)


def _limit_post(self, context):
    # The base is as thick as the thickest post can be.
    if self.rail_post_thickness > self.rail_base_width:
        self.rail_post_thickness = self.rail_base_width
    else:
        on_change(self, context)


def _rail(number):
    return _size("Rail %d" % number, "Height of this rail above the base", 0.9, min=0.0, soft_max=3.0)


class RailingSettings:
    use_railing: _bool("Railing", "Add railings on the sides")
    rail_left: _bool("Left Side", "Railing on the left, going up", True)
    rail_right: _bool("Right Side", "Railing on the right, going up", True)
    rail_base_type: EnumProperty(
        name="Railing Base", translation_context=CONTEXT, description="Shape of the top of the base",
        items=((railing.RAMP, "Ramp", "Base with a sloped top"),
               (railing.STEPS, "Steps", "Base that follows the steps")),
        default=railing.RAMP, update=on_change)
    rail_base_under: EnumProperty(
        name="Base Underside", translation_context=CONTEXT, description="Shape below the railing base",
        items=((geometry.SLAB, "Sloped Slab", "Smooth ramp below the steps"),
               (geometry.INVERTED, "Inverted Steps", "Inverted copy of the steps below"),
               (geometry.SOLID, "Solid Base", "Raised stair filled down to the ground")),
        default=geometry.SLAB, update=on_change)
    rail_base_width: _size("Base Thickness", "Thickness of the railing base", 0.1, min=0.01, soft_max=1.0)
    rail_base_offset: _size("Base Offset", "Raises the base above the steps, or lowers it below", 0.1,
                            soft_min=-1.0, soft_max=2.0)
    rail_base_rise: _size("Top Offset", "Raises or lowers the top of the base and what stands on it, "
                          "keeping the start in place", 0.0, soft_min=-1.0, soft_max=2.0)
    rail_extend_start: _size("Start Extension", "How far the rails reach before the first post", 0.0,
                             min=0.0, soft_max=2.0)
    rail_extend_end: _size("End Extension", "How far the rails reach beyond the last post", 0.0,
                           min=0.0, soft_max=2.0)
    rail_base_depth: _size("Base Depth", "How far the base reaches below the steps", 0.2, min=0.01,
                           soft_max=2.0)
    rail_post_thickness: FloatProperty(
        name="Post Thickness", translation_context=CONTEXT,
        description="Thickness of the vertical posts, up to that of the base",
        default=0.05, min=0.005, soft_max=0.5, unit='LENGTH', update=_limit_post)
    rail_thickness: _size("Rail Thickness", "Thickness of the horizontal rails", 0.05, min=0.005,
                          soft_max=0.5)
    rail_height: _size("Railing Height", "Height of the top rail above the base", 0.9, min=0.05,
                       soft_max=3.0)
    rail_count: _count("Rails", "Number of horizontal rails", 2, 0, railing.MAX_RAILS)
    rail_posts: _count("Posts", "Number of vertical posts on each side", 5, 0, 200)
    rail_segments: _count("Segments", "Divisions of the railing along the whole stair", 24, 1, 200)
    rail_sides: _count("Section Vertices", "4 makes square bars, more makes them round", 4, 3, 64)
    rail_custom: _bool("Custom Heights", "Set the height of each rail", update=derived.set_rail_custom)
    rail_custom_ready: BoolProperty(options={'HIDDEN'})
    rail_height_1: _rail(1)
    rail_height_2: _rail(2)
    rail_height_3: _rail(3)
    rail_height_4: _rail(4)
    rail_height_5: _rail(5)
    rail_height_6: _rail(6)
    rail_height_7: _rail(7)
    rail_height_8: _rail(8)
