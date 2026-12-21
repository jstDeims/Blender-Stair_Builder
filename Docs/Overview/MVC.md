# MVC in Stair Builder

- **Model** (`models/`): settings, geometry, rules and mesh writing. It works without any panel or gizmo, so the headless tests drive it directly.
- **View** (`ui/panel.py` and the drawing methods of the gizmos): reads the model and draws. `draw` never changes data. The panel gets its measurements and warnings from `models/rules.py`.
- **Controller** (`operators/`, `controllers/`): commands and the translation of mouse input into model changes.

## A deliberate compromise

A Blender gizmo is one class that both draws and handles the mouse. The `invoke`, `modal` and `exit` methods therefore stay in `ui/gizmos/`. What they share lives in `controllers/`: the drag of the end points, the step count, the mouse projection and the undo rule (`drag.finish`). Splitting each gizmo into two classes would add indirection with no second use.
