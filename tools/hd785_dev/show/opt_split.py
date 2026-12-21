"""Оптимизация 2 по порциям, параллельно (21.12.2026: в целой сцене 1,2 ГБ по 5 мин на сетку, 133 сетки ≈ 10 ч).

  python3 opt_split.py extract <show.blend> <папка> [K]   — сетки ≥ MIN_FACES без отметки opt_done → K файлов-порций
                                                            (по одной детали на сетку, порции выровнены по числу граней)
  python3 opt_meshes.py <папка>/chunk_i.blend             — обработка порции (можно несколько процессов параллельно)
  python3 opt_split.py merge <show.blend> <папка>           — результат обратно в сцену: новая сетка заменяет исходную у всех
                                                            деталей на ней; отметка «оставлена» (opt_done = 0) переносится;
                                                            материалы — материалы сцены по имени (без дублей «.001»)
Сцена перезаписывается только в merge; копию сцены — заранее."""
import os
import re
import sys

import bpy

mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else [a for a in sys.argv if a in ("extract", "merge")][0]
args = [a for a in sys.argv[sys.argv.index(mode) + 1:]]
src, folder = args[0], args[1]
MIN = int(os.environ.get("MIN_FACES", "100000"))
bpy.ops.wm.open_mainfile(filepath=src)

if mode == "extract":
    K = int(args[2]) if len(args) > 2 else 3
    os.makedirs(folder, exist_ok=True)
    first = {}
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data is not None and o.data.name not in first:
            first[o.data.name] = o
    todo = sorted((me for me in bpy.data.meshes if me.name in first and len(me.polygons) >= MIN and "opt_done" not in me),
                  key=lambda m: -len(m.polygons))
    bins = [[] for _ in range(K)]; load = [0] * K
    for me in todo:                                    # жадно: самая тяжёлая сетка — в самую лёгкую порцию
        i = load.index(min(load)); bins[i].append(first[me.name]); load[i] += len(me.polygons)
    for i, b in enumerate(bins):
        if b:
            p = os.path.join(folder, "chunk_%d.blend" % i)
            bpy.data.libraries.write(p, set(b), compress=False)
            print("CHUNK %s: сеток %d, граней %.1f млн" % (p, len(b), load[i] / 1e6), flush=True)
    print("EXTRACT сеток %d, граней %.1f млн" % (len(todo), sum(load) / 1e6))

else:
    base = lambda n: re.sub(r"\.\d{3}$", "", n)
    scene_mats = {m.name: m for m in bpy.data.materials}
    users = {}
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data is not None:
            users.setdefault(o.data.name, []).append(o)
    rep = kept = 0; f0 = f1 = 0
    for fn in sorted(f for f in os.listdir(folder) if re.match(r"chunk_\d+\.blend$", f)):
        p = os.path.join(folder, fn)
        with bpy.data.libraries.load(p, link=False) as (df, dt):
            dt.meshes = list(df.meshes)
        for me in dt.meshes:
            if me is None:
                continue
            srcn = me.get("opt_src")
            if srcn and me.get("opt_done") == 1 and srcn in users:
                old = bpy.data.meshes[srcn]
                for k in range(len(me.materials)):          # материалы — сцены, по имени
                    m = me.materials[k]
                    if m is not None and m.name not in scene_mats and base(m.name) in scene_mats:
                        me.materials[k] = scene_mats[base(m.name)]
                f0 += len(old.polygons); f1 += len(me.polygons)
                for u in users[srcn]:
                    u.data = me
                bpy.data.meshes.remove(old); me.name = srcn
                rep += 1
            elif me.get("opt_done") == 0 and "opt_src" not in me and base(me.name) in users:
                bpy.data.meshes[base(me.name)]["opt_done"] = 0; kept += 1
        print("MERGE %s" % fn, flush=True)
    for me in [m for m in bpy.data.meshes if m.users == 0]:
        bpy.data.meshes.remove(me)
    for m in [m for m in bpy.data.materials if m.users == 0 and m.name not in scene_mats]:
        bpy.data.materials.remove(m)
    tot = sum(len(m.polygons) for m in bpy.data.meshes if m.users)
    print("MERGE заменено сеток %d (%.1f → %.1f млн граней), оставлено %d; граней в сцене %.1f млн" % (rep, f0 / 1e6, f1 / 1e6, kept, tot / 1e6))
    bpy.ops.wm.save_as_mainfile(filepath=src)
    print("SAVED", src)
