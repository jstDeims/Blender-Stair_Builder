# State and updates

## Source of truth

`Object.stair` (`StairProperties`) holds the settings and is saved in the .blend file. The mesh is derived from them.

## Updates

- Every stored setting has the `mesh.on_change` update callback, which rebuilds the mesh. `bezier` uses `derived.set_bezier`, which first copies the current curve into the handles.
- `with mesh.batch(stair):` changes several values and rebuilds once.
- `mesh.rebuild` skips objects that are not stairs or come from a linked library, and gives linked duplicates their own mesh.
- A stair changed while in Edit Mode is noted in `mesh.pending` and rebuilt when it leaves it.
- On a frame change, stairs whose settings have keys or drivers are rebuilt if the result differs.

## What a rebuild keeps

| Change | Kept |
| --- | --- |
| Same faces (measurements) | Vertices only move: UVs, per-face materials, vertex groups, shape keys |
| Other faces (steps, base, shape) | A material slot given to the whole stair. Shape keys stay but stop applying until the vertex count matches again |
- `layout.path` remembers the last 32 courses, keyed by the values that define them.
- Derived values (`turns`, `pitch`, `end_wall`, `curved_base`, `handle_*`) are not saved.

## Compatibility of saved files

Blender does not store values left at their default. Never change a default: add values for new stairs to `state.INITIAL`. Renaming a property or `StairProperties` breaks old files.

## Reset

`state.reset` unsets every stored setting, applies `INITIAL` and returns the object to where it was created. It returns `False` when nothing changed, so the operator adds no undo step.
