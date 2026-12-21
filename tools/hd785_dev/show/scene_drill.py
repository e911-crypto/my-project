"""Сверловка готовых деталей сцены самосвала по оболочкам (общая часть сценариев add_*.py).
Деталь — набор оболочек: сверлится каждая оболочка отдельно и только та, через которую проходит отверстие (19.12.2026 булева
операция по всей сетке рамы съела левый лонжерон); объём до и после сверяется с ожидаемым."""
import bpy
import bmesh
from mathutils import Vector
import hd785_frame as HF


def mach(p):
    """Мир Blender (X, Y, Z) → машинные (x, y, z) = (X, Z, −Y) для HF._drill."""
    return Vector((float(p[0]), float(p[2]), -float(p[1])))


def make_single(o):
    """Перед правкой сетки готовой детали: своя сетка в мировых осях (после dedup_meshes сетка может быть общей с другими
    деталями, а положение — в матрице)."""
    import mathutils
    if o.data.users > 1 or o.matrix_world != mathutils.Matrix.Identity(4):
        me = o.data.copy(); me.transform(o.matrix_world); o.data = me; o.matrix_world = mathutils.Matrix.Identity(4)


def drill_islands(fr, holes):
    """Деталь — набор оболочек: сверлится каждая оболочка отдельно и только та, через которую проходит отверстие
    (булева операция по всей сетке рамы съела левый лонжерон 19.12.2026)."""
    make_single(fr)
    bm = bmesh.new(); bm.from_mesh(fr.data); seen = set(); objs = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            w = st.pop(); comp.append(w)
            for e in w.link_edges:
                u = e.other_vert(w)
                if u.index not in seen: seen.add(u.index); st.append(u)
        lo = [min(q.co[i] for q in comp) - 0.002 for i in range(3)]; hi = [max(q.co[i] for q in comp) + 0.002 for i in range(3)]
        hit = [h for h in holes if any(all(lo[i] <= q[i] <= hi[i] for i in range(3)) for q in (HF._bl(h[0] + h[1] * t) for t in (0.003, h[3] * 0.5, h[3] - 0.003)))]
        sub = bmesh.new(); mp = {q: sub.verts.new(q.co) for q in comp}
        for f in set(f for q in comp for f in q.link_faces): sub.faces.new([mp[q] for q in f.verts])
        me = bpy.data.meshes.new("isl"); sub.to_mesh(me); sub.free()
        o = bpy.data.objects.new("isl", me); bpy.context.scene.collection.objects.link(o); objs.append(o)
        if hit: HF._drill(o, hit)
    bm.free(); out = bmesh.new()
    for o in objs: out.from_mesh(o.data)
    new = bpy.data.meshes.new(fr.data.name); out.to_mesh(new); out.free()
    for m in fr.data.materials: new.materials.append(m)
    old = fr.data; fr.data = new; bpy.data.meshes.remove(old)
    for o in objs:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)


def drilled(o, holes, flag, exp_cm3):
    if o.get(flag):
        print("%s: уже просверлено (%s)" % (o.name[:30], flag)); return
    v0 = HF._volume_of(o)
    drill_islands(o, holes)
    v1 = HF._volume_of(o)
    dv = (v0 - v1) * 1e6
    print("%s: объём %.1f → %.1f дм³, снято %.2f см³ (ожидалось ≈ %.2f)" % (o.name[:30], v0 * 1e3, v1 * 1e3, dv, exp_cm3))
    assert 0.3 * exp_cm3 < dv < 1.1 * exp_cm3, "булева операция дала неверный объём: %s" % o.name
    o[flag] = True
