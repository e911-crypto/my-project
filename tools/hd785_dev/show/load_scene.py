"""Собрать сцену показа HD785-7 из сохранённых частей (без пересборки шасси).

  python3 load_scene.py - <out.blend>              — всё из репозитория, двигатель — часть 44_engine (22.12.2026, ≈ 2 мин)
  python3 load_scene.py <eng.blend> <out.blend>    — двигатель из свежей сборки build_engine.py вместо части 44

Шасси, колёса, тормоза, ГТР с КПП, карданные валы и цилиндры подъёма берутся из assets_src/hd785_scene/part_*.blend
(сохранены 19.12.2026 сценарием fix_save: у каждого объекта свойства coll — коллекция, hide — скрыт ли в рендере).
Двигатель (часть 44_engine) — сборка 22.12.2026 с прежним шагом цилиндров 190 мм; модули двигателя сейчас переделываются
(docs/measure/eng_state.md), поэтому build_engine.py до конца переделки такой же двигатель не соберёт.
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
import json, re
MF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets_src", "hd785_scene", "show_manifest.json")
BASE = lambda nm: re.sub(r"\.\d{3}$", "", nm)
CM = {}                                # имя детали → коллекция по снимку сцены: у частей 18–21, 27 (19.12) свойства coll нет (22.12.2026)
if os.path.exists(MF):
    CM = {BASE(r["name"]): r["coll"] for r in json.load(open(MF, encoding="utf-8"))["rows"]}
n = 0
for p in parts:
    if os.path.exists(eng) and "part_44_engine" in p:      # двигатель берётся из eng.blend
        continue
    with bpy.data.libraries.load(p, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        if o is None: continue
        coll(o.get("coll") or CM.get(BASE(o.name), "misc")).objects.link(o); o.hide_render = bool(o.get("hide", False)); o.hide_viewport = o.hide_render; n += 1
print("PARTS", len(parts), "objects", n)
if os.path.exists(eng):
    with bpy.data.libraries.load(eng, link=False) as (src, dst):
        dst.objects = list(src.objects)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'blender'))
    import hd785_engine_pose
    T = hd785_engine_pose.matrix()               # место и наклон двигателя (22.12.2026, docs/measure/engine_pose.md)
    k = 0
    for o in dst.objects:
        if o is None or o.type != 'MESH': continue
        o.matrix_world = T @ o.matrix_basis   # не matrix_world: у объекта из libraries.load она ещё единичная (21.12.2026: 2320 деталей двигателя стояли в одной точке)
        coll("blk").objects.link(o); k += 1
    print("ENGINE", k)
else:
    print("ENGINE из части 44_engine:", len(coll("blk").objects))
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
