# Stair Builder

Blender add-on for editable flat, curved and circular stairs, with an English and Spanish interface.

## Features

- Viewport handles to change measurements and the number of steps, plus a sidebar panel.
- Three shapes: flat, curved (arc or Bezier mode) and circular, with an optional center column.
- Base types: sloped slab, inverted steps and solid base (the latter not for circular stairs).
- Stairs stay editable, or can be turned into a regular mesh.
- Reset button, with full undo and redo support.

## Installation

1. Download `stair_builder-1.10.2.zip` from **Releases** (not "Source code").
2. In Blender, go to **Edit > Preferences > Get Extensions**, open the menu at the top right and choose **Install from Disk**.

## Usage

Create a stair with **Shift+A > Mesh > Stair**, or from the sidebar (N key), **Stairs** tab.

## Compatibility

Tested on Blender 5.3.1. The manifest allows 4.2 and later, but versions before 5.3 have not been tested.

## Development

Headless tests (`blender` is the path to the executable):

```bash
blender --background --factory-startup --python-exit-code 1 --python tests/test_stairs.py
blender --background --factory-startup --python-exit-code 1 --python tests/test_shapes.py
```

`tests/run_undo.sh` runs the undo and redo tests on Windows with Git Bash.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
