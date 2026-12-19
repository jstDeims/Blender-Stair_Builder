"""Editable flat, curved and circular stairs with viewport handles."""

from . import angle_handle, arrow_handle, drag_handles, gizmos, operators, path_handle, point_handle, properties, step_handle, translations, ui

MODULES = (translations, properties, operators, step_handle, point_handle, arrow_handle, path_handle, angle_handle,
           drag_handles, gizmos, ui)


def register():
    for module in MODULES:
        module.register()


def unregister():
    for module in reversed(MODULES):
        module.unregister()
