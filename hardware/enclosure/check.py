"""Do any two parts of the box share space? Prints every overlapping pair, in mm³.

    pip install trimesh manifold3d scipy
    python check.py [more folders with asm_*.stl in the same coordinates]

`assembly/` holds the printed parts where they sit in the finished box. Pass the folder with
the bought parts' models too (they are their makers' files, so they are not in this repository).
"""
import glob
import itertools
import os
import sys

import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
# Soft parts are drawn slightly oversize on purpose: they squeeze into their holes.
SOFT = ('gasket', 'plug_tpu', 'seal_tpu')
parts = {}
for folder in [os.path.join(HERE, 'assembly'), *sys.argv[1:]]:
    for f in sorted(glob.glob(os.path.join(folder, 'asm_*.stl'))):
        parts[os.path.basename(f)[4:-4]] = trimesh.load_mesh(f)

bad = 0
for name, m in parts.items():
    if not m.is_volume:
        print('not a closed solid:', name)
for a, b in itertools.combinations(parts, 2):
    A, B = parts[a], parts[b]
    if (A.bounds[0] > B.bounds[1]).any() or (B.bounds[0] > A.bounds[1]).any():
        continue
    try:
        v = abs(trimesh.boolean.intersection([A, B], engine='manifold', check_volume=False).volume)
    except Exception as e:  # an open mesh cannot be intersected: say so, never pass it silently
        print('could not check', a, b, e)
        bad += 1
        continue
    if v > 0.5:
        soft = any(s in n for s in SOFT for n in (a, b))
        bad += not soft
        print(f'{a} / {b}: {v:.1f} mm³' + (' (soft part, squeezed on purpose)' if soft else ''))
print(len(parts), 'parts,', bad, 'problem(s)')
sys.exit(bool(bad))
