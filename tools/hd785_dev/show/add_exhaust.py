"""Выпуск газа HD785-7 (tools/blender/hd785_exhaust_pipe.py) — прямо в сцену собранного самосвала.
  python3 add_exhaust.py <show.blend>
Перед ним — add_deck.py (опора палубы R.H. 561-46-81795: фланец «П», длинная прорезь, резьба М12 под плиту трубы 1).
1) рама (frame_weldment), отметка fr["exhaust_v1"]: в стенках правой башни — отверстие Ø248 (булево по двум оболочкам стенок);
   передняя стенка и нижняя полка верхней поперечины заменяются листами с окном под ноги тройника; правый фланец поперечины —
   буквой «П» (замена оболочки). Оболочки опознаются по рамке ±1,5 мм; объём и замкнутость проверяются до и после.
2) коллекция exhaust пересобирается из модуля;
3) сцена сохраняется; части assets_src/hd785_scene: рама (part_18 / 19), part_38_exhaust."""
import bpy, sys, os, bmesh, math
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mathutils import Vector
from mlib import std_mats
import hd785_frame as HF
import hd785_exhaust_pipe as EXP
from hd785_frame import _bl, _prism_zy, _prism_uv, _prism_xz, _circ

C = bpy.data.collections["chassis"]
fr = [o for o in C.objects if o.name.startswith("frame_weldment")][0]
assert tuple(round(v, 3) for v in EXP.beam_window()) == HF.EXH_WIN, ("окно поперечины в модуле рамы не совпадает с модулем выпуска",
                                                                  EXP.beam_window(), HF.EXH_WIN)
assert abs(EXP.YA - HF.EXH_HOLE[1]) < 1e-6 and abs(EXP.ZA - HF.EXH_HOLE[0]) < 1e-6


def rng(c, lo, hi, tol=0.0015):
    return abs(min(c) - lo) < tol and abs(max(c) - hi) < tol


def shells(bm):
    seen, out = set(), []
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        if v.index in seen:
            continue
        st, comp = [v], []
        seen.add(v.index)
        while st:
            w = st.pop(); comp.append(w)
            for e in w.link_edges:
                u = e.other_vert(w)
                if u.index not in seen:
                    seen.add(u.index); st.append(u)
        out.append(comp)
    return out


def drill_cyl(bm_shell_verts, bm):
    """Булево вычитание цилиндра отверстия из одной оболочки (через временные объекты)."""
    sub = bmesh.new(); mp = {q: sub.verts.new(q.co) for q in bm_shell_verts}
    for f in set(f for q in bm_shell_verts for f in q.link_faces):
        sub.faces.new([mp[q] for q in f.verts])
    me = bpy.data.meshes.new("isl"); sub.to_mesh(me); sub.free()
    o = bpy.data.objects.new("isl", me); bpy.context.scene.collection.objects.link(o)
    z, y, r = HF.EXH_HOLE
    cb = bmesh.new()
    HF._rev(cb, Vector((-0.65, y, z)), Vector((-1, 0, 0)), [(0.0001, 0.0), (r, 0.0), (r, 0.26), (0.0001, 0.26)], 24)
    cme = bpy.data.meshes.new("cut"); cb.to_mesh(cme); cb.free()
    t = bpy.data.objects.new("cut", cme); bpy.context.scene.collection.objects.link(t)
    m = o.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = t
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(cme)
    return new


assert [tuple(round(v, 3) for v in p) for p in EXP.wall_holes()] == HF.EXH_WALL_HOLES, (EXP.wall_holes(), HF.EXH_WALL_HOLES)
if True:                       # листы поперечины и фланец заменяются при каждом запуске (по рамке); стенки башни сверлятся один раз
    bm = bmesh.new(); bm.from_mesh(fr.data); v0 = bm.calc_volume()
    z0, z1, y0, y1 = HF.TOP_CROSS; W = HF.WALL; XI = HF.XI
    kill, drill, found = [], [], {"front": 0, "bottom": 0, "flange": 0, "post": 0}
    for comp in shells(bm):
        xs = [q.co.x for q in comp]; zs = [-q.co.y for q in comp]; ys = [q.co.z for q in comp]
        if rng(xs, -XI, XI) and rng(ys, y0, y1) and rng(zs, z1 - W, z1):
            kill.append(comp); found["front"] += 1
        elif rng(xs, -XI, XI) and rng(ys, y0, y0 + W) and rng(zs, z0 + W, z1 - W):
            kill.append(comp); found["bottom"] += 1
        elif rng(xs, -1.155, -1.13) and rng(ys, HF.TOP_CROSS[2] + 0.0055, HF.TOP_CROSS[3] - 0.0045, 0.003) and rng(zs, 1.7825, 2.2125, 0.003):
            kill.append(comp); found["flange"] += 1
        elif (rng(xs, -0.89, -0.868) or rng(xs, -0.692, -0.67)) and min(ys) < 2.80 and max(ys) > 3.04 and min(zs) < 1.87 and max(zs) > 2.13:
            found["post"] += 1
            if not fr.get("exhaust_v1"):
                drill.append(comp)
    print("оболочки:", found)
    assert found == {"front": 1, "bottom": 1, "flange": 1, "post": 2}, "оболочки рамы опознаны не так, как ожидалось"
    drilled = [drill_cyl(c, bm) for c in drill]
    for comp in kill + drill:
        bmesh.ops.delete(bm, geom=list({f for q in comp for f in q.link_faces}), context="FACES")
        bmesh.ops.delete(bm, geom=[q for q in comp if q.is_valid], context="VERTS")
    for me in drilled:
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    # новые листы поперечины с окном под ноги тройника и правый фланец «П»
    wx0, wx1, wyt, wzb = HF.EXH_WIN
    _prism_uv(bm, (0.0, 0.0, z1 - W), (1, 0, 0), (0, 1, 0), (0, 0, 1),
              [(-XI, y0), (wx0, y0), (wx0, wyt), (wx1, wyt), (wx1, y0), (XI, y0), (XI, y1), (-XI, y1)], W,
              [_circ(a, b, 0.0051, 12)[::-1] for a, b in HF.EXH_WALL_HOLES])     # резьба М12: рамка 2 (×4) и кронштейн 10 (×2)
    _prism_xz(bm, [(-XI, z0 + W), (XI, z0 + W), (XI, z1 - W), (wx1, z1 - W), (wx1, wzb), (wx0, wzb), (wx0, z1 - W), (-XI, z1 - W)], y0, y0 + W)
    zc, yc = (z0 + z1) / 2, (y0 + y1) / 2
    pw, pt = HF.EXH_PI
    outl_pi = [(zc - 0.215, yc - 0.215), (zc - pw, yc - 0.215), (zc - pw, pt), (zc + pw, pt), (zc + pw, yc - 0.215), (zc + 0.215, yc - 0.215),
               (zc + 0.215, yc + 0.215), (zc - 0.215, yc + 0.215)]
    hs7 = [(zc + dz, yc + dy) for dz, dy in ((-0.17, 0.185), (0.0, 0.185), (0.17, 0.185), (-0.185, 0.0), (0.185, 0.0), (-0.17, -0.185), (0.17, -0.185))]
    _prism_zy(bm, outl_pi, -1.155, -1.13, [_circ(a, b, 0.00775, 12)[::-1] for a, b in hs7])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    v1 = bm.calc_volume(); nb = sum(1 for e in bm.edges if not e.is_manifold)
    print("РАМА (выпуск): объём %.4f -> %.4f м3, незамкнутых рёбер %d" % (v0, v1, nb))
    assert nb == 0 and -1e-6 <= v0 - v1 < 0.02, "объём или замкнутость рамы после правки — не как ожидалось"
    bm.to_mesh(fr.data); bm.free(); fr.data.update()
    fr["exhaust_v1"] = 1

# кузов: прежний короб входа выхлопа body_front_exbox (одна оболочка body_struct x −2,575…−2,23, y 3,457…3,887) — заменён коробом
# 561-74-80100 приёмника (hd785_exhaust_pipe.receiver); удаляется один раз (отметка exbox_moved), объём сверяется
BS = [o for o in bpy.data.objects if o.name.startswith("body_struct@")][0]
if not BS.get("exbox_moved"):
    bm = bmesh.new(); bm.from_mesh(BS.data); bm.verts.ensure_lookup_table(); mw = BS.matrix_world
    v0 = bm.calc_volume(); nb0 = sum(1 for e in bm.edges if not e.is_manifold); seen = set(); kill = []
    for v in bm.verts:
        if v.index in seen:
            continue
        st, comp = [v], []; seen.add(v.index)
        while st:
            a = st.pop(); comp.append(a)
            for e in a.link_edges:
                b_ = e.other_vert(a)
                if b_.index not in seen:
                    seen.add(b_.index); st.append(b_)
        W = [mw @ q.co for q in comp]
        lo = (min(w.x for w in W), min(w.z for w in W), min(-w.y for w in W)); hi = (max(w.x for w in W), max(w.z for w in W), max(-w.y for w in W))
        if all(abs(a_ - b_) < 0.004 for a_, b_ in zip(lo + hi, (-2.575, 3.457, 1.135, -2.230, 3.887, 1.707))):
            kill += comp
    assert 0 < len(kill) < 400, ("короб входа выхлопа в кузове не опознан", len(kill))
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    v1 = bm.calc_volume(); nb = sum(1 for e in bm.edges if not e.is_manifold)
    print("КУЗОВ: удалён короб входа выхлопа (%d вершин), объём %.4f -> %.4f м3, незамкнутых рёбер %d -> %d" % (len(kill), v0, v1, nb0, nb))
    assert nb == nb0 and 0 < v0 - v1 < 0.05
    bm.to_mesh(BS.data); bm.free(); BS.data.update(); BS["exbox_moved"] = 1

# кузов: торец нижнего скоса короба верхнего пояса у передней кромки (оба борта) — в одной плоскости с лицом передней стойки,
# тёмный треугольник на рендере (IMG_2640 / IMG_2641). Вершины торца скоса ниже лица пояса (y < 3,92) утапливаются на 4 мм назад
# (как в hd785_body_build: body_relief_top). Отметка belt_front_fix.
if not BS.get("belt_front_fix"):
    zf_ = lambda y_: 1.00 + 0.94 * (y_ - 2.60) / 1.695
    mw = BS.matrix_world; mi = mw.inverted(); moved = 0
    for v in BS.data.vertices:
        w = mw @ v.co; x_, y_, z_ = w.x, w.z, -w.y
        if 2.578 < abs(x_) < 2.600 and 3.846 < y_ < 3.918 and abs(z_ - zf_(y_)) < 0.0035:
            v.co = mi @ (w + Vector((0.0, 0.004, 0.0))); moved += 1
    print("КУЗОВ: торец скоса пояса у передней кромки утоплен на 4 мм, вершин %d" % moved)
    assert 4 <= moved <= 60
    BS.data.update(); BS["belt_front_fix"] = 1

old = bpy.data.collections.get("exhaust")
if old:
    for o in list(old.objects):
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(old)
K = bpy.data.collections.new("exhaust"); bpy.context.scene.collection.children.link(K)
objs = EXP.build_exhaust(K, std_mats())
for o in objs:
    o["coll"] = "exhaust"; o["hide"] = False
print("ADD exhaust", len(objs))
# приёмник на кузове (T3410-002001) — в коллекции body_exhaust внутри body: поднимается вместе с кузовом (raise_body.py)
BK = bpy.data.collections["body"]
oldr = bpy.data.collections.get("body_exhaust")
if oldr:
    for o in list(oldr.objects):
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(oldr)
KR = bpy.data.collections.new("body_exhaust"); BK.children.link(KR)
robjs = EXP.receiver(KR, std_mats())
for o in robjs:
    o["coll"] = "body_exhaust"; o["hide"] = False
print("ADD body_exhaust", len(robjs))
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
L = sorted([o for o in C.objects if o.type == 'MESH' and not o.name.startswith(("fueltank", "hydtank"))], key=lambda o: o.name)
h = len(L) // 2
for k, part in ((18, L[:h]), (19, L[h:])):
    p = os.path.join(outdir, "part_%d_chassis.blend" % k); bpy.data.libraries.write(p, set(part), compress=True); print("PART", k, len(part))
p = os.path.join(outdir, "part_38_exhaust.blend"); bpy.data.libraries.write(p, set(objs) | set(robjs), compress=True); print("PART 38", len(objs) + len(robjs))
print("DONE")
