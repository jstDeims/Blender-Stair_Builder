# Architecture

```text
stair_builder/
  __init__.py          registration order
  translations.py      Spanish strings and the translation context
  models/
    geometry.py        flat stair profile and mesh, shared limits (pure Python)
    paths.py           arc, bent arc, Bezier and helix courses (pure Python)
    sweep.py           mesh of a stair that follows a course, center column (pure Python)
    corner.py          mesh of a concentric stair, up to a full turn (pure Python)
    presets.py         values of the ready-made stairs (pure Python)
    railing.py         mesh of the railings (pure Python)
    railing_settings.py stored settings of the railings
    layout.py          points and handle positions on a stair
    rules.py           measurements and warnings
    properties.py      StairProperties, the stored settings
    derived.py         getters and setters of values worked out from the stored ones
    mesh.py            rebuilding the mesh and batching changes
    state.py           initial values and reset
  controllers/
    placement.py       moving the start and end points
    mouse.py           from the mouse to the scene
    drag.py            step counting and the undo rule of a drag
    events.py          handlers for animation and Edit Mode
  operators/
    stair.py           add, reset, make regular mesh
  ui/
    panel.py           sidebar panel and Add menu entry
    gizmos/            one module per handle, the gizmo group and the shapes
```

## Dependency rules

- `ui` may use `controllers`, `operators`, `models` and `translations`.
- `controllers` and `operators` use `models` only.
- `models` never imports `ui`, `controllers` or `operators`. It reads the translation context from `translations.py`.
- `geometry.py`, `paths.py`, `sweep.py`, `corner.py` and `railing.py` must not import `bpy` or `mathutils`.

`layout.py` needs `mathutils`, and `properties.py`, `derived.py` and `mesh.py` work with Blender data.

## Registration

`__init__.py` registers `translations`, `models.properties`, `controllers.events`, `operators.stair`, `ui.gizmos` and `ui.panel`, and unregisters them in reverse order. `ui.gizmos` registers its gizmos before the group that creates them.

`controllers.events` adds `frame_change_post`, `depsgraph_update_post` and `load_post` handlers and removes them on unregister. There are no timers, message bus subscriptions or keymaps.
