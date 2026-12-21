# Stair Builder

Blender add-on for editable flat, curved, circular and concentric stairs, with an English and Spanish interface.

## Features

- Viewport handles to change measurements and the number of steps, plus a sidebar panel.
- Four shapes: flat, curved (arc or Bezier mode), circular with an optional center column, and concentric stairs, from a corner to a full turn.
- Six presets and a sidebar with folding sections.
- Optional railings: ramp or stepped base, posts, up to 8 rails with their own heights, square to round sections.
- Symmetric margins button, and depths that lower the end faces below the ground.
- Base types: sloped slab, inverted steps and solid base (the latter not for circular stairs).
- Stairs stay editable, or can be turned into a regular mesh.
- Reset button, with full undo and redo support.

## Installation

1. Download `stair_builder-1.12.0.zip` from **Releases** (not "Source code").
2. In Blender, go to **Edit > Preferences > Get Extensions**, open the menu at the top right and choose **Install from Disk**.

## Usage

Create a stair with **Shift+A > Mesh > Stair**, or from the sidebar (N key), **Stairs** tab.

## Compatibility

Requires Blender 4.2 or later. Tested on 4.2.23 LTS and 5.3.1; 4.3 to 5.2 are untested. See [known issues](Docs/Reference/KnownIssues.md).

## Development

Headless tests (`blender` is the path to the executable):

```bash
blender --background --factory-startup --python-exit-code 1 --python tests/test_stairs.py
blender --background --factory-startup --python-exit-code 1 --python tests/test_shapes.py
blender --background --factory-startup --python-exit-code 1 --python tests/test_issues.py
blender --background --factory-startup --python-exit-code 1 --python tests/test_features.py
```

`tests/run_undo.sh` runs the undo and redo tests on Windows with Git Bash. Architecture, usage and testing are documented in [Docs](Docs/README.md).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
