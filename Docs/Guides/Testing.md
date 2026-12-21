# Testing and packaging

Run from the project root. `blender` is the path to the executable.

## Headless

```bash
blender --background --factory-startup --python-exit-code 1 --python tests/test_stairs.py
blender --background --factory-startup --python-exit-code 1 --python tests/test_features.py
blender --background --factory-startup --python-exit-code 1 --python tests/test_issues.py
blender --background --factory-startup --python-exit-code 1 --python tests/test_presets.py
blender --background --factory-startup --python-exit-code 1 --python tests/test_shapes.py -- [old.blend]
blender --background --factory-startup --python-exit-code 1 --python tests/test_same.py -- <folder with another stair_builder>
```

`test_presets.py` checks the presets, concentric stairs up to a full turn, sunk posts, the sides of the railing handles and that every panel draws with existing properties. Undo of presets is in `sim_features.py`. `test_shapes.py` can also open a file saved by an older version, with one flat 7-step object named `Stair`. `test_same.py` compares meshes against another version, flat or nested layout.

## Interactive

These open Blender windows and drive a simulated mouse. Do not use the windows meanwhile.

```bash
bash tests/run_undo.sh <blender> <output dir>
blender --factory-startup --enable-event-simulate -p 100 100 1200 900 --python tests/sim_shapes.py -- <output dir>
blender --factory-startup --enable-event-simulate -p 100 100 1200 900 --python tests/sim_steps.py -- <output dir>
blender --factory-startup --enable-event-simulate -p 100 100 1200 900 --python tests/sim_features.py -- <output dir>
```

Each writes `sim.log` in its output folder, which must exist.

## Benchmarks

```bash
bash tests/run_bench.sh <blender> <output dir>
python tests/bench_report.py <output dir>
```

Run them with nothing else working on the computer.

## Package

```bash
blender --background --factory-startup --command extension validate stair_builder
blender --background --factory-startup --command extension build --source-dir stair_builder --output-dir Builds
```

The build overwrites an archive of the same version: raise `version` in the manifest first.
