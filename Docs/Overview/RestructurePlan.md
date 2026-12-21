# Restructure plan (1.10.2)

Goal: match the layout and principles in `CLAUDE.md` without changing behavior.

## Invariants

- Operator, panel, gizmo and gizmo group identifiers stay the same.
- `StairProperties`, `Object.stair`, property names and defaults stay the same, so saved files keep working.
- The generated meshes are identical to those of 1.10.2.
- One gizmo drag is one undo step; cancelling or not moving adds none.
- Minimum Blender stays 4.2.0.

## Target layout

| Path | Content | Role |
| --- | --- | --- |
| `models/geometry.py`, `models/paths.py`, `models/sweep.py` | Pure Python geometry, curves and meshes | Model |
| `models/layout.py`, `models/rules.py` | Positions on a stair, warnings and limits | Model |
| `models/properties.py`, `models/mesh.py`, `models/handle_values.py` | Stored settings, mesh writing, derived values | Model |
| `controllers/placement.py`, `controllers/mouse.py`, `controllers/drag.py` | Turning mouse input into model changes | Controller |
| `operators/stair.py` | Explicit user commands | Controller |
| `ui/panel.py`, `ui/gizmos/` | Panel, menu entry, gizmos and their shapes | View |
| `translations.py`, `__init__.py` | Translations and registration | |

## Steps

1. Back up sources and record a baseline: headless, interactive and benchmarks on 4.2 and 5.3.
2. Split the pure model (`sweep.py` into curves and mesh).
3. Split `properties.py` into schema, mesh writing and derived values.
4. Move panel rules into the model.
5. Group controllers, operators and views; remove duplicated drag and shape code.
6. Update tests for the new import paths.
7. Compare meshes, run every test and benchmark again on 4.2 and 5.3.
8. Write the documentation and update the README and project profile.

## Out of scope

Behavior changes, including the known defects listed in `Docs/Reference/KnownIssues.md`.
