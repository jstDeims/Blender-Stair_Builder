# Known issues

## Limits

| Limit | Detail |
| --- | --- |
| UVs after changing the number of faces | Changing steps, base or shape replaces the faces: UV layers, vertex groups and per-face materials are lost. A material slot given to the whole stair stays. Changing measurements keeps everything |
| Shape keys after changing the number of faces | They are kept but stop applying until the vertex count matches again. The panel says so |
| Turns, Turn Distance and End Margin | Values worked out from others: they can not be keyed. This was always so |
| Drivers on other objects | Meshes follow animation on frame changes. A driver that changes a setting without a frame change may not rebuild the mesh |
| Rendering animated stairs | Enable **Render > Lock Interface**, as the meshes are written during the render |

## Blender 4.2 itself

Blender 4.2.23 crashes when `bpy.ops.wm.redraw_timer` draws a 3D View with the sidebar open, with or without add-ons. It only affects measurement scripts: `tests/bench_view.py` keeps the sidebar closed before 4.3, so panel drawing time is not measured there.

## Fixed after 1.10.2

Animated settings, UV and material loss on measurement changes, shape keys, changes made by script in Edit Mode, reset on a parented stair, meshes with a fake user, stairs linked from a library, and handles covered by others on 4.2. `tests/test_issues.py` covers all but the last, which `tests/sim_undo.py` covers.
