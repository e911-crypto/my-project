"""Верхний узел цилиндров задней подвески — вилка в хвостовой отливке рамы (рис. 443, фото IMG_1593 / IMG_2536). Правка сцены
без пересборки шасси; геометрия берётся из hd785_frame.py (_tail_casting, _rail_tail_plates, susp_top_parts), так что сцена и
код совпадают.

  python3 patch_fork.py <show.blend>

В сварной раме (frame_weldment — набор оболочек): удаляются две висячие щёки старого узла (x 0,513 и 0,66), сплошная хвостовая
отливка, нижняя полка и задний торец наклонного короба; вместо них ставятся отливка-вилка (три призмы) и полка / торец с вырезом
под карман; внутренняя боковина короба строится заново с вырезом под проход пальца. В наружной боковине проход Ø110 сверлится. Старые палец, шайба, болт
и втулки заменяются новыми. Объём рамы печатается до и после; каждая булева операция проверяется по объёму оболочки.
"""
import bpy, sys, os, bmesh, math, re
from mathutils import Vector
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
import hd785_frame as F
C = bpy.data.collections["chassis"]
fr = [o for o in C.objects if o.name.startswith("frame_weldment")][0]
assert not fr.get("susp_fork_443"), "уже сделано"
Y0, Z0 = F.SUSP_T[1], F.SUSP_T[2]


def vol_me(me):
    b = bmesh.new(); b.from_mesh(me); v = b.calc_volume(); b.free(); return v


v0 = vol_me(fr.data)
bm = bmesh.new(); bm.from_mesh(fr.data); seen = set(); parts = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; comp = []; seen.add(v.index)
    while st:
        w = st.pop(); comp.append(w)
        for e in w.link_edges:
            u = e.other_vert(w)
            if u.index not in seen: seen.add(u.index); st.append(u)
    parts.append(comp)
print("ISLANDS", len(parts), "volume %.4f" % v0, flush=True)
keep = bmesh.new(); cnt = dict(cheek=0, cast=0, bottom=0, end=0, outer=0, inner=0); vdel = 0.0
near = lambda a, b, t=0.003: abs(a - b) < t
for comp in parts:
    xs = [q.co.x for q in comp]; zs = [-q.co.y for q in comp]; ys = [q.co.z for q in comp]
    sx = 1 if sum(xs) > 0 else -1; ax0, ax1 = min(abs(x) for x in xs), max(abs(x) for x in xs)
    zmin, zmax, ymin, ymax, nv = min(zs), max(zs), min(ys), max(ys), len(comp)
    sub = bmesh.new(); mp = {q: sub.verts.new(q.co) for q in comp}
    for f in set(f for q in comp for f in q.link_faces): sub.faces.new([mp[q] for q in f.verts])
    kind = None
    if ax1 - ax0 < 0.03 and 0.50 < ax0 and ax1 < 0.69 and ymin < Y0 < ymax and zmin < Z0 < zmax and zmax < -1.90 and zmin > -2.75: kind = "cheek"
    elif near(ax0, F.XI, 0.005) and near(ax1, F.XO, 0.005) and zmax < -2.25: kind = "cast"
    elif nv == 8 and near(ax0, F.XI + F.WALL) and near(ax1, F.XO - F.WALL) and zmin < -2.59 and zmax > 1.49 and min(y for y, z in zip(ys, zs) if z < -2.59) < 2.30: kind = "bottom"
    elif nv == 8 and near(ax0, F.XI + F.WALL) and near(ax1, F.XO - F.WALL) and zmin < -2.59 and zmax < -2.57: kind = "end"
    elif near(ax0, F.XO - F.WALL) and near(ax1, F.XO) and zmin < -2.59 and zmax > 1.49: kind = "outer"
    elif near(ax0, F.XI) and near(ax1, F.XI + F.WALL) and zmin < -2.59 and zmax > 1.49: kind = "inner"
    if kind: cnt[kind] += 1
    if kind in ("cheek", "cast", "bottom", "end", "inner"):     # внутренняя боковина строится заново (в ней только проход пальца и болт)
        vdel += sub.calc_volume(); sub.free(); continue
    if kind == "outer":                                              # в наружной боковине — отверстия баков из сцены: сверлится на месте
        r, yc = 0.0550, Y0
        xa = F.XO - F.WALL - 0.01
        me = bpy.data.meshes.new("isl"); sub.to_mesh(me); sub.free(); o = bpy.data.objects.new("isl", me); bpy.context.scene.collection.objects.link(o)
        cb = bmesh.new(); n = 40
        ra = [cb.verts.new(Vector((sx * xa, -Z0 + r * math.cos(2 * math.pi * k / n), yc + r * math.sin(2 * math.pi * k / n)))) for k in range(n)]
        rb = [cb.verts.new(Vector((sx * (xa + F.WALL + 0.02), q.co.y, q.co.z))) for q in ra]
        cb.faces.new(ra); cb.faces.new(rb[::-1])
        for k in range(n): cb.faces.new((ra[k], rb[k], rb[(k + 1) % n], ra[(k + 1) % n]))
        bmesh.ops.recalc_face_normals(cb, faces=cb.faces[:])
        cm = bpy.data.meshes.new("cut"); cb.to_mesh(cm); cb.free(); co = bpy.data.objects.new("cut", cm); bpy.context.scene.collection.objects.link(co)
        va = vol_me(o.data); m = o.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = co
        new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.remove(m)
        vb = vol_me(new); want = math.pi * r * r * F.WALL
        print("  DRILL %s side %+d: %.6f -> %.6f (убрано %.1f см3, ожидалось %.1f)" % (kind, sx, va, vb, (va - vb) * 1e6, want * 1e6), flush=True)
        # проход пальца у нижнего заднего угла боковины выходит за её край (низ короба y 2,197, торец z −2,60): убирается ≈ 2/3 круга
        assert 0.5 * want < va - vb < 1.02 * want, "сверление изменило объём не так, как ожидалось"
        keep.from_mesh(new)
        for d_ in (new, cm): bpy.data.meshes.remove(d_)
        bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
        continue
    me = bpy.data.meshes.new("isl"); sub.to_mesh(me); sub.free(); keep.from_mesh(me); bpy.data.meshes.remove(me)
bm.free()
print("FOUND", cnt, "removed volume %.4f" % vdel, flush=True)
assert cnt == dict(cheek=4, cast=2, bottom=2, end=2, outer=2, inner=2), "оболочки рамы найдены не так, как ожидалось"
add = bmesh.new()
for sx in (1, -1):
    F._tail_casting(add, sx)
    x0, x1 = sorted((sx * F.XI, sx * F.XO)); F._rail_tail_plates(add, x0, x1)
    xa, xb = sorted((sx * F.XI, sx * (F.XI + F.WALL))); F._rail_side(add, xa, xb, [(Z0, Y0 + 0.085, 0.0075)])
bmesh.ops.recalc_face_normals(add, faces=add.faces[:])
vadd = add.calc_volume(); am = bpy.data.meshes.new("add"); add.to_mesh(am); add.free(); keep.from_mesh(am); bpy.data.meshes.remove(am)
new = bpy.data.meshes.new(fr.data.name); keep.to_mesh(new); keep.free()
for m in fr.data.materials: new.materials.append(m)
old = fr.data; fr.data = new; bpy.data.meshes.remove(old)
v1 = vol_me(fr.data); print("FRAME volume %.4f -> %.4f (удалено %.4f, добавлено %.4f)" % (v0, v1, vdel, vadd), flush=True)
assert abs(v1 - (v0 - vdel + vadd)) < 0.002 and v1 > 1.20, "объём рамы не сходится"
fr["susp_fork_443"] = 1
# палец, шайба, болт, втулки
nums = ("561-52-81211", "569-40-61710", "01010-81425", "561-52-8A180"); oldn = {}; mat = None; dele = []
for o in list(C.objects):
    if o.type != 'MESH' or "J3100-118003" not in o.name or not any(k in o.name for k in nums): continue
    P = [o.matrix_world @ Vector(q) for q in o.bound_box]; c = sum(P, Vector()) / 8
    if 0.45 < abs(c.x) < 0.72 and abs(c.z - Y0) < 0.13 and abs(-c.y - Z0) < 0.13:
        k = [k for k in nums if k in o.name][0]; oldn[k] = re.sub(r"\.\d{3}$", "", o.name); mat = mat or o.data.materials[0]; dele.append(o)
print("OLD PIN PARTS", len(dele), sorted(oldn.values()), flush=True)
assert len(dele) == 10 and len(oldn) == 4
for o in dele:
    me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
n = 0
for sx in (1, -1):
    for num, b in F.susp_top_parts(sx):
        o = F._obj(C, {"steel": mat}, oldn[num], b, "steel", F.STEEL, True); o["coll"] = "chassis"; o["hide"] = False; n += 1
print("NEW PIN PARTS", n, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src, flush=True)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
L = sorted([o for o in C.objects if o.type == 'MESH' and not o.name.startswith(("fueltank", "hydtank"))], key=lambda o: o.name)
h = len(L) // 2
for k, part in ((18, L[:h]), (19, L[h:])):
    p = os.path.join(outdir, "part_%d_chassis.blend" % k); bpy.data.libraries.write(p, set(part), compress=True)
    print("PART", k, len(part), "%.1f MB" % (os.path.getsize(p) / 1048576))
print("DONE")
