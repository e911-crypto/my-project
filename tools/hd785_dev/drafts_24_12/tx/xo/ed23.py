p="tools/blender/hd785_frame_v3.py"; t=open(p).read()
def r(a,b):
    global t
    assert t.count(a)==1,(t.count(a),a[:80]); t=t.replace(a,b)
r('''        cut = bmesh.new()                                                                       # все отверстия отливки — одним булевым вычитанием (по одному — минуты)
        for p, a, r, L in drill:
            c = hole_cyl(p, a, r, L); m_ = bpy.data.meshes.new("cut"); c.to_mesh(m_); c.free(); cut.from_mesh(m_); bpy.data.meshes.remove(m_)
        for q in spot: c = spot_face(*q); m_ = bpy.data.meshes.new("cut"); c.to_mesh(m_); c.free(); cut.from_mesh(m_); bpy.data.meshes.remove(m_)
        _bool_once(body, cut); cut.free()
''','''        for cs in ([hole_cyl(*q) for q in drill], [spot_face(*q) for q in spot]):              # отверстия — одним вычитанием, чистовые площадки — вторым; EXACT на сетке со слитыми гранями рвал башню (24.12.2026: 1445 открытых рёбер)
            if not cs: continue
            cut = bmesh.new()
            for c in cs:
                assert abs(c.calc_volume(signed=True)) > 0
                if c.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(c, faces=c.faces[:])
                m_ = bpy.data.meshes.new("cut"); c.to_mesh(m_); c.free(); cut.from_mesh(m_); bpy.data.meshes.remove(m_)
            v0, vc = body.calc_volume(signed=True), cut.calc_volume(signed=True); _bool_once(body, cut); cut.free(); v1 = body.calc_volume(signed=True)
            assert v0 - 1.02 * vc < v1 <= v0, ("сверловка отливки", tag, sx, v0, v1, vc)
''')
r('''    """EXACT-вычитание непересекающихся резцов без проверки самопересечений (SD.bool_bm с use_self на 145 тыс. вершин — минуты на отверстие)."""''','''    """Вычитание непересекающихся резцов решателем MANIFOLD (обе сетки замкнуты)."""
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])''')
r('''m.solver = 'EXACT'; m.use_self = False; m.object = os_[1]''','''m.solver = 'MANIFOLD'; m.object = os_[1]''')
r('''want, o, V0, V, len(body.verts)), flush=True)
''','''want, o, V0, V, len(body.verts)), flush=True)
    assert o == 0 and (want is None or [q[0] for q in g] == want), ("отливка после сверловки", tag, sx, [q[0] for q in g], want, o)      # раньше брак только печатался, и рама считалась собранной
''')
open(p,"w").write(t)
