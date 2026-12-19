"""Compares the two runs of run_bench.sh. Usage: python bench_report.py <output dir>"""
import json
import sys

root = sys.argv[1]
load = lambda path: json.load(open(f"{root}/{path}", encoding="utf-8"))
one, two = load("bench1.json"), load("bench2.json")
view = [load(f"view{n}/view.json") for n in (1, 2)]


def pair(a, b):
    """Median of both runs, marked with ~ when they differ by more than 20 %."""
    unsure = abs(a - b) > 0.2 * min(a, b) and abs(a - b) > 0.5
    return f"{(a + b) / 2:8.2f}{'~' if unsure else ' '}"


columns = ("recorrido", "geometria", "malla", "gizmos", "panel", "edicion")
print(f"{'ms (mediana)':32}{'verts':>7}" + "".join(f"{c:>10}" for c in columns))
for name, row in one["cases"].items():
    print(f"{name:32}{row['vertices']:7}" + "".join(" " + pair(row[c][0], two["cases"][name][c][0]) for c in columns))
print("\nescaleras en escena:", {k: (v[0], two["many"][k][0]) for k, v in one["many"].items()})
print("\nREDIBUJADO (con gizmos, sin gizmos)")
for k, v in view[0]["redraw"].items():
    w = view[1]["redraw"][k]
    print(f"{k:20}{pair(v['total'][0], w['total'][0])}{pair(v['sin gizmos'][0], w['sin gizmos'][0])}", v["partes"], "path:", v["path() por redibujado"])
print("\nFLECHAS: mover + redibujar (mediana, peor, path() por movimiento)")
for k, v in view[0]["arrows"].items():
    print(f"{k:32}{pair(v[0], view[1]['arrows'][k][0])}{max(v[1], view[1]['arrows'][k][1]):9.1f}  {v[2]}")
print("\nARRASTRES reales, solo el calculo (mediana, peor, movimientos)")
for k, v in view[0]["drags"].items():
    w = view[1]["drags"].get(k)
    print(f"{k:32}{pair(v[0], w[0]) if w else '  ?'}{v[1]:9.1f} {v[2]}")
print("\nMEMORIA")
for v in view:
    for k, m in v["memory"].items():
        print(k, m)
