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
                lo, hi = box[o.name]; e = max(12.0 if "move" in q else 3.0, float(q["boss"][1]) if q.get("boss") else 0.0)      # прилив наращивает деталь: точка может быть дальше от неё на его длину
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


def _work(o, holes, bosses):
    """Приливы, затем отверстия. Сначала все сразу; не вышло — по одному. Возвращает прирост объёма, см³."""
    bm = bmesh.new(); bm.from_mesh(o.data); mi = o.matrix_basis.inverted(); v0 = abs(vol(bm))
    for items, op, seg in ((bosses, "UNION", 40), (holes, "DIFFERENCE", 32)):
        if not items:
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
