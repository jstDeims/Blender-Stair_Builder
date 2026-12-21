# Viewport handles

The group `STAIR_GGT_handles` shows on the active, selected stair in Object Mode. `draw_prepare` places each handle from `models/layout.py`.

| Module | Gizmo | Edits |
| --- | --- | --- |
| `arrow.py` | `STAIR_GT_arrow` | Grip pad on a face: pulls one measurement along its direction. Shift for precision |
| `circle.py` | `STAIR_GT_circle` | Thickness of posts and rails |
| `step.py` | `STAIR_GT_count` | Counts: a double chevron at the end of each row. Steps resize the stair (`models.state.resize`) |
| `point.py` | `STAIR_GT_point` | Start and end points, free or along an axis |
| `path.py` | `STAIR_GT_path` | Top of a circular stair, start margin on curves, angle of a corner stair |
| `angle.py` | `STAIR_GT_angle` | Direction of each end of a curved stair |
| `bezier.py` | `STAIR_GT_bezier` | Bezier handles |
| `ring.py` | `STAIR_GT_ring` | Distance to the center of a circular stair |

The `margin_start` and `curvature` arrows get a `select_bias`, so that handles over them do not take the click.

Railing handles come from `layout._railing_handles` and only exist while the railing is on.

## Visibility

`WindowManager.stair_handles` (Stair, Railing, All) filters the handles of a stair with a railing; it is not saved nor undone. While a handle is dragged, `_thin_out` hides all the others.

While a post or rail thickness circle is dragged, the mouse wheel changes `rail_sides`.

Of the railing handles, circles and chevrons go on the first side of `layout.railing_sides` and the rest on the last one; with one side, all on it. The grip of the base thickness (`rail_base_width`) starts at the edge of the stair and does not move with its own value. A concentric stair has no extension handles from 180° and no railing handles all the way round (`layout.railing_on`).

## Undo

Every `exit` calls `controllers.drag.finish`: cancelling restores the values, a drag that changed something adds exactly one undo step, and a click that changed nothing adds none. A new handle must use it.
