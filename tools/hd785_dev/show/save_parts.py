"""Записать части сцены assets_src/hd785_scene/part_*.blend из собранной сцены (22.12.2026).

  python3 save_parts.py <show.blend> <часть>=<коллекция[,коллекция…]> […]
  пример: python3 save_parts.py show.blend 17_body=body 27_wheels=wheels

У каждой детали записываются свойства coll (коллекция) и hide (скрыта ли в рендере) — по ним load_scene.py раскладывает детали.
Пересборка из репозитория 22.12.2026 показала: кузов (251 деталь) не был записан ни в одну часть, у 4392 деталей не было свойства
coll. После правки узла в сцене писать его часть этим сценарием и сверять пересборку (rebuild_from_git.sh)."""
import os
import sys

import bpy

i = next(k for k, a in enumerate(sys.argv) if a.endswith(".blend"))
src, jobs = sys.argv[i], sys.argv[i + 1:]
bpy.ops.wm.open_mainfile(filepath=src)
outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets_src", "hd785_scene")
for j in jobs:
    part, cols = j.split("=")
    objs = set()
    for c in cols.split(","):
        for o in bpy.data.collections[c].objects:                          # только свои детали, без вложенных коллекций
            o["coll"] = c; o["hide"] = bool(o.hide_render); objs.add(o)
    p = os.path.join(outdir, "part_%s.blend" % part)
    bpy.data.libraries.write(p, objs, compress=True)
    print("PART", part, len(objs), "деталей  %.1f МБ" % (os.path.getsize(p) / 1e6))
