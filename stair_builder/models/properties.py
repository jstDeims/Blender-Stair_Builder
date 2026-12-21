"""Settings stored on each stair object."""
import bpy
from bpy.props import (BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty,
                       IntProperty, PointerProperty)

from ..translations import CONTEXT
from . import corner, derived, geometry, paths, sweep
from .geometry import FULL_TURN, MAX_STEPS, MIN_HEIGHT, MIN_LENGTH
from .mesh import on_change
from .railing_settings import RailingSettings


class StairProperties(RailingSettings, bpy.types.PropertyGroup):
    is_stair: BoolProperty(options={'HIDDEN'})
    # Where it was created. Stairs from before 1.10.1 go to the origin of the scene.
    home: FloatVectorProperty(size=3, options={'HIDDEN'})

    shape: EnumProperty(
        name="Shape", translation_context=CONTEXT, description="Path followed by the stair",
        items=(
            (paths.STRAIGHT, "Flat", "Straight stair"),
            (paths.CURVED, "Curved", "Arc between a start and an end point"),
            (paths.CIRCULAR, "Circular", "Spiral around a center"),
            (paths.CORNER, "Concentric", "Steps in rings around a center: a corner, or all the way round"),
        ),
        default=paths.STRAIGHT, update=on_change)
    curvature: FloatProperty(
        name="Curvature", translation_context=CONTEXT,
        description="How far the middle moves to the side. Negative curves the other way",
        default=0.8, soft_min=-10.0, soft_max=10.0, unit='LENGTH', update=on_change)
    start_bend: FloatProperty(
        name="Start Direction", translation_context=CONTEXT,
        description="Turns the direction the stair leaves its start",
        default=0.0, min=-paths.MAX_BEND, max=paths.MAX_BEND, unit='ROTATION', update=on_change)
    end_bend: FloatProperty(
        name="End Direction", translation_context=CONTEXT,
        description="Turns the direction the stair arrives at its end",
        default=0.0, min=-paths.MAX_BEND, max=paths.MAX_BEND, unit='ROTATION', update=on_change)
    bezier: BoolProperty(
        name="Bezier Mode", translation_context=CONTEXT,
        description="Shape the curve with a handle at each end", default=False, update=derived.set_bezier)
    bezier_ready: BoolProperty(options={'HIDDEN'})
    start_handle: FloatVectorProperty(
        name="Start Handle", translation_context=CONTEXT,
        description="From the start point to its control point",
        size=2, default=(1.0, 0.0), subtype='XYZ', unit='LENGTH', update=on_change)
    end_handle: FloatVectorProperty(
        name="End Handle", translation_context=CONTEXT,
        description="From the end point to its control point",
        size=2, default=(-1.0, 0.0), subtype='XYZ', unit='LENGTH', update=on_change)
    inner_radius: FloatProperty(
        name="Center Distance", translation_context=CONTEXT,
        description="Distance from the center to the inner edge of the steps",
        default=0.5, min=0.0, unit='LENGTH', update=on_change)
    start_angle: FloatProperty(
        name="Start Angle", translation_context=CONTEXT,
        description="Where the stair starts around the center",
        default=0.0, unit='ROTATION', update=on_change)
    sweep: FloatProperty(
        default=FULL_TURN, min=paths.MIN_SWEEP, max=paths.MAX_TURNS * FULL_TURN,
        options={'HIDDEN'}, update=on_change)
    turns: FloatProperty(
        name="Turns", translation_context=CONTEXT,
        description="Number of turns, keeping the distance between them",
        min=0.03, max=paths.MAX_TURNS, options={'SKIP_SAVE'}, get=derived.get_turns, set=derived.set_turns)
    pitch: FloatProperty(
        name="Turn Distance", translation_context=CONTEXT,
        description="Height between one turn and the next",
        min=0.01, soft_max=10.0, unit='LENGTH', options={'SKIP_SAVE'},
        get=derived.get_pitch, set=derived.set_pitch)
    reverse: BoolProperty(
        name="Reverse Direction", translation_context=CONTEXT,
        description="Go up clockwise", default=False, update=on_change)
    use_column: BoolProperty(
        name="Center Column", translation_context=CONTEXT,
        description="Add a column in the center", default=False, update=on_change)
    column_auto: BoolProperty(
        name="Fill to Stairs", translation_context=CONTEXT,
        description="Make the column reach the inner edge of the steps",
        default=False, update=on_change)
    column_radius: FloatProperty(
        name="Column Radius", translation_context=CONTEXT,
        description="Radius of the column. It can go through the stair",
        default=0.25, min=0.01, unit='LENGTH', update=on_change)
    column_segments: IntProperty(
        name="Column Vertices", translation_context=CONTEXT,
        description="Vertices around the column",
        default=sweep.COLUMN_SEGMENTS, min=3, max=256, update=on_change)
    column_top: FloatProperty(
        name="Column Top", translation_context=CONTEXT,
        description="How far the column rises above the stair. Negative ends it lower",
        default=0.0, soft_min=-5.0, soft_max=10.0, unit='LENGTH', update=on_change)
    column_bottom: FloatProperty(
        name="Column Bottom", translation_context=CONTEXT,
        description="How far the column goes below the stair. Negative starts it higher",
        default=0.0, soft_min=-5.0, soft_max=10.0, unit='LENGTH', update=on_change)
    smoothness: IntProperty(
        name="Smoothness", translation_context=CONTEXT,
        description="Sections of each step. 1 makes straight edges",
        default=4, min=1, max=16, update=on_change)

    length: FloatProperty(
        name="Length", description="Total horizontal run of the stair",
        default=3.0, min=MIN_LENGTH, soft_max=20.0, unit='LENGTH', update=on_change)
    height: FloatProperty(
        name="Height", description="Total rise of the steps",
        default=2.0, min=MIN_HEIGHT, soft_max=10.0, unit='LENGTH', update=on_change)
    width: FloatProperty(
        name="Width", description="Total width of the stair",
        default=1.0, min=0.05, soft_max=10.0, unit='LENGTH', update=on_change)
    offset: FloatProperty(
        name="Offset", translation_context=CONTEXT, description="Thickness of the base, or distance to the ground",
        default=0.2, min=0.0, soft_max=3.0, unit='LENGTH', update=on_change)
    margin_start: FloatProperty(
        name="Start Margin", description="Horizontal flat base before the ramp starts",
        default=0.0, min=0.0, soft_max=10.0, unit='LENGTH', update=on_change)
    # Stored relative to the offset so raising the stair keeps its shape.
    margin_end: FloatProperty(default=0.0, options={'HIDDEN'}, update=on_change)
    # What the user edits: height of the wall, measured from the top of the stair.
    end_wall: FloatProperty(
        name="End Margin", description="Vertical wall below the top of the far end",
        min=0.0, soft_max=10.0, unit='LENGTH', options={'SKIP_SAVE'},
        get=derived.get_end_wall, set=derived.set_end_wall)
    steps: IntProperty(
        name="Steps", translation_context=CONTEXT, description="Number of steps",
        default=10, min=1, max=MAX_STEPS, update=on_change)
    base_type: EnumProperty(
        name="Base Type", description="Shape below the steps",
        items=(
            (geometry.SLAB, "Sloped Slab", "Smooth ramp below the steps"),
            (geometry.INVERTED, "Inverted Steps", "Inverted copy of the steps below"),
            (geometry.SOLID, "Solid Base", "Raised stair filled down to the ground"),
        ),
        default=geometry.SLAB, update=on_change)

    curved_base: EnumProperty(
        name="Base Type", description="Shape below the steps",
        items=(
            (geometry.SLAB, "Sloped Slab", "Smooth ramp below the steps"),
            (geometry.INVERTED, "Inverted Steps", "Inverted copy of the steps below"),
        ),
        options={'SKIP_SAVE'}, get=derived.get_curved_base, set=derived.set_curved_base)

    corner_angle: FloatProperty(
        name="Angle", translation_context=CONTEXT,
        description="Space the stair covers around the center. All the way round it has no railings",
        default=1.5707964, min=corner.MIN_ANGLE, max=corner.MAX_ANGLE, unit='ROTATION',
        update=derived.set_corner_angle)
    corner_full: BoolProperty(
        name="Full Turn", translation_context=CONTEXT,
        description="Go all the way round, 360 degrees, without railings. Turn it off to go back",
        options={'SKIP_SAVE'}, get=derived.get_corner_full, set=derived.set_corner_full)
    # What to go back to when it opens again.
    corner_before: FloatProperty(options={'HIDDEN'})
    corner_railed: BoolProperty(options={'HIDDEN'})
    corner_closed: BoolProperty(options={'HIDDEN'})
    corner_segments: IntProperty(
        name="Subdivisions", translation_context=CONTEXT,
        description="Faces of the corner: more make it rounder",
        default=1, min=1, max=corner.MAX_SEGMENTS, update=on_change)
    corner_invert: BoolProperty(
        name="Invert Corner", translation_context=CONTEXT,
        description="Climb from the corner towards the walls", default=False, update=on_change)
    corner_extend_a: FloatProperty(
        name="Extend Side A", translation_context=CONTEXT, description="Straight stretch of the first side",
        default=0.0, min=0.0, soft_max=10.0, unit='LENGTH', update=on_change)
    corner_extend_b: FloatProperty(
        name="Extend Side B", translation_context=CONTEXT, description="Straight stretch of the second side",
        default=0.0, min=0.0, soft_max=10.0, unit='LENGTH', update=on_change)
    start_drop: FloatProperty(
        name="Start Depth", translation_context=CONTEXT,
        description="How far the start face goes below the ground",
        default=0.0, min=0.0, soft_max=5.0, unit='LENGTH', update=on_change)

    handle_length: derived.handle("length")
    handle_height: derived.handle("height")
    handle_width: derived.handle("width")
    handle_offset: derived.handle("offset")
    handle_curvature: derived.handle("curvature")
    handle_inner_radius: derived.handle("inner_radius")
    handle_column_top: derived.handle("column_top")
    handle_column_bottom: derived.handle("column_bottom")
    handle_margin_start: derived.handle("margin_start")
    handle_margin_end: derived.handle("end_wall", "margin_end")
    handle_start_drop: derived.handle("start_drop")
    handle_rail_base_rise: derived.handle("rail_base_rise")
    handle_rail_extend_start: derived.handle("rail_extend_start")
    handle_rail_extend_end: derived.handle("rail_extend_end")
    handle_corner_extend_a: derived.handle("corner_extend_a")
    handle_corner_extend_b: derived.handle("corner_extend_b")
    handle_rail_base_width: derived.handle("rail_base_width")
    handle_rail_base_offset: derived.handle("rail_base_offset")
    handle_rail_base_depth: derived.handle("rail_base_depth")
    handle_rail_post_thickness: derived.handle("rail_post_thickness")
    handle_rail_thickness: derived.handle("rail_thickness")
    handle_rail_height: derived.handle("rail_height")
    handle_rail_height_1: derived.handle("rail_height_1")
    handle_rail_height_2: derived.handle("rail_height_2")
    handle_rail_height_3: derived.handle("rail_height_3")
    handle_rail_height_4: derived.handle("rail_height_4")
    handle_rail_height_5: derived.handle("rail_height_5")
    handle_rail_height_6: derived.handle("rail_height_6")
    handle_rail_height_7: derived.handle("rail_height_7")
    handle_rail_height_8: derived.handle("rail_height_8")


def register():
    bpy.utils.register_class(StairProperties)
    bpy.types.Object.stair = PointerProperty(type=StairProperties)


def unregister():
    del bpy.types.Object.stair
    bpy.utils.unregister_class(StairProperties)
