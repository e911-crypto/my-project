"""Отверстия, приливы и сдвиги в уже построенных деталях двигателя по заявкам навесных узлов (hd785_eng_lib.REQ), 22.12.2026.

Модули hd785_eng_* чужие детали не режут, а записывают заявки: деталь, точка, ось внутрь, радиус, глубина, прилив, сдвиг. apply(coll) выполняет их
после постройки всех узлов: сначала все приливы детали одним объединением, затем все её отверстия одним вычитанием, с проверкой объёма и замкнутости
сетки; не вышло сразу — по одному.
"""
import collections

from hd785_eng_lib import *  # noqa: F401,F403


def _eng(o):
    """Габарит детали в осях двигателя, мм (по вершинам: bound_box после правок бывает старым)."""
    n = len(o.data.vertices); c = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", c); m = np.array(o.matrix_basis); p = c.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    q = np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1) * 1e3; return q.min(0), q.max(0)


def _hosts(coll, reqs):
    """Для каждой заявки — деталь: имя содержит host, точка внутри габарита (запас 3 мм, у заявки с приливом — длина прилива); из нескольких — с наименьшим габаритом."""
    out = collections.defaultdict(list); box, miss = {}, []
    for q in reqs:
        c = []; p = V(q["p"])
        for o in coll.objects:
            if q["host"] in o.name:
                if o.name not in box:
                    box[o.name] = _eng(o)
                lo, hi = box[o.name]; e = max(12.0 if "move" in q else 3.0, float(q["boss"][1]) if q.get("boss") else 0.0, float(q["r"]) if float(q["r"] or 0) > 25 else 0.0)      # прилив наращивает деталь: точка может быть дальше от неё на его длину
                if ((p >= lo - e) & (p <= hi + e)).all():
                    c.append((np.prod(hi - lo + 1.0), o.name))
        if c:
            out[min(c)[1]].append(q)
        else:
            miss.append(q)
    return out, miss


def _tool(items, mi, seg, k):
    """Один инструмент из всех цилиндров: одна булева операция на деталь; k — номер попытки (поворот граней)."""
    t = bmesh.new()
    for p, a, r, L in items:
        q = bmesh.new(); u = rot(perp(a), a, 360.0 / seg * 0.137 * k); rev(q, p, a, [(0, 0), (r, 0), (r, L), (0, L)], seg, False, u); me = bpy.data.meshes.new("_t"); q.to_mesh(me); q.free(); t.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.transform(t, matrix=mi, verts=t.verts[:]); bmesh.ops.recalc_face_normals(t, faces=t.faces[:]); return t


def _fast(bm, items, mi, seg, op, nmin=4000):
    """Все цилиндры решателем MANIFOLD (плотная отливка — секунды вместо минут); не сошёлся объём или остались открытые края — False, сетка прежняя."""
    import hd785_gearcase as GC
    if len(bm.faces) < nmin or open_edges(bm):
        return False
    src = bm.copy(); vb = abs(vol(bm)); vt_ = sum(math.pi * r * r * L for _, _, r, L in items)
    try:
        GC.bool_mf(bm, _tool(items, mi, seg, 0), op); v1 = abs(vol(bm))
        if open_edges(bm) == 0 and (vb - vt_ * 1.02 <= v1 <= vb * 1.00001 if op == "DIFFERENCE" else vb * 0.99999 <= v1 <= vb + vt_ * 1.02):
            src.free(); return True
        print("   быстрый способ не подошёл: открытых краёв %d, объём %.1f → %.1f см³" % (open_edges(bm), vb / 1e3, v1 / 1e3), flush=True)
    except RuntimeError as e:
        print("   быстрый способ не подошёл:", e, flush=True)
    _reset(bm, src); src.free(); return False


def _shells(bm, items, mi, seg):
    """Сварная деталь из перекрывающихся оболочек (кронштейны и крышки щита): общее вычитание меняет и полости перекрытия, объём не сходится — сверлится
    каждая оболочка отдельно, проверка объёма и открытых краёв — по каждой."""
    import hd785_gearcase as GC
    src = bm.copy(); bm.verts.ensure_lookup_table(); seen, isl = set(), []
    for v in bm.verts:
        if v in seen: continue
        st, S_ = [v], {v}; seen.add(v)
        while st:
            for e in st.pop().link_edges:
                for w in e.verts:
                    if w not in seen: seen.add(w); S_.add(w); st.append(w)
        isl.append(S_)
    if len(isl) < 2:
        src.free(); return False
    out = bpy.data.meshes.new("_t"); res = bmesh.new(); hit = 0
    for S_ in isl:
        b = bm.copy(); b.verts.ensure_lookup_table(); ids = {tuple(v.co) for v in S_}; bmesh.ops.delete(b, geom=[v for v in b.verts if tuple(v.co) not in ids], context="VERTS")
        vb = abs(vol(b)); vt_ = sum(math.pi * r * r * L for _, _, r, L in items); GC._norm(b)
        c = b.copy(); GC.bool_mf(b, _tool(items, mi, seg, 0), "DIFFERENCE"); v1 = abs(vol(b))
        if open_edges(b) or not vb - vt_ * 1.02 <= v1 <= vb * 1.00001:
            print("   по оболочкам не вышло: открытых краёв %d, объём %.2f → %.2f см³" % (open_edges(b), vb / 1e3, v1 / 1e3), flush=True)
            _reset(bm, src); src.free(); b.free(); c.free(); res.free(); return False
        hit += v1 < vb - 1.0; (b if v1 < vb - 1.0 else c).to_mesh(out); res.from_mesh(out); b.free(); c.free()
    bpy.data.meshes.remove(out)
    if not hit:
        src.free(); res.free(); return False
    _reset(bm, res); res.free(); src.free(); return True


def _work(o, holes, bosses):
    """Приливы, затем отверстия. Сначала все сразу; не вышло — по одному. Возвращает прирост объёма, см³."""
    bm = bmesh.new(); bm.from_mesh(o.data); mi = o.matrix_basis.inverted(); v0 = abs(vol(bm))
    for items, op, seg in ((bosses, "UNION", 40), (holes, "DIFFERENCE", 32)):
        if not items:
            continue
        if _fast(bm, items, mi, seg, op):
            continue
        for group in ([items], [[q] for q in items]):
            src0 = bm.copy(); fail = None
            for g in group:
                src = bm.copy(); vb = abs(vol(bm)); vt_ = sum(math.pi * r * r * L for _, _, r, L in g); ok = False
                for k in range(6):
                    q = _tool(g, mi, seg, k); SD.bool_bm(bm, q, op); q.free(); n = open_edges(bm); v1 = abs(vol(bm))
                    if n == 0 and (vb - vt_ * 1.02 <= v1 <= vb * 1.00001 if op == "DIFFERENCE" else vb * 0.99999 <= v1 <= vb + vt_ * 1.02):
                        ok = True; break
                    _reset(bm, src)
                src.free()
                if not ok:
                    fail = g; break
            if fail is None:
                src0.free(); break
            _reset(bm, src0); src0.free()
        else:
            if op == "DIFFERENCE" and _shells(bm, items, mi, seg): continue
            src0 = bm.copy(); bmesh.ops.triangulate(bm, faces=bm.faces[:])                  # EXACT путается в многоугольных гранях (картер маховика: 19 открытых рёбер) — треугольники и MANIFOLD
            if _fast(bm, items, mi, seg, op, 0):
                src0.free(); continue
            _reset(bm, src0); src0.free()
            bm.free(); raise RuntimeError("%s: %s в точке %s не выполнено" % (o.name, "прилив" if op == "UNION" else "отверстие", np.round(fail[0][0], 1)))
    v2 = abs(vol(bm)); bm.to_mesh(o.data); bm.free(); o.data.update(); return (v2 - v0) / 1e3


def _reset(bm, src):
    bm.clear(); m = bpy.data.meshes.new("_t"); src.to_mesh(m); bm.from_mesh(m); bpy.data.meshes.remove(m)


def apply(coll, reqs=None, only=None):
    """Выполняет заявки; возвращает (число выполненных, список невыполненных с причиной)."""
    reqs = list(REQ if reqs is None else reqs)
    if only:
        reqs = [q for q in reqs if only in q["host"]]
    H, miss = _hosts(coll, reqs); done = 0; bad = [(q, "деталь не найдена") for q in miss]
    for name, qs in sorted(H.items()):
        o = coll.objects[name]
        if o.data.users > 1:
            o.data = o.data.copy()
        for q in [q for q in qs if "move" in q]:
            o.matrix_basis = Matrix.Translation(HF._bl(mv(q["move"]))) @ o.matrix_basis; done += 1
        qs = [q for q in qs if "move" not in q]
        if not qs:
            continue
        holes = [(V(q["p"]) - V(q["a"]) * 0.6, V(q["a"]), q["r"], q["depth"] + 0.6) for q in qs]; bos = [(V(q["p"]) + V(q["a"]) * 0.0, V(q["a"]), q["boss"][0], q["boss"][1]) for q in qs if "boss" in q]
        n0 = len(o.data.polygons); m0 = o.get("mass", 0.0)
        try:
            dv_ = _work(o, holes, bos); done += len(qs); o["mass"] = m0 + dv_ * 1e-3 * (7.2 if m0 else 0.0); print("ЗАЯВКИ %s: %d отверстий, %d приливов, объём %+.1f см³, граней %d → %d" % (name, len(holes), len(bos), dv_, n0, len(o.data.polygons)), flush=True)
        except RuntimeError as e:
            bad += [(q, str(e)) for q in qs]; print("ЗАЯВКИ НЕ ВЫПОЛНЕНЫ:", e, flush=True)
        purge()
    print("ЗАЯВКИ: выполнено %d из %d" % (done, len(reqs)))
    for q, w in bad:
        print("   НЕ ВЫПОЛНЕНО:", q["fig"], q["host"], q["p"], q["note"], "—", w)
    return done, bad
