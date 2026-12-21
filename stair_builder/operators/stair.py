import bpy

from ..translations import CONTEXT
from ..models import geometry, layout, presets
from ..models.rules import is_editable_stair
from ..models.state import apply_preset, mirror_margins, reset, set_initial


def _edits_stair(context):
    return context.mode == 'OBJECT' and is_editable_stair(context.active_object)


class STAIR_OT_add(bpy.types.Operator):
    bl_idname = "mesh.stair_add"
    bl_label = "Stair"
    bl_description = "Add an editable stair at the 3D cursor"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT'

    def execute(self, context):
        name = bpy.app.translations.pgettext_data("Stair")
        obj = bpy.data.objects.new(name, bpy.data.meshes.new(name))
        context.collection.objects.link(obj)
        obj.location = context.scene.cursor.location
        obj.stair.is_stair = True
        obj.stair.home = obj.location
        set_initial(obj.stair)

        for other in context.selected_objects:
            other.select_set(False)
        obj.select_set(True)
        context.view_layer.objects.active = obj
        return {'FINISHED'}


class STAIR_OT_to_mesh(bpy.types.Operator):
    bl_idname = "object.stair_to_mesh"
    bl_label = "Make Regular Mesh"
    bl_description = "Remove the stair parameters and keep a regular mesh"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _edits_stair(context)

    def execute(self, context):
        context.active_object.property_unset("stair")
        return {'FINISHED'}


class STAIR_OT_reset(bpy.types.Operator):
    bl_idname = "object.stair_reset"
    bl_label = "Reset Stair"
    bl_description = "Leave the stair as it was created: shape, measurements, position and rotation"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _edits_stair(context)

    def execute(self, context):
        if not reset(context.active_object.stair):
            # No undo step: a double click would need undoing twice.
            return {'CANCELLED'}
        return {'FINISHED'}


class STAIR_OT_mirror_margins(bpy.types.Operator):
    bl_idname = "object.stair_mirror_margins"
    bl_label = "Symmetric Margins"
    bl_description = "Give the end wall the same size as the start margin, never less than the offset"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return (_edits_stair(context)
                and layout.effective_base(context.active_object.stair) == geometry.SLAB)

    def execute(self, context):
        if not mirror_margins(context.active_object.stair):
            return {'CANCELLED'}
        return {'FINISHED'}


class STAIR_OT_toggle_railing(bpy.types.Operator):
    bl_idname = "object.stair_toggle_railing"
    bl_label = "Add Railing"
    bl_description = "Add or remove the railings of the stair"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _edits_stair(context) and (
            context.active_object.stair.use_railing or not layout.is_round(context.active_object.stair))

    def execute(self, context):
        stair = context.active_object.stair
        stair.use_railing = not stair.use_railing
        return {'FINISHED'}


class STAIR_OT_preset(bpy.types.Operator):
    bl_idname = "object.stair_preset"
    bl_label = "Stair Preset"
    bl_description = "Give the stair the values of a ready-made one"
    bl_options = {'REGISTER', 'UNDO'}

    preset: bpy.props.EnumProperty(
        name="Preset", translation_context=CONTEXT,
        items=tuple((key, presets.label(key), presets.description(key)) for key in presets.ORDER))

    @classmethod
    def poll(cls, context):
        return _edits_stair(context)

    @classmethod
    def description(cls, context, properties):
        return bpy.app.translations.pgettext_tip(presets.description(properties.preset))

    def execute(self, context):
        apply_preset(context.active_object.stair, self.preset)
        return {'FINISHED'}


class STAIR_MT_presets(bpy.types.Menu):
    bl_idname = "STAIR_MT_presets"
    bl_label = "Presets"

    def draw(self, context):
        for key in presets.ORDER:
            self.layout.operator(STAIR_OT_preset.bl_idname, text=presets.label(key)).preset = key


classes = (STAIR_OT_add, STAIR_OT_to_mesh, STAIR_OT_reset, STAIR_OT_mirror_margins,
           STAIR_OT_toggle_railing, STAIR_OT_preset, STAIR_MT_presets)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
