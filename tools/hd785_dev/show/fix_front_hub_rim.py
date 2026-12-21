"""Стык передней ступицы и обода по мануалу 9JY03184 (21.12.2026, заказчик IMG_2624; таблица — docs/measure/front_hub_561-27-71212.md).
  python3 fix_front_hub_rim.py <show.blend>
Перестраиваются (новая сетка и матрица, имя и место в коллекции — прежние): передний обод (диск с «ушками»), 20 гаек и 20 шайб
переднего колеса, вентиль переднего колеса; в узлах front_brakes_L / R — ступица, крышка, её болты, шайбы, пробка и кольца,
6 заглушек, 20 шпилек. Копии колёс в коллекции wheels — те же сетки, матрица = место копии × новая местная матрица.
Задние колёса не меняются. Части сцены с изменёнными деталями переписываются."""
import bpy, os, sys, math
import numpy as np
from mathutils import Matrix, Vector
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mlib import std_mats, B
import hd785_wheel as HW
import hd785_front_brakes as HFB
M = std_mats()
R_AX, FZ, FX = 1.345, 2.85, 4.325 / 2
changed = set()


def key(o):
    p = o.name.split("@")
    return (p[0], p[1] if len(p) > 1 else "")


def yz(o):
    """Центр рамки детали в плоскости колеса (Blender y, z) — в местной рамке объекта, без учёта места."""
    bb = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
    c = bb.mean(0)
    return np.array([c[1], c[2]])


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


def apply(new_objs, old_objs, place_of, keys):
    """Сопоставить новые детали старым по (метка, номер) и ближайшему центру в местной рамке узла; заменить сетку и матрицу у всех
    пользователей старой сетки. place_of(u) — матрица места пользователя u (мир ← местная рамка узла); у шаблонов колёс в
    коллекции wheel_front матрицы ненадёжны (перенос потерян), поэтому центр старой детали берётся по копии с известным местом."""
    n = 0
    pool = {}
    for o in old_objs:
        if key(o) in keys:
            pool.setdefault(key(o), []).append(o)
    for k, lst in pool.items():
        news = [o for o in new_objs if key(o) == k]
        assert len(news) <= len(lst), (k, len(news), len(lst))     # в узле могут быть такие же детали другой группы (кольцо 07002-52434 тормоза)
        def c_old(o):
            users = [u for u in bpy.data.objects if u.type == "MESH" and u.data is o.data]
            u0 = ([u for u in users if u.name not in WF_NAMES] or [o])[0]
            return yz_local(u0, place_of(u0) if u0.name not in WF_NAMES else Matrix.Identity(4))
        old_c = np.array([c_old(o) for o in lst])
        used = set()
        for nw in news:
            d = np.linalg.norm(old_c - yz(nw), axis=1)
            i = next(int(i) for i in np.argsort(d) if int(i) not in used)
            used.add(i)
            assert len(lst) == 1 or d[i] < 0.03, (nw.name, float(d[i]))     # одиночную деталь сопоставлять не с чем
            o = lst[i]
            users = [u for u in bpy.data.objects if u.type == "MESH" and u.data is o.data]
            for u in users:
                P = Matrix.Identity(4) if u.name in WF_NAMES else place_of(u)
                u.data = nw.data
                u.matrix_world = P @ nw.matrix_world
                u["mass"] = nw.get("mass", u.get("mass", 0.0))
                changed.add(u.name); n += 1
    return n


def yz_local(o, P):
    """Центр рамки детали в плоскости колеса в местной рамке узла (P — место)."""
    bb = np.array([P.inverted() @ o.matrix_world @ Vector(c) for c in o.bound_box])
    c = bb.mean(0)
    return np.array([c[1], c[2]])


def wheel_place(u):
    """Место копии переднего колеса (tc/scene.py place): левое — без разворота, правое — разворот на 180° вокруг вертикали."""
    bb = np.array([u.matrix_world @ Vector(c) for c in u.bound_box]); x = bb.mean(0)[0]
    if x > 0:
        return Matrix.Translation(B(FX, R_AX, FZ))
    return Matrix.Translation(B(-FX, R_AX, FZ)) @ Matrix.Rotation(math.pi, 4, 'Z')


# ---------------- переднее колесо (шаблон в коллекции wheel_front, копии — в wheels)
WF = bpy.data.collections["wheel_front"]
wf_old = list(WF.objects)
WF_NAMES = {o.name for o in wf_old}
# проверка места копий по неизменённой детали — посадочному кольцу 561-30-11521 (шаблон строится заново)
tmp = build(lambda c: HW._rim_assy(c, M, 1, HW.XT, HW.XB, False))
band_new = [o for o in tmp.objects if key(o)[0] == "wheel_band"][0]
band_old = [o for o in wf_old if key(o)[0] == "wheel_band"][0]
for u in [u for u in bpy.data.objects if u.type == "MESH" and u.data is band_old.data and u.name not in WF_NAMES]:
    a_ = np.array([u.matrix_world @ v.co for v in u.data.vertices[:60]])
    b_ = np.array([wheel_place(u) @ band_new.matrix_world @ v.co for v in band_new.data.vertices[:60]])
    err = float(np.abs(a_ - b_).max()); print("копия", u.name, "проверка места по посадочному кольцу, м:", err)
    assert err < 1e-5, err
drop(tmp)
tmp = build(lambda c: (HW._rim_assy(c, M, 1, HW.XT, HW.XB, False),
                       HW._nuts(c, M, HW.XT, None, "F4400-029014", painted=False, front=True),
                       HW._valve(c, M, HW.VALVE_A, -0.05, HW.VALVE_TIP_F, HW.VALVE_R_F, "561-30-81611", "561-30-81440", "S0110-008001")))
KW = {k for k in {key(o) for o in tmp.objects} if k[0] in ("wheel_rim", "wheel_nut", "wheel_nut_washer", "wheel_valve", "wheel_valve_seat",
                                                          "wheel_valve_core", "wheel_valve_cap")}
n = apply([o for o in tmp.objects if key(o) in KW], wf_old, wheel_place, KW)
print("WHEEL_FRONT заменено пользователей сеток:", n, sorted(KW))
drop(tmp)

# ---------------- ступицы L / R
HUB_KEYS = {("ступица", "561-27-71212"), ("крышка", "561-27-71220"), ("кольцо уплотнительное", "07000-55375"), ("пробка", "07044-12412"),
            ("кольцо уплотнительное", "07002-52434"), ("болт", "01010-61635"), ("шайба", "01643-31645"),
            ("заглушка (НЕТ номера, по фото)", "(без номера)"), ("шпилька", "561-27-71861")}
for s, cn in ((+1, "front_brakes_L"), (-1, "front_brakes_R")):
    FB = bpy.data.collections[cn]
    T = Matrix.Translation(B(s * FX, R_AX, FZ))
    fig = HFB.FIG_HUB[s]
    tmp = build(lambda c: (HFB.build_hub(c, s, M, fig), HFB.build_studs(c, s, M, fig)))
    # проверка места: неизменённая деталь (подшипник 561-27-71960) в сцене = T × свежая сборка
    o_sc = [o for o in FB.objects if key(o) == ("подшипник", "561-27-71960")][0]
    o_nw = [o for o in tmp.objects if key(o) == ("подшипник", "561-27-71960")][0]
    a = np.array([o_sc.matrix_world @ v.co for v in o_sc.data.vertices[:50]])
    b = np.array([T @ o_nw.matrix_world @ v.co for v in o_nw.data.vertices[:50]])
    err = float(np.abs(a - b).max()); print(cn, "проверка места по подшипнику, м:", err)
    assert err < 1e-5, err
    n = apply([o for o in tmp.objects if key(o) in HUB_KEYS], list(FB.objects), lambda o, T=T: T, HUB_KEYS)
    print(cn, "заменено:", n)
    drop(tmp)

# ---------------- проверка соосности: шпильки ↔ гайки в мировых координатах (оба передних колеса)
bpy.context.view_layer.update()          # рамки объектов (bound_box) после замены сеток обновляются только пересчётом сцены
def centers(prefix, xlim):
    out = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(prefix) and not o.hide_render:
            co = np.array([o.matrix_world @ v.co for v in o.data.vertices]); c = (co.min(0) + co.max(0)) / 2   # по вершинам, не по рамке
            if xlim(c[0]) and abs(c[1] + FZ) < 0.8:
                out.append(c)
    return np.array(out)
for side, xl in (("L", lambda x: x > 1.5), ("R", lambda x: x < -1.5)):
    st = centers("шпилька@", xl); nu = centers("wheel_nut@", xl)
    d = [np.min(np.linalg.norm(nu[:, 1:] - p[1:], axis=1)) for p in st]
    print("СООСНОСТЬ %s: шпилек %d, гаек %d, макс. смещение оси %.2f мм" % (side, len(st), len(nu), 1000 * max(d)))
    for nm_, arr in (("шпильки", st), ("гайки", nu)):
        rr = np.hypot(arr[:, 1] + FZ, arr[:, 2] - R_AX); aa = np.degrees(np.arctan2(arr[:, 2] - R_AX, -(arr[:, 1] + FZ))) % 360
        print("   %s r %.4f…%.4f  углы %s" % (nm_, rr.min(), rr.max(), np.round(np.sort(aa), 1)[:8]))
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
