import bpy
from bpy.app.translations import pgettext_iface as iface_

from . import geometry, layout as places, sweep
from .operators import STAIR_OT_add, STAIR_OT_reset, STAIR_OT_to_mesh
from .properties import CONTEXT


class STAIR_PT_panel(bpy.types.Panel):
    bl_idname = "STAIR_PT_panel"
    bl_label = "Stair"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Stairs"

    def draw(self, context):
        layout = self.layout
        layout.operator(STAIR_OT_add.bl_idname, text="Add Stair", icon='ADD')

        obj = context.active_object
        if obj is None or not obj.stair.is_stair:
            return
        stair = obj.stair
        # Up here it does not move when the panel gets shorter: the second click of
        # a double click would go through to the scene and add an undo step.
        layout.operator(STAIR_OT_reset.bl_idname, icon='LOOP_BACK')

        column = layout.column()
        column.enabled = context.mode == 'OBJECT'
        column.use_property_split = True
        column.use_property_decorate = False
        column.prop(stair, "shape")
        flat = stair.shape == sweep.STRAIGHT
        circular = stair.shape == sweep.CIRCULAR
        column.prop(stair, "curved_base" if circular else "base_type")

        if circular:
            column.prop(stair, "inner_radius")
            column.prop(stair, "turns")
            column.prop(stair, "pitch")
            column.prop(stair, "start_angle")
            column.prop(stair, "reverse")
        else:
            column.prop(stair, "length")
        if stair.shape == sweep.CURVED:
            column.prop(stair, "bezier")
            if stair.bezier:
                column.prop(stair, "start_handle")
                column.prop(stair, "end_handle")
            else:
                column.prop(stair, "curvature")
                column.prop(stair, "start_bend")
                column.prop(stair, "end_bend")
        column.prop(stair, "height")
        column.prop(stair, "width")
        column.prop(stair, "offset")
        column.prop(stair, "steps")
        if not flat:
            column.prop(stair, "smoothness")
        if places.effective_base(stair) == geometry.SLAB:
            column.prop(stair, "margin_start")
            column.prop(stair, "end_wall")
        if circular:
            column.prop(stair, "use_column")
            if stair.use_column:
                column.prop(stair, "column_auto")
                radius = column.column()
                radius.enabled = not stair.column_auto
                radius.prop(stair, "column_radius")
                column.prop(stair, "column_segments")
                column.prop(stair, "column_top")
                column.prop(stair, "column_bottom")

        units = context.scene.unit_settings

        def distance(value):
            if units.system == 'NONE':
                return "%.3f" % value
            return bpy.utils.units.to_string(
                units.system, 'LENGTH', value * units.scale_length, precision=4)

        box = layout.box()
        box.label(text="%s: %s" % (iface_("Tread"), distance(places.path(stair).length / stair.steps)),
                  translate=False)
        box.label(text="%s: %s" % (iface_("Riser"), distance(stair.height / stair.steps)),
                  translate=False)
        total = places.total_height(stair)
        box.label(text="%s: %s" % (iface_("Total height"), distance(total)), translate=False)

        rise = stair.height / stair.steps
        if circular and stair.turns > 1.0 and stair.pitch < places.lift(stair) + rise:
            layout.label(text=iface_("Turns touch each other", CONTEXT),
                         translate=False, icon='ERROR')
        if stair.shape == sweep.CURVED and getattr(places.path(stair), "share", 1.0) < 0.999:
            layout.label(text=iface_("Direction limited by the width", CONTEXT),
                         translate=False, icon='ERROR')
        if stair.shape == sweep.CURVED and stair.bezier \
                and places.path(stair).crosses(stair.width):
            layout.label(text=iface_("The curve crosses itself", CONTEXT),
                         translate=False, icon='ERROR')
        layout.label(text="Changing a value discards mesh edits", icon='INFO')
        layout.operator(STAIR_OT_to_mesh.bl_idname, icon='MESH_DATA')


def draw_menu(self, context):
    self.layout.operator(STAIR_OT_add.bl_idname, text="Stair", icon='MOD_ARRAY')


def register():
    bpy.utils.register_class(STAIR_PT_panel)
    bpy.types.VIEW3D_MT_mesh_add.append(draw_menu)


def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(draw_menu)
    bpy.utils.unregister_class(STAIR_PT_panel)
