"""Раскосы рамы Ø190 спереди — симметрично (заказчик 19.12.2026, IMG_2537). Правка сцены без пересборки шасси:
в сварной раме удаляются блок на правой стойке площадки и правая труба-раскос, вместо них ставится зеркало левых
(hd785_frame._brace(bm, -1)).   python3 patch_brace.py <show.blend>"""
import bpy, sys, os, bmesh
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
import hd785_frame as F
C = bpy.data.collections["chassis"]
fr = [o for o in C.objects if o.name.startswith("frame_weldment")][0]
assert not fr.get("brace_sym"), "уже сделано"
bm = bmesh.new(); bm.from_mesh(fr.data); v0 = bm.calc_volume(); seen = set(); keep = bmesh.new(); n = dict(head=0, tube=0); vdel = 0.0
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; comp = []; seen.add(v.index)
    while st:
        w = st.pop(); comp.append(w)
        for e in w.link_edges:
            u = e.other_vert(w)
            if u.index not in seen: seen.add(u.index); st.append(u)
    xs = [q.co.x for q in comp]; zs = [-q.co.y for q in comp]; ys = [q.co.z for q in comp]
    sub = bmesh.new(); mp = {q: sub.verts.new(q.co) for q in comp}
    for f in set(f for q in comp for f in q.link_faces): sub.faces.new([mp[q] for q in f.verts])
    kind = None
    if max(xs) < -0.95 and min(xs) > -1.25 and min(zs) > 4.25 and max(zs) < 4.85 and min(ys) > 2.40 and max(ys) < 2.90: kind = "head"
    elif max(xs) < -0.60 and min(xs) > -1.30 and min(zs) > 2.70 and max(zs) < 4.35 and min(ys) > 2.55 and max(ys) < 2.90 and max(zs) - min(zs) > 1.0: kind = "tube"
    if kind:
        n[kind] += 1; vdel += sub.calc_volume(); print("  DEL", kind, "x %.3f..%.3f z %.3f..%.3f y %.3f..%.3f" % (min(xs), max(xs), min(zs), max(zs), min(ys), max(ys))); sub.free(); continue
    me = bpy.data.meshes.new("isl"); sub.to_mesh(me); sub.free(); keep.from_mesh(me); bpy.data.meshes.remove(me)
bm.free(); print("FOUND", n)
assert n == dict(head=1, tube=1), "оболочки правого раскоса найдены не так, как ожидалось"
add = bmesh.new(); F._brace(add, -1); bmesh.ops.recalc_face_normals(add, faces=add.faces[:]); vadd = add.calc_volume()
am = bpy.data.meshes.new("add"); add.to_mesh(am); add.free(); keep.from_mesh(am); bpy.data.meshes.remove(am)
new = bpy.data.meshes.new(fr.data.name); keep.to_mesh(new); keep.free()
for m in fr.data.materials: new.materials.append(m)
old = fr.data; fr.data = new; bpy.data.meshes.remove(old)
b = bmesh.new(); b.from_mesh(fr.data); v1 = b.calc_volume(); b.free()
print("FRAME volume %.4f -> %.4f (удалено %.4f, добавлено %.4f)" % (v0, v1, vdel, vadd)); assert abs(v1 - (v0 - vdel + vadd)) < 0.002
fr["brace_sym"] = 1
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED")
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
L = sorted([o for o in C.objects if o.type == 'MESH' and not o.name.startswith(("fueltank", "hydtank"))], key=lambda o: o.name)
h = len(L) // 2
for k, part in ((18, L[:h]), (19, L[h:])):
    p = os.path.join(outdir, "part_%d_chassis.blend" % k); bpy.data.libraries.write(p, set(part), compress=True); print("PART", k, len(part))
print("DONE")
