"""Система охлаждения машины, партия 1 (радиатор 561-03-84301 с обвязкой C0110-019001…004, 011 и облицовка M3110) — прямо
в сцену собранного самосвала:  python3 add_cooling.py <show.blend>
1) рама (frame_weldment), отметка fr["cooling_v1"] — по docs/measure/cooling_C0110.md («Рама спереди — исправление»):
   внутренние полки стоек площадки сдвигаются на x 1,20 (оболочки целиком) и получают резьбу M16 под кронштейны 12; стенки
   стоек — от 1,212; верхние плиты стоек — заново (front_support.post_caps); бамперная балка между стойками — задняя стенка
   на z 4,85 (HF.BUMPER_ZM; под стойками — прежняя 4,50) с резьбой под лапы облицовки; вставки лонжеронов до неё по их
   наклону (HF.rail_insert); площадки пьедесталов.
   Оболочки опознаются по рамке ±1,5 мм; объём рамы сверяется до и после.
2) опора кабины на стойке (J3220-061003: вязкая опора, кронштейн, крепёж) — на +0,10 м по x (по середине новой плиты стойки);
3) коллекция cooling пересобирается из hd785_radiator + hd785_grille;
4) сцена сохраняется; части assets_src/hd785_scene: рама (part_18 / 19), опоры (part_29), part_39_cooling."""
import bpy, sys, os, bmesh, math
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mathutils import Vector
from mlib import std_mats
import hd785_frame as HF
import hd785_front_support as HFS
import hd785_radiator as RAD
import hd785_grille as GRL
from hd785_frame import _prism_xz, _circ

C = bpy.data.collections["chassis"]
fr = [o for o in C.objects if o.name.startswith("frame_weldment")][0]
assert abs(HF.POST_XI - RAD.X_POST) < 1e-9
assert abs(GRL.XF - HF.GUARD_FOOT_HOLES[0][0]) < 1e-9, ("лапы облицовки и резьба бампера не совпадают", GRL.XF)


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


def drill_shell(sub, holes):
    """Резьбовые отверстия в одной оболочке: holes — [(точка входа, ось внутрь, r, глубина)] (машинные)."""
    me = bpy.data.meshes.new("isl"); sub.to_mesh(me)
    o = bpy.data.objects.new("isl", me); bpy.context.scene.collection.objects.link(o)
    cut = bmesh.new()
    for p, a, r, L in holes:
        RAD.cyl(cut, p, a, r, L, 16)
    cme = bpy.data.meshes.new("cut"); bmesh.ops.recalc_face_normals(cut, faces=cut.faces[:]); cut.to_mesh(cme); cut.free()
    t = bpy.data.objects.new("cut", cme); bpy.context.scene.collection.objects.link(t)
    m = o.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = t
    v0 = HF._volume_of(o)
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(cme)
    out = bmesh.new(); out.from_mesh(new); bpy.data.meshes.remove(new)
    v1 = out.calc_volume()
    assert 0.95 * v0 < abs(v1) < v0, ("сверловка полки", v0, v1)
    return out


if not fr.get("cooling_v1"):
    bm = bmesh.new(); bm.from_mesh(fr.data); v0 = HF._volume(bm)
    keep = bmesh.new(); done = {"flange": 0, "web": 0, "cap": 0, "bumper": 0}
    for comp in shells(bm):
        xs = [q.co.x for q in comp]; zs = [-q.co.y for q in comp]; ys = [q.co.z for q in comp]
        s = 1 if min(xs) > 0 else -1
        sub = bmesh.new(); mp = {q: sub.verts.new(q.co) for q in comp}
        for f in set(f for q in comp for f in q.link_faces):
            sub.faces.new([mp[q] for q in f.verts])
        ax = [abs(x) for x in xs]
        if rng(ax, 1.000, 1.012) and rng(ys, 1.345, 3.020) and rng(zs, 4.2687, 4.870, 0.002):           # внутренняя полка стойки
            for v in sub.verts:
                v.co.x += s * (HF.POST_XI - 1.000)
            sub = drill_shell(sub, [(Vector((s * (HF.POST_XI - 0.002), y, z)), Vector((s, 0, 0)), 0.0051, 0.016) for z, y in HF.BR12_HOLES])
            done["flange"] += 1
        elif rng(ax, 1.012, 1.438) and rng(ys, 1.3424, 3.020) and rng(zs, 4.4912, 4.870, 0.002):       # стенка стойки
            for v in sub.verts:
                # 22.12.2026: вершины у внутренней кромки стенки не только на |x| 1,012 (у верхнего угла от сверловки — 1,018 / 1,031):
                # без сдвига грань торца стенки тянулась клином до |x| 1,02 в проход труб наддува (найдено проверкой трасс)
                if abs(v.co.x) < 1.10 - 1e-4:
                    v.co.x += s * (HF.POST_XI - 1.000); continue
                for a, b in ((1.10, 1.25), (1.24, 1.39)):
                    if abs(abs(v.co.x) - a) < 1e-4:
                        v.co.x = s * b; break
            done["web"] += 1
        elif rng(ax, 1.012, 1.438) and rng(ys, 2.970, 3.020) and rng(zs, 4.271, 4.495):                # верхняя плита стойки
            sub.free(); done["cap"] += 1; continue
        elif rng(xs, -1.45, 1.45) and ((rng(ys, 1.10, 1.345) and rng(zs, 4.50, 4.522)) or
                                       (rng(ys, 1.10, 1.122) and rng(zs, 4.522, 4.978)) or (rng(ys, 1.323, 1.345) and rng(zs, 4.522, 4.978))):
            sub.free(); done["bumper"] += 1; continue                                                      # бамперная балка: зад, низ, верх
        me = bpy.data.meshes.new("isl"); sub.to_mesh(me); sub.free(); keep.from_mesh(me); bpy.data.meshes.remove(me)
    bm.free()
    assert done == {"flange": 2, "web": 2, "cap": 2, "bumper": 3}, done
    HFS.post_caps(keep)
    z0, z1, y0, y1, hw = HF.BUMPER; W = HF.WALL; zm = HF.BUMPER_ZM
    HF.bumper_rear_wall(keep, zm, W, y0, y1)
    for sx in (1, -1):
        HF._box(keep, *sorted((sx * HF.POST_XI, sx * hw)), y0, y1, z0, z0 + W)
        HF._box(keep, *sorted((sx * HF.POST_XI, sx * (HF.POST_XI + W))), y0, y1, z0 + W, zm + W)
        HF._box(keep, *sorted((sx * HF.POST_XI, sx * hw)), y0, y0 + W, z0 + W, z1 - W)
        HF._box(keep, *sorted((sx * HF.POST_XI, sx * hw)), y1 - W, y1, z0 + W, z1 - W)
        HF.rail_insert(keep, sx, zm, W)
        px0, px1, py0, py1, pz0, pz1 = HF.PED_PAD
        _prism_xz(keep, [(sx * px0, pz0), (sx * px1, pz0), (sx * px1, pz1), (sx * px0, pz1)][::sx], py1 - W, py1,
                  [_circ(sx * hx_, hz_, 0.0072, 16)[::-1] for hx_, hz_ in HF.PED_HOLES])
        HF._box(keep, *sorted((sx * px0, sx * px1)), py0, py0 + W, pz0, pz1)
        HF._box(keep, *sorted((sx * (px1 - W), sx * px1)), py0 + W, py1 - W, pz0, pz1)
        HF._box(keep, *sorted((sx * px0, sx * (px1 - W))), py0 + W, py1 - W, pz0, pz0 + W)
    HF._box(keep, -HF.POST_XI, HF.POST_XI, y0, y0 + W, zm + W, z1 - W)
    _prism_xz(keep, [(-HF.POST_XI, zm + W), (HF.POST_XI, zm + W), (HF.POST_XI, z1 - W), (-HF.POST_XI, z1 - W)], y1 - W, y1,
              [_circ(x_, z_, 0.0072, 16)[::-1] for x_, z_ in HF.GUARD_FOOT_HOLES])
    v1 = HF._volume(keep); nb = sum(1 for e in keep.edges if not e.is_manifold)
    new = bpy.data.meshes.new(fr.data.name); keep.to_mesh(new); keep.free()
    for m in fr.data.materials:
        new.materials.append(m)
    for p in new.polygons:
        p.use_smooth = True
    old = fr.data; fr.data = new; bpy.data.meshes.remove(old)
    fr["cooling_v1"] = 1; fr["mass"] = float(fr["mass"] * v1 / v0)
    print("РАМА: объём %.4f → %.4f м³, оболочек изменено %s, рёбер не-многообразия %d" % (v0, v1, done, nb))
    assert 0.97 * v0 < v1 < 1.05 * v0
    # опора кабины на стойке рамы (J3220-061003) — по середине новой плиты
    n = 0
    for o in bpy.data.objects:
        if o.type == "MESH" and "@J3220-061003" in o.name:
            P = [o.matrix_world @ Vector(c) for c in o.bound_box]
            if min(p.x for p in P) > 1.05 and max(p.x for p in P) < 1.36 and min(p.z for p in P) > 2.85:
                o.location.x += HFS.POST_MOUNT[0] - 1.225; n += 1
    print("ОПОРА КАБИНЫ: сдвинуто деталей %d" % n)
    assert n >= 8, n

old = bpy.data.collections.get("cooling")
if old:
    for o in list(old.objects):
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(old)
K = bpy.data.collections.new("cooling"); bpy.context.scene.collection.children.link(K)
M = std_mats()
robjs = RAD.build_radiator(K, M)
gobjs = GRL.build_grille(K, M, robjs)
objs = robjs + gobjs
for o in objs:
    o["coll"] = "cooling"; o["hide"] = False
fan = [o for o in bpy.data.objects if o.name.startswith("fan_spider@600-645-7450")][0]
P = [fan.matrix_world @ v.co for v in fan.data.vertices]
yc = 0.5 * (min(p.z for p in P) + max(p.z for p in P)); xc = 0.5 * (min(p.x for p in P) + max(p.x for p in P))
assert abs(yc - RAD.YC) < 0.002 and abs(xc) < 0.002, ("ось вентилятора не совпадает с кольцом кожуха", xc, yc)
print("ADD cooling", len(objs), "кг %.0f" % sum(o.get("mass", 0.0) for o in objs))
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
L = sorted([o for o in C.objects if o.type == 'MESH' and not o.name.startswith(("fueltank", "hydtank"))], key=lambda o: o.name)
h = len(L) // 2
for k, part in ((18, L[:h]), (19, L[h:])):
    p = os.path.join(outdir, "part_%d_chassis.blend" % k); bpy.data.libraries.write(p, set(part), compress=True); print("PART", k, len(part))
FS = bpy.data.collections.get("front_support")
if FS:
    p = os.path.join(outdir, "part_29_front_support.blend"); bpy.data.libraries.write(p, set(o for o in FS.objects if o.type == "MESH"), compress=True)
    print("PART 29", len(FS.objects))
p = os.path.join(outdir, "part_39_cooling.blend"); bpy.data.libraries.write(p, set(objs), compress=True); print("PART 39", len(objs))
print("DONE")
