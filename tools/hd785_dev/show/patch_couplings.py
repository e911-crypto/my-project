"""Муфты карданных валов, узел входного вала ГТР и оба карданных вала — замена в готовой сцене (22.12.2026, docs/measure/drive_shafts.md).

  python3 patch_couplings.py units <units.blend>                      — построить новые детали (≈ 4 мин, сцена не нужна)
  python3 patch_couplings.py apply <show.blend> <units.blend>         — внести в сцену (файл перезаписывается)
  python3 patch_couplings.py eng   <eng.blend>  <units.blend>         — заменить вал демпфера 561-01-71140 в сборке двигателя

Меняются: power_shafts (целиком), в power_tx — рис. 251 (F3300-008002) целиком, вал выхода КПП вместо заглушки out_flange, втулка поз. 4
рис. 254, корпус отбора мощности (расточка носка), корпус блокировки (резьба глубже), траверса (расточка), горловина выхода 3EC-12-61350;
в chassis — муфта моста с держателем и конец вала-шестерни; в blk — вал демпфера. Остальное не трогается.
Места берутся из модулей (hd785_engine_pose, hd785_transmission.unit_matrix, U_PAD_IN / U_PAD_OUT, hd785_shafts.Z_PIN), в сценарии чисел мест нет.
Проверки до записи: каждая старая деталь из списка найдена, число новых = ожидаемому, незамкнутых рёбер 0, объём положительный,
корпуса сохранили объём. Не сошлось — файл не записывается. Повторный запуск допустим."""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "..", "blender"), HERE]
import bpy  # noqa: E402
import bmesh  # noqa: E402

# коллекция → правила имён «метка@номер@рисунок» новых деталей; старые с тем же именем удаляются
NEW = {"power_tx": r"@F3300-008002$|^out_shaft@|^sleeve@\(без номера\) Sleeve@F3300-008005$|^pto_case@|^lk_housing@|^trunnion@|^cover@3EC-12-61350@F3300-008018A$",
       "chassis": r"^(coupling@561-22-71231|holder@561-22-71242|o-ring@427-22-19130|washer, flat@01643-33990|bolt@561-22-71951|pinion@\(без номера\) Pinion)@F3500-011002$",
       "blk": r"^damper_shaft@561-01-71140@B0000-015002$"}
OLD_ONLY = {"power_tx": r"^out_flange@"}                 # заглушка фланца выхода КПП: заменена валом
KEEP_VOL = {"pto_case": (0.90, 1.05), "lk_housing": (0.97, 1.01), "trunnion": (0.90, 1.0), "pinion": (0.95, 1.08), "damper_shaft": (0.85, 1.10)}


def base(n):
    return re.sub(r"\.\d{3}$", "", n)


def state(o):
    bm = bmesh.new(); bm.from_mesh(o.data); r = (bm.calc_volume(signed=True), sum(1 for e in bm.edges if not e.is_manifold)); bm.free()
    return r


def count(objs):
    return collections.Counter(base(o.name) for o in objs)


def units(out):
    import mlib
    from mathutils import Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True); M = mlib.std_mats(); root = bpy.context.scene.collection
    import hd785_differential as DF
    import hd785_engine_pose as EP
    import hd785_output_damper as DM
    import hd785_shafts as SH
    import hd785_transmission as TX
    axle = Matrix.Translation((0.0, -SH.Z_PIN + DF.Z_PAD, SH.Y_PIN))      # ось моста: площадки муфты (Z_PAD от оси) — на Z_PIN машины
    jobs = (("power_tx", TX.build_transmission, TX.unit_matrix()), ("blk", DM.build_damper, EP.matrix()), ("chassis", DF.build_differential, axle), ("power_shafts", SH.build_shafts, None))
    for name, fn, T in jobs:
        c = bpy.data.collections.new(name); root.children.link(c); fn(c, M); r = re.compile(NEW[name]) if name in NEW else None
        for o in list(c.objects):
            if o.type != 'MESH' or r and not r.search(base(o.name)):
                bpy.data.objects.remove(o, do_unlink=True); continue
            if T is not None:
                o.matrix_world = T @ o.matrix_basis
            o["coll"] = name; o["hide"] = False
        bad = [(o.name, state(o)) for o in c.objects if state(o)[0] <= 0 or state(o)[1]]
        print("%s: %d деталей, %.1f кг" % (name, len(c.objects), sum(o.get("mass", 0.0) for o in c.objects)), flush=True)
        if bad:
            raise SystemExit("незамкнутые или вывернутые сетки: %s" % bad)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=out)


def load(un, colls):
    with bpy.data.libraries.load(un, link=False) as (s, d):
        d.objects = list(s.objects)
    L = collections.defaultdict(list)
    for o in d.objects:
        if o is None or o.type != 'MESH':
            continue
        L[o["coll"]].append(o) if o["coll"] in colls else bpy.data.objects.remove(o, do_unlink=True)
    return L


def swap(C, new, name, eng=False):
    """Удалить старые детали коллекции C с именами новых (и заглушки), поставить новые; возвращает (удалено, поставлено)."""
    want = count(new); only = re.compile(OLD_ONLY[name]) if name in OLD_ONLY else None
    old = [o for o in C.objects if o.type == 'MESH' and (name == "power_shafts" or base(o.name) in want or only and only.search(o.name))]
    have = count(old)
    if name != "power_shafts":
        miss = [n for n in want if n not in have and not n.startswith(("out_shaft@", "sleeve@"))]
        if miss:
            raise SystemExit("в сцене нет прежних деталей: %s — сцену не сохраняю" % miss)
        diff = {n: (have[n], want[n]) for n in want if n in have and have[n] != want[n]}
        if diff:
            raise SystemExit("число деталей не совпало (было, стало): %s — сцену не сохраняю" % diff)
    v0 = {n.split("@")[0]: state(o)[0] for o in old for n in [base(o.name)] if n.split("@")[0] in KEEP_VOL}
    for n in new:
        t = base(n.name).split("@")[0]
        if t in v0 and t in KEEP_VOL:
            k = state(n)[0] / v0[t]; lo, hi = KEEP_VOL[t]; print("  %s: объём новый / старый %.3f" % (t, k))
            if not lo <= k <= hi:
                raise SystemExit("%s: объём вышел за пределы %.2f…%.2f — сцену не сохраняю" % (t, lo, hi))
    mats = {}
    for o in old:                                                           # материалы сцены (перекраска) сохраняются у той же детали
        if o.data.materials and o.data.materials[0]:
            mats.setdefault(base(o.name), o.data.materials[0])
    names = [o.name for o in old]
    for o in old:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for o in new:
        n = re.sub(r"\.\d{3}$", "", o.name)
        if n in mats:
            o.data.materials.clear(); o.data.materials.append(mats[n])
        o.name = n; C.objects.link(o)
    print("%s: удалено %d, поставлено %d" % (name, len(names), len(new)), flush=True)
    return len(names), len(new)


def apply(show, un):
    bpy.ops.wm.open_mainfile(filepath=show); bpy.context.preferences.filepaths.save_version = 0
    n0 = len(bpy.data.objects); L = load(un, set(NEW) | {"power_shafts"}); add = 0
    assert set(L) == set(NEW) | {"power_shafts"}, sorted(L)
    for name in ("power_tx", "chassis", "blk", "power_shafts"):
        a, b = swap(bpy.data.collections[name], L[name], name); add += b - a
    bpy.context.view_layer.update(); assert len(bpy.data.objects) == n0 + add, (len(bpy.data.objects), n0, add)
    bpy.ops.wm.save_as_mainfile(filepath=show); print("SAVED", show, "деталей", n0, "→", n0 + add)


def eng(path, un):
    """Вал демпфера в сборке двигателя (eng.blend — в осях двигателя)."""
    import hd785_engine_pose as EP
    bpy.ops.wm.open_mainfile(filepath=path); bpy.context.preferences.filepaths.save_version = 0
    new = load(un, {"blk"})["blk"]; old = [o for o in bpy.data.objects if base(o.name) == base(new[0].name) and o not in new]
    assert len(old) == 1 and len(new) == 1, (len(old), len(new))
    C = old[0].users_collection[0]
    new[0].matrix_world = EP.matrix().inverted() @ new[0].matrix_basis
    swap(C, new, "blk"); bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=path); print("SAVED", path)


if __name__ == "__main__":
    a = sys.argv[1:]
    {"units": units, "apply": apply, "eng": eng}[a[0]](*a[1:])
