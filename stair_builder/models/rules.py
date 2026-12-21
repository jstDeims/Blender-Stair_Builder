"""What a stair measures and what is worth warning about."""
from . import layout, paths


def is_editable_stair(obj):
    """Whether this is a stair whose settings can be changed here."""
    return obj is not None and obj.stair.is_stair and obj.library is None


def measures(stair):
    """(tread, riser, total height) in scene units."""
    return (layout.path(stair).length / stair.steps, stair.height / stair.steps,
            layout.total_height(stair))


def warnings(stair):
    """Messages that apply to this stair, as untranslated text."""
    found = []
    if stair.shape == paths.CIRCULAR:
        rise = stair.height / stair.steps
        if stair.turns > 1.0 and stair.pitch < layout.lift(stair) + rise:
            found.append("Turns touch each other")
    elif stair.shape == paths.CURVED:
        route = layout.path(stair)
        if getattr(route, "share", 1.0) < 0.999:
            found.append("Direction limited by the width")
        if stair.bezier and route.crosses(stair.width):
            found.append("The curve crosses itself")
    data = stair.id_data.data
    if data.shape_keys and len(data.shape_keys.reference_key.data) != len(data.vertices):
        found.append("Shape keys no longer match the steps")
    return found
