"""Viewport handles. The group is registered after the gizmos it creates."""
from . import angle, arrow, bezier, circle, group, path, point, ring, step

MODULES = (step, point, arrow, circle, path, angle, bezier, ring, group)


def register():
    for module in MODULES:
        module.register()


def unregister():
    for module in reversed(MODULES):
        module.unregister()
