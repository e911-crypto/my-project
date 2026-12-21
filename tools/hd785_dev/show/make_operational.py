"""Эксплуатационная модель самосвала из полной (указание заказчика 20.12.2026, CLAUDE.md «Две модели самосвала»).
  python3 make_operational.py <полная show.blend> <выход show_oper.blend> [OPT_MM]
  UPDATE=hydtank,hyd_sh_ python3 make_operational.py … — обновить в готовой копии только детали с этими префиксами (быстро);
  DEDUP=0 — не переводить одинаковые детали на общие сетки (dedup_meshes.py).
Полная модель (show.blend, assets_src/hd785_scene/part_*.blend) не меняется: сценарий открывает её и сохраняет ДРУГОЙ файл.
1) Удаляются внутренние детали — те, что не видны снаружи ни под каким углом: детали внутри корпусов (поршни, шатуны, клапаны,
   шестерни, элементы фильтров, ротор турбины, внутренности насосов, мостов и тормозов) и кольца в канавках стыков. Правила —
   по узлам (коллекциям) и меткам деталей; при сомнении деталь остаётся. Прокладки между фланцами остаются (их кромка видна).
2) OPT_MM > 0 (необязательно): сетки тяжёлых наружных деталей (> 300 тыс. граней) перестраиваются с проверкой формы —
   наибольшее отклонение вершин в обе стороны ≤ OPT_MM мм (лучи до поверхности); если не выходит — деталь остаётся как есть.
   Внешний вид не меняется (CLAUDE.md: «внешне выглядит точно так же»)."""
import bpy, os, re, sys, time
import numpy as np
from mathutils.bvhtree import BVHTree

args = [a for a in sys.argv if a.endswith(".blend")]
src, dst = args[-2], args[-1]
OPT = float(sys.argv[-1]) if not sys.argv[-1].endswith(".blend") else 0.0

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oper_rules import INTERNAL, KEEP, rule_for, is_internal  # noqa: E402  (правила — в oper_rules.py)
import json  # noqa: E402

# Оптимизация 3 (21.12.2026): VIS=<vis.json> — результат tools/blender/qa/oper_visible.py по полной модели. Деталь удаляется, если её
# не видно ни в одном из видов и она либо внутренняя по правилам, либо крупнее MINSIZE (мельче — могла не попасть в пиксели).
# Видимая снаружи деталь остаётся, даже если правило по метке считает её внутренней (муфта ГТР 561-13-79862, фланец демпфера
# 561-01-71140, стаканы 561-22-71312 / 71352 — IMG_2630 / IMG_2631). Без VIS — только правила (как раньше).
VIS = json.load(open(os.environ["VIS"], encoding="utf-8")) if os.environ.get("VIS") else None
MINSIZE = float(os.environ.get("MINSIZE", "0.03"))
_vis_stat = {"видна, правило снято": 0, "скрыта, по правилу": 0, "скрыта, крупная": 0}


def removable(o):
    if VIS is None:
        return is_internal(o)
    v = VIS.get(o.name)
    if v is None:
        return is_internal(o)
    if v[1] > 0:
        if is_internal(o):
            _vis_stat["видна, правило снято"] += 1
        return False
    if is_internal(o):
        _vis_stat["скрыта, по правилу"] += 1
        return True
    if o.type == "MESH" and max(o.dimensions) >= MINSIZE:
        _vis_stat["скрыта, крупная"] += 1
        return True
    return False


UPD = os.environ.get("UPDATE")      # префиксы имён через запятую: в готовой копии dst обновить только эти детали (21.12.2026)
t0 = time.time()
if UPD:
    pref = tuple(p_ for p_ in UPD.split(",") if p_)
    bpy.ops.wm.open_mainfile(filepath=dst)
    old = [o for o in bpy.data.objects if o.name.startswith(pref)]
    coll_of = {o.name: o.users_collection[0].name for o in old if o.users_collection}   # у деталей без свойства coll — коллекция прежней детали
    for o in old:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    with bpy.data.libraries.load(src, link=False) as (df, dt):
        dt.objects = [n for n in df.objects if n.startswith(pref)]
    todo = [o for o in dt.objects if o is not None]
    miss, skip = 0, []
    for o in list(todo):
        c = bpy.data.collections.get(o.get("coll", "") or coll_of.get(o.name, ""))
        if c is None and o.name not in coll_of and not o.get("coll"):
            # детали не было в копии — её убрали правилами INTERNAL (или она новая без свойства coll): не добавлять, назвать
            skip.append(o.name); todo.remove(o); me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
            continue
        if c is None:
            miss += 1; c = bpy.context.scene.collection
        c.objects.link(o)
    print("UPDATE %s: убрано %d, взято из полной %d (без коллекции %d); не было в копии — не добавлено %d: %s"
          % (",".join(pref), len(old), len(todo), miss, len(skip), ", ".join(skip)), flush=True)
    assert miss == 0, "у деталей нет свойства coll — обновлять целиком"
    # 21.12.2026: взятые из полной модели детали получают matrix_world только после пересчёта сцены; без него dedup читал
    # единичные матрицы — 20 шпилек, 6 болтов и 38 гаек оказались под землёй
    bpy.context.view_layer.update()
else:
    bpy.ops.wm.open_mainfile(filepath=src)
    todo = list(bpy.data.objects)
f0 = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
rem = {}
for o in todo:
    if o.type != "MESH" or not o.users_collection:
        continue
    cn = o.users_collection[0].name
    if removable(o):
        r = rem.setdefault(cn, [0, 0]); r[0] += 1; r[1] += len(o.data.polygons)
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
f1 = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
for cn, (n, f) in sorted(rem.items()):
    print("внутренние: %-16s деталей %5d, граней %.2f млн" % (cn, n, f / 1e6))
print("граней %.1f → %.1f млн (удалено внутренних %d деталей)" % (f0 / 1e6, f1 / 1e6, sum(v[0] for v in rem.values())), flush=True)
if VIS is not None:
    print("видимость (VIS): " + ", ".join("%s %d" % kv for kv in _vis_stat.items()), flush=True)

# --------------------------------------------------------------- перестройка тяжёлых наружных сеток с проверкой формы
if OPT > 0:
    dg = bpy.context.evaluated_depsgraph_get()

    def world_pts(me, M):
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
        return co.reshape(-1, 3) @ np.array(M)[:3, :3].T + np.array(M)[:3, 3]

    def bvh(P, me):
        me.calc_loop_triangles()
        tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", tri)
        return BVHTree.FromPolygons(P.tolist(), tri.reshape(-1, 3).tolist())

    def max_dist(P, T):
        d = 0.0
        for p in P.tolist():
            h = T.find_nearest(p)
            if h[0] is not None and h[3] > d:
                d = h[3]
        return d * 1000.0

    big = sorted((o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons) > 300000 and not o.get("opt_done")),
                 key=lambda o: -len(o.data.polygons))
    NPASS = int(os.environ.get("OPT_N", "0")) or len(big)            # проходами по N деталей: память не копится (20.12.2026: OOM на 13-й)
    print("тяжёлых наружных деталей осталось %d, в этом проходе %d" % (len(big), min(NPASS, len(big))), flush=True)
    big = big[:NPASS]
    rng = np.random.default_rng(1)
    for o in big:
        n = len(o.data.polygons)
        best = None
        P0 = world_pts(o.data, o.matrix_world)
        T0 = bvh(P0, o.data)
        S0 = P0[rng.choice(len(P0), min(200000, len(P0)), replace=False)]   # исходная поверхность (вершины) → новая: прогиб хорд
        for ratio in (0.05, 0.1, 0.2, 0.35):
            md = o.modifiers.new("opt", "DECIMATE"); md.ratio = ratio; md.use_collapse_triangulate = False
            dg.update()
            new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.remove(md)
            P1 = world_pts(new, o.matrix_world)
            d = max(max_dist(S0, bvh(P1, new)), max_dist(P1[rng.choice(len(P1), min(100000, len(P1)), replace=False)], T0))
            if d <= OPT:
                best = (new, ratio, d)
                break
            bpy.data.meshes.remove(new)
        if best:
            old = o.data; o.data = best[0]; bpy.data.meshes.remove(old)
            print("сетка %-40s %8d → %8d граней, отклонение %.3f мм" % (o.name[:40], n, len(o.data.polygons), best[2]), flush=True)
        else:
            print("сетка %-40s %8d — оставлена (отклонение > %.2f мм)" % (o.name[:40], n, OPT), flush=True)
        o["opt_done"] = True
    f2 = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print("после перестройки сеток: %.1f млн граней" % (f2 / 1e6))
if os.environ.get("DEDUP", "1") == "1":            # оптимизация 1: одинаковые детали — на общих сетках (вид не меняется)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from dedup_meshes import dedup
    dedup()
bpy.ops.wm.save_as_mainfile(filepath=dst)
print("SAVED", dst, "%.0f с" % (time.time() - t0))
