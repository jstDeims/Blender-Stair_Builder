import bpy
from bpy.app.translations import pgettext_iface as iface_

from ..models import corner, geometry, layout as places, paths, rules
from ..operators.stair import (
    STAIR_MT_presets, STAIR_OT_add, STAIR_OT_mirror_margins, STAIR_OT_reset, STAIR_OT_to_mesh,
    STAIR_OT_toggle_railing)
from ..translations import CONTEXT

def _stair(context):
    obj = context.active_object
    return obj.stair if obj is not None and obj.stair.is_stair else None


def _fields(layout, context, split=True):
    """A column for settings, shut off where they can not be changed."""
    column = layout.column()
    column.enabled = context.mode == 'OBJECT' and context.active_object.library is None
    column.use_property_split = split
    column.use_property_decorate = False
    return column


def _distance(context, value):
    units = context.scene.unit_settings
    if units.system == 'NONE':
        return "%.3f" % value
    return bpy.utils.units.to_string(units.system, 'LENGTH', value * units.scale_length, precision=4)


def _draw_summary(layout, context, stair):
    box = layout.box()
    tread, riser, total = rules.measures(stair)
    for label, value in (("Tread", tread), ("Riser", riser), ("Total height", total)):
        box.label(text="%s: %s" % (iface_(label), _distance(context, value)), translate=False)


def _draw_railing(column, stair, window_manager):
    if places.is_round(stair):
        column.label(text="A full turn has no railings", icon='INFO')
    else:
        column.operator(STAIR_OT_toggle_railing.bl_idname,
                        text="Remove Railing" if stair.use_railing else "Add Railing",
                        icon='REMOVE' if stair.use_railing else 'ADD')
    if not places.railing_on(stair):
        return
    column.row().prop(window_manager, "stair_handles", expand=True)
    column.prop(stair, "rail_left")
    column.prop(stair, "rail_right")

    column.separator()
    column.prop(stair, "rail_base_type")
    column.prop(stair, "rail_base_under")
    column.prop(stair, "rail_base_width")
    column.prop(stair, "rail_base_offset")
    depth = column.column()
    depth.enabled = stair.rail_base_under != geometry.SOLID
    depth.prop(stair, "rail_base_depth")
    column.prop(stair, "rail_base_rise")

    column.separator()
    column.prop(stair, "rail_posts")
    column.prop(stair, "rail_post_thickness")
    column.prop(stair, "rail_count")
    column.prop(stair, "rail_thickness")
    column.prop(stair, "rail_height")
    column.prop(stair, "rail_custom")
    if stair.rail_custom:
        for number in range(1, stair.rail_count + 1):
            column.prop(stair, "rail_height_%d" % number)
    column.prop(stair, "rail_extend_start")
    column.prop(stair, "rail_extend_end")
    if stair.shape in (paths.CURVED, paths.CIRCULAR):
        column.prop(stair, "rail_segments")
    column.prop(stair, "rail_sides")


class STAIR_PT_panel(bpy.types.Panel):
    bl_idname = "STAIR_PT_panel"
    bl_label = "Stair"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Stairs"

    def draw(self, context):
        layout = self.layout
        layout.operator(STAIR_OT_add.bl_idname, text="Add Stair", icon='ADD')

        stair = _stair(context)
        if stair is None:
            return
        # Up here it does not move when the panel gets shorter: the second click of
        # a double click would go through to the scene and add an undo step.
        row = layout.row(align=True)
        row.operator(STAIR_OT_reset.bl_idname, icon='LOOP_BACK')
        row.menu(STAIR_MT_presets.bl_idname, icon='PRESET')

        column = _fields(layout, context, split=False)
        grid = column.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for item in stair.bl_rna.properties["shape"].enum_items:
            grid.prop_enum(stair, "shape", item.identifier, text=iface_(item.name, CONTEXT))
        _draw_summary(layout, context, stair)
        for message in rules.warnings(stair):
            layout.label(text=iface_(message, CONTEXT), translate=False, icon='ERROR')


class _Section:
    """A part of the settings under the main panel."""
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Stairs"
    bl_parent_id = "STAIR_PT_panel"

    @classmethod
    def poll(cls, context):
        return _stair(context) is not None


class STAIR_PT_dimensions(_Section, bpy.types.Panel):
    bl_idname = "STAIR_PT_dimensions"
    bl_label = "Dimensions"

    def draw(self, context):
        stair = _stair(context)
        column = _fields(self.layout, context)
        circular = stair.shape == paths.CIRCULAR
        cornered = stair.shape == paths.CORNER

        if circular:
            column.prop(stair, "inner_radius")
            column.prop(stair, "turns")
            column.prop(stair, "pitch")
            column.prop(stair, "start_angle")
            column.prop(stair, "reverse")
        elif cornered:
            column.prop(stair, "corner_angle")
            column.prop(stair, "corner_full", toggle=True)
            column.prop(stair, "corner_segments")
            column.prop(stair, "corner_invert", toggle=True)
            column.prop(stair, "length")
            if stair.corner_angle < corner.HALF_TURN - 1e-6:
                column.prop(stair, "corner_extend_a")
                column.prop(stair, "corner_extend_b")
        else:
            column.prop(stair, "length")
        if stair.shape == paths.CURVED:
            column.prop(stair, "bezier")
            if stair.bezier:
                column.prop(stair, "start_handle")
                column.prop(stair, "end_handle")
            else:
                column.prop(stair, "curvature")
                column.prop(stair, "start_bend")
                column.prop(stair, "end_bend")
        column.prop(stair, "height")
        if cornered:
            column.prop(stair, "width", text="Center Size")
        else:
            column.prop(stair, "width")
        column.prop(stair, "offset")
        column.prop(stair, "steps")
        if stair.shape in (paths.CURVED, paths.CIRCULAR):
            column.prop(stair, "smoothness")


class STAIR_PT_base(_Section, bpy.types.Panel):
    bl_idname = "STAIR_PT_base"
    bl_label = "Base and Margins"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        stair = _stair(context)
        column = _fields(self.layout, context)
        circular = stair.shape == paths.CIRCULAR
        column.prop(stair, "curved_base" if circular else "base_type", expand=True)
        if places.effective_base(stair) == geometry.SLAB:
            column.prop(stair, "margin_start")
            column.prop(stair, "end_wall")
            column.operator(STAIR_OT_mirror_margins.bl_idname)
            column.prop(stair, "start_drop")


class STAIR_PT_column(_Section, bpy.types.Panel):
    bl_idname = "STAIR_PT_column"
    bl_label = "Center Column"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        stair = _stair(context)
        return stair is not None and stair.shape == paths.CIRCULAR

    def draw(self, context):
        stair = _stair(context)
        column = _fields(self.layout, context)
        column.prop(stair, "use_column")
        if stair.use_column:
            column.prop(stair, "column_auto")
            radius = column.column()
            radius.enabled = not stair.column_auto
            radius.prop(stair, "column_radius")
            column.prop(stair, "column_segments")
            column.prop(stair, "column_top")
            column.prop(stair, "column_bottom")


class STAIR_PT_railing(_Section, bpy.types.Panel):
    bl_idname = "STAIR_PT_railing"
    bl_label = "Railing"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        _draw_railing(_fields(self.layout, context), _stair(context), context.window_manager)


class STAIR_PT_mesh(_Section, bpy.types.Panel):
    bl_idname = "STAIR_PT_mesh"
    bl_label = "Mesh"

    def draw(self, context):
        self.layout.label(text="Changing a value discards mesh edits", icon='INFO')
        self.layout.operator(STAIR_OT_to_mesh.bl_idname, icon='MESH_DATA')


def draw_menu(self, context):
    self.layout.operator(STAIR_OT_add.bl_idname, text="Stair", icon='MOD_ARRAY')


# Parents before the panels under them.
panels = (STAIR_PT_panel, STAIR_PT_dimensions, STAIR_PT_base, STAIR_PT_column, STAIR_PT_railing,
          STAIR_PT_mesh)


def register():
    for panel in panels:
        bpy.utils.register_class(panel)
    bpy.types.VIEW3D_MT_mesh_add.append(draw_menu)


def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(draw_menu)
    for panel in reversed(panels):
        bpy.utils.unregister_class(panel)
