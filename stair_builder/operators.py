import bpy

from .properties import reset, set_initial


def _edits_stair(context):
    obj = context.active_object
    return context.mode == 'OBJECT' and obj is not None and obj.stair.is_stair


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


classes = (STAIR_OT_add, STAIR_OT_to_mesh, STAIR_OT_reset)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
