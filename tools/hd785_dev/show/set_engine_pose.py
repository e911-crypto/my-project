"""Общий перенос двигателя на место по CAD (22.12.2026, docs/measure/engine_pose.md, engine_mounts_B0100.md):
  python3 set_engine_pose.py units <eng.blend> <units.blend>                         — построить всё, что зависит от места двигателя
  python3 set_engine_pose.py apply <show.blend> <eng.blend> <units.blend> <frame_new.blend>   — внести в сцену (файл перезаписывается)
units: опоры двигателя с кронштейнами рамы (chassis), карданные валы (power_shafts), выпуск (exhaust), радиатор с трубами наддува и
охлаждающей жидкости (cooling). ONLY=cooling,exhaust — построить только эти узлы.
Для лучей выпуска из eng.blend берутся корпуса турбин и коллекторы, уже на новом месте. apply: рама — листами (sync_frame.sync), прежние
опоры, валы, выпуск, радиатор и двигатель удаляются, ставятся новые; проверки — число деталей, масса блока, схлопнутые детали."""
import os
import sys
import time

os.environ["NORENDER"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "..", "blender"), HERE]
import bpy  # noqa: E402

NEW = ("mounts", "power_shafts", "exhaust", "cooling")


def units(eng, out):
    import mlib
    import hd785_engine_pose as EP
    bpy.ops.wm.read_factory_settings(use_empty=True); M = mlib.std_mats(); t = time.time()
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    ref = bpy.data.collections.new("ref"); bpy.context.scene.collection.children.link(ref)
    with bpy.data.libraries.load(eng, link=False) as (s, d):
        d.objects = [n for n in s.objects if n.startswith(("turbo_housing_turbine", "exhaust_manifold")) or "@A1310-002001" in n]   # коллекторы — под проставки опор (лучи)
    for o in d.objects:
        o.matrix_world = EP.matrix() @ o.matrix_basis; ref.objects.link(o)
    bpy.context.view_layer.update(); print("опорные детали двигателя", len(d.objects))
    import hd785_exhaust_pipe as EXP
    import hd785_mounts as MT
    import hd785_shafts as SH
    import hd785_radiator as RAD
    import hd785_coolant_pipes as CP
    import hd785_reservoir as RS
    for n, fn in (("exhaust", EXP.build_exhaust), ("mounts", MT.build_engine_mounts), ("power_shafts", lambda c, m: SH.build_shafts(c, m, verbose=True)), ("cooling", lambda c, m: (RAD.build_radiator(c, m), CP.build_coolant_pipes(c, m), RS.build_reservoir(c, m)))):
        if os.environ.get("ONLY") and n not in os.environ["ONLY"].split(","):
            continue
        c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); fn(c, M)
        for o in c.objects: o["coll"] = "chassis" if n == "mounts" else n; o["hide"] = False
        print("%s: %d деталей, %.0f кг, %.0f с" % (n, len(c.objects), sum(o.get("mass", 0.0) for o in c.objects), time.time() - t), flush=True)
    for o in list(ref.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(ref); bpy.ops.wm.save_as_mainfile(filepath=out)


def sharpen(objs, deg=35.0):
    """Сетки, у которых после булевых операций пропали метки острых кромок (плоский лист затеняется «подушкой»): метки по углу. Сетки с
    заданными нормалями и с метками не трогаются."""
    import math
    n = 0
    for me in {o.data for o in objs}:
        A = me.attributes
        if "sharp_edge" in A or "custom_normal" in A or not len(me.polygons):
            continue
        me.set_sharp_from_angle(angle=math.radians(deg)); n += 1
    return n


def wipe(objs):
    n = 0
    for o in list(objs):
        me = o.data; bpy.data.objects.remove(o, do_unlink=True); n += 1
        if me and me.users == 0: bpy.data.meshes.remove(me)
    return n


def apply(show, eng, un, frn):
    import numpy as np
    import collections
    import sync_frame as SF
    import hd785_engine_pose as EP
    bpy.ops.wm.open_mainfile(filepath=show); bpy.context.preferences.filepaths.save_version = 0
    B = bpy.data.collections; C = B["chassis"]
    fr = next(o for o in C.objects if o.name.startswith("frame_weldment"))
    with bpy.data.libraries.load(frn, link=False) as (s, d): d.objects = ["frame_new"]
    r = SF.sync(fr, d.objects[0], verbose=False); bpy.data.objects.remove(d.objects[0], do_unlink=True)
    assert 0.95 < r[3] / r[2] < 1.05, r
    print("опоры прежние:", wipe([o for o in C.objects if "@B0100-001001" in o.name or o.name.startswith("frame_engine_")]))
    for n in ("power_shafts", "exhaust", "cooling", "blk"): print("удалено", n, wipe(B[n].objects), flush=True)
    k = collections.Counter(); done = set()
    for uf in un.split(",")[::-1]:                                          # несколько файлов: узел берётся из последнего, где он есть
        with bpy.data.libraries.load(uf, link=False) as (s, d): d.objects = list(s.objects)
        here = set()
        for o in d.objects:
            if o is None or o.type != 'MESH': continue
            c = o["coll"]
            if c in done: bpy.data.objects.remove(o, do_unlink=True); continue
            B[c].objects.link(o); k[c] += 1; here.add(c)
        done |= here
    print("поставлено", dict(k), flush=True)
    with bpy.data.libraries.load(eng, link=False) as (s, d): d.objects = list(s.objects)
    T = EP.matrix(); n = 0; bm = 0
    for o in d.objects:
        if o is None or o.type != 'MESH': continue
        o.matrix_world = T @ o.matrix_basis; B["blk"].objects.link(o); o["coll"] = "blk"; o["hide"] = False; n += 1
        if o.name.startswith("cylinder_block"): bm = o.get("mass", 0)
    print("двигатель:", n, "деталей, блок %.0f кг" % bm); assert bm > 500 and n > 4000
    bpy.context.view_layer.update(); seen = collections.Counter()
    for o in B["blk"].objects:
        if o.name.startswith(("shim", "шайба регулировочная")) or not len(o.data.vertices): continue
        V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3); m = np.array(o.matrix_world)
        seen[(o.name.split(".")[0], tuple(np.round((V @ m[:3, :3].T + m[:3, 3]).mean(0) / 0.0005).astype(int)))] += 1
    dup = sum(v for v in seen.values() if v > 1); print("совпавших местами одинаковых деталей:", dup); assert dup == 0
    print("острые кромки восстановлены у", sharpen([o for o in bpy.data.objects if o.type == 'MESH']), "сеток")
    bpy.ops.wm.save_as_mainfile(filepath=show); print("SAVED", show)


if __name__ == "__main__":
    a = sys.argv[1:]; units(*a[1:]) if a[0] == "units" else apply(*a[1:])
