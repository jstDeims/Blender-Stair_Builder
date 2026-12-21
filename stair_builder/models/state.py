"""The initial state of a stair: creating it and going back to it."""
from mathutils import Matrix

from . import layout, paths, presets
from .geometry import FULL_TURN, MAX_STEPS
from .mesh import batch, is_built


# What a new stair has that is not the default of its property. Files do not store
# values left at the default, so changing a default would change old stairs.
INITIAL = {"margin_start": 0.2}


def _go_home(obj):
    """Place a stair as when it was created: placing its ends moves and turns it."""
    obj.location = obj.stair.home
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
    obj.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)
    if obj.parent:
        # `home` is a place in the scene, not one relative to the parent.
        obj.matrix_world = Matrix.Translation(obj.stair.home)


def _same_placement(one, two):
    return all(abs(a - b) < 1e-5 for row_a, row_b in zip(one, two) for a, b in zip(row_a, row_b))


def mirror_margins(stair):
    """Give the far wall the length of the flat start; it never ends above the offset."""
    wanted = min(max(stair.margin_start, layout.lift(stair)), layout.total_height(stair))
    if abs(stair.end_wall - wanted) < 1e-6:
        return False
    stair.end_wall = wanted
    return True


def size_of(stair):
    """What `resize` starts from: the stair as it is now."""
    return {"steps": stair.steps, "length": stair.length, "height": stair.height, "sweep": stair.sweep,
            "curvature": stair.curvature, "start_handle": tuple(stair.start_handle),
            "end_handle": tuple(stair.end_handle)}


def resize(stair, size, steps):
    """Give a stair `steps` steps as big as those it had when `size` was taken."""
    steps = min(max(steps, 1), MAX_STEPS)
    if stair.shape == paths.CIRCULAR:
        most = int(paths.MAX_TURNS * FULL_TURN * size["steps"] / size["sweep"])
        steps = min(steps, max(most, 1))
    factor = steps / size["steps"]
    with batch(stair):
        stair.steps = steps
        stair.height = size["height"] * factor
        if stair.shape == paths.CIRCULAR:
            stair.sweep = size["sweep"] * factor
            return
        stair.length = size["length"] * factor
        if stair.shape == paths.CURVED:
            # The same curve, scaled along with the run.
            stair.curvature = size["curvature"] * factor
            if stair.bezier:
                stair.start_handle = [v * factor for v in size["start_handle"]]
                stair.end_handle = [v * factor for v in size["end_handle"]]


def set_initial(stair):
    """Values of a new stair, over the defaults. It also builds the mesh."""
    with batch(stair):
        for name, value in INITIAL.items():
            setattr(stair, name, value)


def _stored(stair):
    """Names of the settings kept in the file, which a stair is brought back to."""
    # The skipped ones are worked out from the others.
    return [prop.identifier for prop in stair.bl_rna.properties
            if prop.identifier not in {"rna_type", "name", "is_stair", "home"} and not prop.is_skip_save]


def apply_preset(stair, key):
    """Give a stair the values of a preset, as if it had just been created."""
    with batch(stair):
        for name in _stored(stair):
            stair.property_unset(name)
        for name, value in {**INITIAL, **presets.values(key)}.items():
            setattr(stair, name, value)


def reset(stair):
    """Leave a stair as it was created. Returns whether anything changed."""
    obj = stair.id_data
    names = _stored(stair)

    def values():
        return [tuple(v) if hasattr(v, "__len__") and not isinstance(v, str) else v
                for v in (getattr(stair, name) for name in names)]

    before, placed, built = values(), obj.matrix_basis.copy(), is_built(stair)
    for name in names:
        stair.property_unset(name)
    set_initial(stair)
    _go_home(obj)
    if values() == before and _same_placement(obj.matrix_basis, placed) and built:
        return False
    return True
