"""Индивидуальный серийный номер на каждой из 6 шин и литые надписи, посаженные на боковину (21.12.2026; заказчик: «где на шинах
индивидуальный серийный номер?», IMG_2625 «надписи будто в воздухе подвисли», IMG_2626 «тут стёрто»).
  python3 fix_tire_serials.py build <tires.blend>             — шаг 1: 6 шин с номерами + шина без номера в пустом файле (≈ 40 с)
  python3 fix_tire_serials.py <show.blend> <tires.blend>      — шаг 2: подставить готовые сетки в сцену
Сборка шины внутри сцены из ~9 000 деталей шла ≈ 5 мин на шину (каждая буква — операция над сценой), поэтому шины строятся отдельно.
Сцена строилась одним шаблоном колеса на тип (tc/scene.py: build_wheel без pos), все шины были копиями одной сетки без номера.
Теперь у каждой копии в коллекции wheels своя сетка шины с номером hd785_wheel.serial_for(позиция) на обеих боковинах; шаблоны
(скрыты) — шина без номера. Место копии — как в tc/scene.py place(): перенос в (x, R, z), правые колёса развёрнуты на 180° вокруг
вертикали; проверка места — рамка старой сетки в осях колеса совпадает с рамкой новой."""
import bpy, os, sys, math
import numpy as np
from mathutils import Matrix, Vector
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender"))
R_AX, FZ, RZ, FX = 1.345, 2.85, -2.10, 4.325 / 2
TW = 0.749
RX = (1.75 - 0.446, 1.75 + 0.446)
SLOTS = {("F", +1): ("F-L", FX, FZ), ("F", -1): ("F-R", FX, FZ), ("RI", +1): ("RI-L", RX[0], RZ), ("RI", -1): ("RI-R", RX[0], RZ),
         ("RO", +1): ("RO-L", RX[1], RZ), ("RO", -1): ("RO-R", RX[1], RZ)}
POSS = [p for p, _, _ in SLOTS.values()]

if sys.argv[-2] == "build":
    out = sys.argv[-1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from mlib import std_mats, collection
    import hd785_wheel as HW
    M = std_mats(); c = collection("tires")
    for pos in POSS + [None]:
        before = set(c.objects)
        HW._tire(c, M, R_AX, TW, serial=HW.serial_for(pos) if pos else None)
        nw = [t for t in c.objects if t not in before and t.name.startswith("wheel_tire")][0]
        nw.name = "TIRE_%s" % (pos or "TEMPLATE")
        if pos:
            nw["serial"] = HW.serial_for(pos); nw["tire_pos"] = pos
        assert nw.matrix_world == Matrix.Identity(4), nw.matrix_world
        print("BUILT", nw.name, nw.get("serial", "—"), "граней", len(nw.data.polygons), flush=True)
    for o in list(bpy.data.objects):
        if not o.name.startswith("TIRE_"):
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=out); print("SAVED", out)
    sys.exit(0)

src, lib = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mlib import B
with bpy.data.libraries.load(lib, link=False) as (df, dt):
    dt.objects = [n for n in df.objects if n.startswith("TIRE_")]
NEW = {o.name[5:]: o for o in dt.objects}
assert sorted(NEW) == sorted(POSS + ["TEMPLATE"]), sorted(NEW)


def world_co(o):
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    m = np.array(o.matrix_world); return co @ m[:3, :3].T + m[:3, 3]


def slot_of(o):
    w = world_co(o); c = (w.min(0) + w.max(0)) / 2
    s = 1 if c[0] > 0 else -1
    if abs(c[1] + FZ) < 0.6:
        return ("F", s)
    assert abs(c[1] + RZ) < 0.6, (o.name, c)
    return ("RI", s) if abs(abs(c[0]) - RX[0]) < abs(abs(c[0]) - RX[1]) else ("RO", s)


def place(x, z, s):
    m = Matrix.Translation(B(s * x, R_AX, z))
    return m @ Matrix.Rotation(math.pi, 4, 'Z') if s < 0 else m


ref = NEW["TEMPLATE"]
ref_co = np.array([v.co for v in ref.data.vertices])              # местные оси колеса (матрица шины — единичная)
W = bpy.data.collections["wheels"]
tires = [o for o in W.objects if o.type == "MESH" and o.name.startswith("wheel_tire@")]
assert len(tires) == 6, [o.name for o in tires]
done = {}
for o in tires:
    k = slot_of(o)
    pos, x, z = SLOTS[k]
    P = place(x, z, k[1])
    old = world_co(o)
    Pi = np.array(P.inverted())
    old_loc = old @ Pi[:3, :3].T + Pi[:3, 3]                     # старая шина в местных осях колеса
    lo_o, hi_o, lo_r, hi_r = old_loc.min(0), old_loc.max(0), ref_co.min(0), ref_co.max(0)
    err = float(max(np.abs(lo_o - lo_r).max(), np.abs(hi_o - hi_r).max()))
    print("%-34s %-5s рамка в осях колеса: старая %s…%s, новая %s…%s, расхождение %.4f м"
          % (o.name, pos, np.round(lo_o, 3), np.round(hi_o, 3), np.round(lo_r, 3), np.round(hi_r, 3), err), flush=True)
    assert err < 2e-3, err                                         # профиль боковины уточнён (пояс под надписями), рамка та же
    nw = NEW[pos]
    o.data = nw.data
    o.matrix_world = P
    o["mass"] = nw["mass"]; o["serial"] = nw["serial"]; o["tire_pos"] = pos
    done[pos] = o.name
names_tmpl = set()
for cn in ("wheel_front", "wheel_outer", "wheel_inner"):            # шаблоны (скрыты): та же шина без номера, посаженные надписи
    for o in [o for o in bpy.data.collections[cn].objects if o.name.startswith("wheel_tire@")]:
        o.data = ref.data; o.matrix_world = Matrix.Identity(4); o["mass"] = ref["mass"]
        names_tmpl.add(o.name)
        print("шаблон", cn, o.name, "граней", len(o.data.polygons))
for t in list(dt.objects):
    bpy.data.objects.remove(t, do_unlink=True)
assert sorted(done) == sorted(POSS), done
bpy.context.view_layer.update()
for o in tires:                                                   # шина на своём месте после замены (по вершинам, не по рамке)
    w = world_co(o); c = (w.min(0) + w.max(0)) / 2
    print("  %-5s %s  центр (%.3f, %.3f, %.3f)  низ z %.3f  граней %d" % (o["tire_pos"], o["serial"], c[0], c[1], c[2], w[:, 2].min(), len(o.data.polygons)))
for me in [m for m in bpy.data.meshes if m.users == 0]:
    bpy.data.meshes.remove(me)
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
names_changed = {o.name for o in tires} | names_tmpl
for pf in sorted(f for f in os.listdir(outdir) if f.endswith(".blend")):
    path = os.path.join(outdir, pf)
    with bpy.data.libraries.load(path) as (df, dt2):
        names = list(df.objects)
    if names_changed & set(names):
        objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
        assert len(objs) == len(names), "%s: в сцене %d из %d" % (pf, len(objs), len(names))
        bpy.data.libraries.write(path, set(objs), compress=True)
        print("PART", pf, len(objs))
print("DONE", len(done))
