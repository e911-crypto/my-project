"""Собрать сцену показа HD785-7 из сохранённых частей (без пересборки шасси).

  python3 load_scene.py <eng.blend> <out.blend>

Шасси, колёса, тормоза, ГТР с КПП, карданные валы и цилиндры подъёма берутся из assets_src/hd785_scene/part_*.blend
(сохранены 19.12.2026 сценарием fix_save: у каждого объекта свойства coll — коллекция, hide — скрыт ли в рендере).
Двигатель в части не входит (496 МБ): он берётся из eng.blend, собранного tools/hd785_dev/engine/build_engine.py (≈ 12 мин),
и ставится на место той же матрицей, что в tools/hd785_dev/tc/scene.py.
Полная пересборка шасси с нуля: tc/scene.py → tc/add_power5.py → hd785_hoist.build_hoist (≈ 40 мин).
"""
import bpy, sys, os, glob, math
from mathutils import Matrix
eng, out = sys.argv[-2:]
parts = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets_src", "hd785_scene", "part_*.blend")))
bpy.ops.wm.read_factory_settings(use_empty=True)
SUBCOLL = {"body_exhaust": "body"}   # приёмник выпуска на кузове — внутри body: поднимается вместе с кузовом (raise_body.py)


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (coll(SUBCOLL[name]).children if name in SUBCOLL else bpy.context.scene.collection.children).link(c)
    return c
n = 0
for p in parts:
    with bpy.data.libraries.load(p, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        if o is None: continue
        coll(o.get("coll", "misc")).objects.link(o); o.hide_render = bool(o.get("hide", False)); o.hide_viewport = o.hide_render; n += 1
print("PARTS", len(parts), "objects", n)
if os.path.exists(eng):
    with bpy.data.libraries.load(eng, link=False) as (src, dst):
        dst.objects = list(src.objects)
    T = Matrix.Translation((0, -3.11, 1.7)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    k = 0
    for o in dst.objects:
        if o is None or o.type != 'MESH': continue
        o.matrix_world = T @ o.matrix_basis   # не matrix_world: у объекта из libraries.load она ещё единичная (21.12.2026: 2320 деталей двигателя стояли в одной точке)
        coll("blk").objects.link(o); k += 1
    print("ENGINE", k)
else:
    print("ENGINE not found:", eng)
def _blk_collapse_check(objs):
    """Проверка установки двигателя: две одинаковые детали (одно обозначение) в одной точке — признак схлопнутой матрицы."""
    import numpy as _np, collections as _c
    bpy.context.view_layer.update()
    seen = _c.Counter()
    for o in objs:
        if o.type != 'MESH' or not len(o.data.vertices) or o.name.startswith(("shim", "шайба регулировочная")):
            continue
        V = _np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        M = _np.array(o.matrix_world); c = (V @ M[:3, :3].T + M[:3, 3]).mean(0)
        seen[(o.name.split(".")[0], tuple(_np.round(c / 0.0005).astype(int)))] += 1
    dup = sum(v for v in seen.values() if v > 1)
    print("ПРОВЕРКА: деталей двигателя, совпадающих местами с такой же деталью:", dup)
    if dup:
        raise SystemExit("детали двигателя схлопнулись в одну точку — сцену не сохраняю")
_blk_collapse_check(list(bpy.data.collections["blk"].objects))
bpy.ops.wm.save_as_mainfile(filepath=out); print("SAVED", out)
