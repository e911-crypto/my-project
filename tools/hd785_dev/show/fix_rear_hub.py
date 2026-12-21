"""Ступица заднего редуктора 561-22-72715 и диск заднего обода (21.12.2026, фото IMG_2531, рис. 301 / 302, разрез 9JY03187 при
785 пкс/м, вид сверху моста 9JY03185; таблица — docs/measure/rear_hub_561-22-72715.md).
  python3 fix_rear_hub.py <show.blend> [<rear_sub.blend>]
Бортовые редукторы обоих бортов: у всех деталей модуля hd785_final_drive новая сетка и матрица (имя и коллекция прежние; место —
T × новая сборка, T = перенос к оси заднего моста). Сопоставление — по (метка, номер, рисунок) и ближайшему центру.
Задние колёса (шаблоны wheel_outer / wheel_inner, копии в wheels): обод с фестонами, гайки и шайбы, удлинитель вентиля с хомутами.
Заменяются только объекты этих узлов (общие сетки других деталей не трогаются). Проверки: место по неизменённым деталям,
соосность шпилек ступиц и гаек колёс. Части сцены с изменёнными деталями переписываются. Если дан второй путь — туда пишется
вырезка зоны левого заднего колеса для проверки пересечений (qa/inside_pts.py)."""
import bpy, os, sys, math
import numpy as np
from mathutils import Matrix, Vector
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
args = [a for a in args if a.endswith(".blend")]
src = args[0]; sub = args[1] if len(args) > 1 else None
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mlib import std_mats, B
import hd785_wheel as HW
import hd785_final_drive as FD
M = std_mats()
R_AX, RZ = 1.345, -2.10
RX = (1.75 - 0.446, 1.75 + 0.446)
T = Matrix.Translation(B(0, R_AX, RZ))
changed = set()
bpy.context.view_layer.update()


def key(o, nfig=3):
    p = o.name.split("@")
    p[-1] = p[-1].split(".")[0] if len(p) >= nfig else p[-1]
    return tuple(p[:nfig]) if len(p) >= nfig else tuple(q.split(".")[0] for q in p)


def vcenter(o, P=None):
    """Центр детали по вершинам (рамка bound_box после замены сетки не обновляется)."""
    co = np.array([v.co for v in o.data.vertices])
    c = Vector(((co.min(0) + co.max(0)) / 2).tolist())
    return np.array((P if P is not None else o.matrix_world) @ c)


def build(fn):
    tmp = bpy.data.collections.new("tmp_fix"); bpy.context.scene.collection.children.link(tmp)
    fn(tmp)
    return tmp


def drop(tmp):
    for o in list(tmp.objects):
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(tmp)


def match(news, olds, c_new, c_old, free_keys=(), tol=0.045):
    """[(новый, старый)] по ключу и ближайшему центру; free_keys — детали, переставленные на новое место (без допуска)."""
    out = []
    pool = {}
    for o in olds:
        pool.setdefault(key(o), []).append(o)
    for k in sorted({key(o) for o in news}):
        nl = [o for o in news if key(o) == k]; ol = pool.get(k, [])
        assert len(nl) == len(ol), ("число деталей", k, len(nl), len(ol))
        oc = np.array([c_old(o) for o in ol]); used = set()
        for nw in nl:
            d = np.linalg.norm(oc - c_new(nw), axis=1)
            i = next(int(i) for i in np.argsort(d) if int(i) not in used)
            used.add(i)
            assert k in free_keys or d[i] < tol, (nw.name, float(d[i]))
            out.append((nw, ol[i]))
    return out


# ================= бортовые редукторы
FD_FIGS = {f for v in FD.FIGS.values() for f in v}
fd_old = [o for o in bpy.data.objects if o.type == "MESH" and len(o.name.split("@")) >= 3 and key(o)[2] in FD_FIGS]
print("бортовые редукторы в сцене: деталей", len(fd_old))
FREE = {("cover", "561-22-72891", "F3500-011005"), ("bolt", "01010-61650", "F3500-011005"), ("washer", "01643-31645", "F3500-011005"),
        ("cover", "561-22-72891", "F3500-011011"), ("bolt", "01010-61650", "F3500-011011"), ("washer", "01643-31645", "F3500-011011")}
for sx in (1, -1):
    figs = set(FD.FIGS[sx])
    tmp = build(lambda c: FD.build_side(c, M, sx))
    news = list(tmp.objects)
    olds = [o for o in fd_old if key(o)[2] in figs]
    # место: неизменённая деталь (вал 561-22-72410) в сцене = T × свежая сборка
    o_sc = [o for o in olds if key(o)[:2] == ("shaft", "561-22-72410")][0]
    o_nw = [o for o in news if key(o)[:2] == ("shaft", "561-22-72410")][0]
    a = np.array([o_sc.matrix_world @ v.co for v in o_sc.data.vertices[:80]])
    b = np.array([T @ o_nw.matrix_world @ v.co for v in o_nw.data.vertices[:80]])
    err = float(np.abs(a - b).max()); print("борт", sx, "проверка места по валу, м:", err)
    assert err < 1e-5, err
    pairs = match(news, olds, lambda o: vcenter(o, T @ o.matrix_world), lambda o: vcenter(o), FREE)
    for nw, od in pairs:
        od.data = nw.data
        od.matrix_world = T @ nw.matrix_world
        od["mass"] = nw.get("mass", od.get("mass", 0.0))
        changed.add(od.name)
    print("борт", sx, "заменено деталей:", len(pairs))
    drop(tmp)


# ================= задние колёса
def wheel_place(u, rx):
    x = vcenter(u)[0]
    if x > 0:
        return Matrix.Translation(B(rx, R_AX, RZ))
    return Matrix.Translation(B(-rx, R_AX, RZ)) @ Matrix.Rotation(math.pi, 4, 'Z')


W = bpy.data.collections["wheels"]
XE = 0.892 + HW.XCAR[1] + 0.016
for cname, rx, fn in (("wheel_outer", RX[1], lambda c: (HW._rim_assy(c, M, 1, -HW.XB, -HW.XT, True),
                                                         HW._nuts(c, M, -HW.XB, None, "F3500-011004", painted=True))),
                      ("wheel_inner", RX[0], lambda c: (HW._rim_assy(c, M, -1, HW.XT, HW.XB, True),
                                                         HW._nuts(c, M, HW.XT, None, "F3500-011004", painted=True),
                                                         HW._inner_valve_ext(c, M, HW.VALVE_A, XE)))):
    WC = bpy.data.collections[cname]
    tmpl = list(WC.objects); tnames = {o.name for o in tmpl}
    tmp = build(fn)
    # место копий: неизменённое посадочное кольцо 561-30-11520
    bn = [o for o in tmp.objects if key(o, 2) == ("wheel_band", "561-30-11520")][0]
    bo = [o for o in tmpl if key(o, 2) == ("wheel_band", "561-30-11520")][0]
    cps = [u for u in W.objects if u.type == "MESH" and u.data is bo.data]
    assert len(cps) == 2, (cname, len(cps))
    for u in cps:
        a = np.array([u.matrix_world @ v.co for v in u.data.vertices[:60]])
        b = np.array([wheel_place(u, rx) @ bn.matrix_world @ v.co for v in bn.data.vertices[:60]])
        err = float(np.abs(a - b).max()); print(cname, "копия", u.name, "проверка места по посадочному кольцу, м:", err)
        assert err < 1e-5, err
    KW = {"wheel_rim", "wheel_nut", "wheel_nut_washer", "wheel_valve_extension", "wheel_valve_cushion", "wheel_valve_clip",
          "wheel_valve_clip_flat_washer", "wheel_valve_clip_washer", "wheel_valve_clip_bolt"}
    news = [o for o in tmp.objects if key(o, 2)[0] in KW]
    olds = [o for o in tmpl if key(o, 2)[0] in KW]

    def c_old(o):
        u0 = [u for u in W.objects if u.type == "MESH" and u.data is o.data][0]
        return vcenter(u0, wheel_place(u0, rx).inverted() @ u0.matrix_world)

    # ключ колёс — (метка, номер): у _mark номер без рисунка
    def k2(o): return key(o, 2)
    pool = {}
    for o in olds:
        pool.setdefault(k2(o), []).append(o)
    n = 0
    for k in sorted({k2(o) for o in news}):
        nl = [o for o in news if k2(o) == k]; ol = pool.get(k, [])
        assert len(nl) == len(ol), (cname, k, len(nl), len(ol))
        oc = np.array([c_old(o) for o in ol]); used = set()
        for nw in nl:
            d = np.linalg.norm(oc - vcenter(nw), axis=1)
            i = next(int(i) for i in np.argsort(d) if int(i) not in used); used.add(i)
            assert k[0] in ("wheel_valve_cushion", "wheel_valve_clip", "wheel_valve_clip_flat_washer", "wheel_valve_clip_washer",
                            "wheel_valve_clip_bolt") or d[i] < 0.03, (cname, nw.name, float(d[i]))
            od = ol[i]
            users = [u for u in bpy.data.objects if u.type == "MESH" and u.data is od.data and (u.name in tnames or u.name in W.objects)]
            for u in users:
                P = Matrix.Identity(4) if u.name in tnames else wheel_place(u, rx)
                u.data = nw.data
                u.matrix_world = P @ nw.matrix_world
                u["mass"] = nw.get("mass", u.get("mass", 0.0))
                changed.add(u.name); n += 1
    print(cname, "заменено пользователей сеток:", n)
    drop(tmp)

# ================= соосность: шпильки ступиц ↔ гайки колёс (мир), оба борта, оба колеса
bpy.context.view_layer.update()
ax = np.array(B(0, R_AX, RZ))


def centers(pred):
    out = []
    for o in bpy.data.objects:
        if o.type == "MESH" and pred(o) and not o.hide_render:
            out.append(vcenter(o))
    return np.array(out)


for sx in (1, -1):
    fig = FD.FIGS[sx][0]
    for snum, x0, x1 in (("569-22-72860", 1.25, 1.55), ("569-22-72850", 1.95, 2.30)):
        st = centers(lambda o: o.name.startswith("bolt@" + snum + "@" + fig))
        nu = centers(lambda o: o.name.startswith("wheel_nut@") and x0 < sx * vcenter(o)[0] < x1 and abs(vcenter(o)[1] - ax[1]) < 0.8)
        d = [np.min(np.linalg.norm(nu[:, 1:] - p[1:], axis=1)) for p in st]
        rr = np.hypot(st[:, 1] - ax[1], st[:, 2] - ax[2])
        print("СООСНОСТЬ борт %+d %s: шпилек %d, гаек %d, макс. смещение оси %.2f мм, R шпилек %.4f…%.4f"
              % (sx, snum, len(st), len(nu), 1000 * max(d), rr.min(), rr.max()))
        assert len(st) == 20 and len(nu) == 20 and max(d) < 0.0015

for me in [m for m in bpy.data.meshes if m.users == 0]:
    bpy.data.meshes.remove(me)
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
for pf in sorted(f for f in os.listdir(outdir) if f.endswith(".blend")):
    path = os.path.join(outdir, pf)
    with bpy.data.libraries.load(path) as (df, dt):
        names = list(df.objects)
    if changed & set(names):
        objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
        assert len(objs) == len(names), "%s: в сцене %d из %d" % (pf, len(objs), len(names))
        bpy.data.libraries.write(path, set(objs), compress=True)
        print("PART", pf, len(objs))
print("DONE", len(changed))

if sub:
    # вырезка: детали у левого заднего колеса (центр x > 1,0; до 0,9 м от оси моста) — для qa/inside_pts.py
    keep = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        c = vcenter(o)
        if c[0] > 1.0 and math.hypot(c[1] - ax[1], c[2] - ax[2]) < 0.9:
            keep.append(o)
    print("SUB деталей:", len(keep))
    bpy.data.libraries.write(sub, set(keep), compress=True)
    print("SUB", sub)
