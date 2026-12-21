"""Editable flat, curved and circular stairs with viewport handles."""

from . import translations
from .controllers import events
from .models import properties
from .operators import stair
from .ui import gizmos, panel

MODULES = (translations, properties, events, stair, gizmos, panel)


def register():
    for module in MODULES:
        module.register()


def unregister():
    for module in reversed(MODULES):
        module.unregister()
