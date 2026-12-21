# Reference

## Operators

| Identifier | Label | Requires |
| --- | --- | --- |
| `mesh.stair_add` | Stair | Object Mode |
| `object.stair_reset` | Reset Stair | Object Mode, active object is a stair |
| `object.stair_toggle_railing` | Add Railing | Object Mode, active object is a stair, and not a full turn |
| `object.stair_preset` | Stair Preset | Object Mode, active object is a stair. Menu `STAIR_MT_presets` |
| `object.stair_mirror_margins` | Symmetric Margins | Object Mode, stair with a sloped slab |
| `object.stair_to_mesh` | Make Regular Mesh | Object Mode, active object is a stair |

No shortcuts are assigned.

## Settings (`Object.stair`)

| Group | Properties |
| --- | --- |
| Common | `shape`, `base_type`, `height`, `width`, `offset`, `steps`, `margin_start`, `end_wall` (stored as `margin_end`) |
| Flat and curved | `length` |
| Curved | `curvature`, `start_bend`, `end_bend`, `bezier`, `start_handle`, `end_handle`, `smoothness` |
| Circular | `inner_radius`, `turns`, `pitch`, `sweep`, `start_angle`, `reverse`, `smoothness` |
| Column | `use_column`, `column_auto`, `column_radius`, `column_segments`, `column_top`, `column_bottom` |

## Compatibility

The manifest requires Blender 4.2.0 or later. Verified versions are listed in the project profile of `CLAUDE.md`. No dependencies or permissions.
