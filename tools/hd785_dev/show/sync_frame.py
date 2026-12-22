"""Привести сварную раму сцены к модулю hd785_frame (22.12.2026) — по листам: python3 sync_frame.py <show.blend> <new_frame.blend> [--check]
Шаг 1 (build): python3 sync_frame.py build <new_frame.blend> — рама из модуля с бампером hd785_exterior в пустом файле.
Шаг 2: функция sync(fr, new) — листы (оболочки), рамки которых есть и там, и там (±2,5 мм), остаются из сцены: в них просверлены отверстия под
баки и другие узлы; лишние листы сцены удаляются, недостающие добавляются из модуля. Вызывается из set_engine_pose.py."""
import os
import sys

import bpy
import bmesh
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
TOL = 0.0025


def shells(bm):
    bm.verts.ensure_lookup_table(); seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); comp = []
        while st:
            w = st.pop(); comp.append(w)
            for e in w.link_edges:
                u = e.other_vert(w)
                if u.index not in seen: seen.add(u.index); st.append(u)
        P = np.array([(c.co.x, c.co.z, -c.co.y) for c in comp]); out.append((np.concatenate([P.min(0), P.max(0)]), comp))
    return out


def build(path):
    os.environ["NORENDER"] = "1"
    import hd785_frame as F
    import hd785_exterior as E
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm = bmesh.new(); F._weldment(bm); me = bpy.data.meshes.new("frame_new"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("frame_new", me); bpy.context.scene.collection.objects.link(o)
    v0, v1, n = E.patch_bumper(o); print("бампер: листов заменено %d, объём %.4f → %.4f" % (n, v0, v1))
    import hd785_front_support as FS
    b = bmesh.new(); b.from_mesh(o.data)
    print("рама модуля: листов %d, открытых рёбер %d" % (len(shells(b)), sum(not e.is_manifold for e in b.edges))); FS.post_caps(b); b.to_mesh(o.data); b.free()
    bpy.ops.wm.save_as_mainfile(filepath=path)


def sync(fr, new, verbose=True):
    from hd785_frame import _volume
    A = bmesh.new(); A.from_mesh(fr.data); B = bmesh.new(); B.from_mesh(new.data)
    v0 = _volume(A); SA, SB = shells(A), shells(B); KA, KB = np.array([k for k, _ in SA]), np.array([k for k, _ in SB])
    D = np.abs(KA[:, None] - KB[None]).max(2)
    drop = [i for i in range(len(SA)) if D[i].min() > TOL]; add = [j for j in range(len(SB)) if D[:, j].min() > TOL]
    f = lambda k: "x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f" % (k[0], k[3], k[1], k[4], k[2], k[5])
    if verbose:
        for i in drop: print("  − ", f(KA[i]), len(SA[i][1]))
        for j in add: print("  + ", f(KB[j]), len(SB[j][1]))
    kill = [v for i in drop for v in SA[i][1]]; keep = {v for j in add for v in SB[j][1]}
    bmesh.ops.delete(A, geom=kill, context='VERTS'); bmesh.ops.delete(B, geom=[v for v in B.verts if v not in keep], context='VERTS')
    bmesh.ops.recalc_face_normals(B, faces=B.faces[:])
    me = bpy.data.meshes.new("tmp"); B.to_mesh(me); B.free(); A.from_mesh(me); bpy.data.meshes.remove(me)
    v1 = _volume(A); op = sum(not e.is_manifold for e in A.edges); A.to_mesh(fr.data); A.free(); fr.data.update()
    fr["mass"] = float(fr["mass"] * v1 / v0); print("рама: листов убрано %d, добавлено %d, объём %.4f → %.4f м³, открытых рёбер %d" % (len(drop), len(add), v0, v1, op))
    return len(drop), len(add), v0, v1


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "build":
        build(a[1])
    else:
        with bpy.data.libraries.load(a[0]) as (s, d): d.objects = [n for n in s.objects if n.startswith("frame_weldment")]
        with bpy.data.libraries.load(a[1]) as (s, d2): d2.objects = ["frame_new"]
        sync(d.objects[0], d2.objects[0])
