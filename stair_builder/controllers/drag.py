"""Rules every handle drag shares."""
import bpy

from ..models.geometry import MAX_STEPS

# Distance the step-count handle travels for each step, in screen-sized units: it is
# the same for any stair and any zoom.
STEP_HANDLE_SPACING = 0.1


def count_after_drag(start, distance, minimum, maximum):
    """A count once its handle has been dragged `distance` from where it rests."""
    return min(max(start + round(distance / STEP_HANDLE_SPACING), minimum), maximum)


def steps_after_drag(start, distance):
    return count_after_drag(start, distance, 1, MAX_STEPS)


def finish(context, cancel, restore, changed, label):
    """One drag is one undo step; cancelling or changing nothing adds none."""
    if cancel:
        restore()
    elif changed:
        bpy.ops.ed.undo_push(message=label)
    context.area.tag_redraw()
