"""Быстрое упрощение сеток с ограничением отклонения формы (meshoptimizer, pip install meshoptimizer): simplify(me, tol) → новая сетка или None.
Отклонение — абсолютное, м. Грани каждого материала упрощаются отдельно; сглаживание — по углу 35°. 24.12.2026: замена DECIMATE (часы на 85 млн треуг.)."""
import math
import re
import time
import bpy
import numpy as np
import meshoptimizer as mo


STAT = {}
FINE = re.compile(r"label|mark|letter|logo|plate_text|nameplate|_text|sticker|decal|reflector|@U0\d{3}-", re.I)       # надписи, таблички, наклейки: толщина 0,1…2 мм — общий допуск их стирал (замечание заказчика 24.12.2026)


def _open(F, V):
    """Незамкнутость: |сумма векторов площадей| / площадь. У замкнутой поверхности 0; пропала грань — больше 0."""
    a = V[F].astype(np.float64); n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); return float(np.linalg.norm(n.sum(0)) / max(np.linalg.norm(n, axis=1).sum(), 1e-12))


def simplify(me, tol, name=None, prune=False, thin=False):
    n = len(me.polygons)
    if n < 12:
        return None
    me.calc_loop_triangles(); k = len(me.loop_triangles); T = np.empty(k * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3).astype(np.uint32)
    mi = np.empty(k, np.int32); me.loop_triangles.foreach_get("material_index", mi); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    if thin:
        q = V[T].astype(np.float64); w = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); th = abs(np.einsum("ij,ij->i", q[:, 0] - V[0], w).sum()) / 3 / max(np.linalg.norm(w, axis=1).sum() / 2, 1e-12)
        tol = min(tol, max(2e-4, 0.25 * th))                                     # средняя толщина 2V/A: допуск — не больше четверти, иначе передняя сторона листа проходит сквозь заднюю (24.12.2026)
    several = len(np.unique(mi)) > 1                                                     # граница двух красок на одной детали не двигается — иначе между ними щель
    out, mat = [], []
    for m in np.unique(mi):
        I = np.ascontiguousarray(T[mi == m]).reshape(-1); D = np.zeros_like(I)
        c = mo.simplify(D, I, V, target_index_count=12, target_error=float(tol), options=mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_SPARSE | (mo.SIMPLIFY_LOCK_BORDER if several else 0) | (mo.SIMPLIFY_PRUNE if prune else 0))
        t = D[:c].reshape(-1, 3); out.append(t); mat.append(np.full(len(t), m, np.int32))
    F = np.concatenate(out); Mi = np.concatenate(mat)
    if len(F) < 4 or len(F) > 0.9 * k:
        return None
    if _open(F, V) > _open(T, V) + 2e-3:
        STAT["щель"] = STAT.get("щель", 0) + 1; STAT.setdefault("где", []).append(me.name)
    u, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3).astype(np.int32); q = bpy.data.meshes.new(name or me.name + "_lt")
    q.vertices.add(len(u)); q.vertices.foreach_set("co", V[u].reshape(-1)); q.loops.add(len(F) * 3); q.loops.foreach_set("vertex_index", F.reshape(-1)); q.polygons.add(len(F))
    q.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype=np.int32)); q.polygons.foreach_set("material_index", Mi)
    for mt in me.materials:
        q.materials.append(mt)
    q.update(calc_edges=True); q.shade_smooth(); q.set_sharp_from_angle(angle=math.radians(35)); return q                                   # без validate(): у тонкого листа передняя и задняя грань могут лечь на одни точки, validate стирала одну из них — в игре дыра (лист 561-54-86625, 24.12.2026)


def run(objs, tol, frac, keep=lambda o: False, prune=False):
    """tol — предел отклонения, м; frac — доля наибольшего размера детали (мелочь упрощается мягче). Общие сетки — один раз. Возвращает (было, стало) треугольников по объектам."""
    tri = lambda me: len(me.loops) - 2 * len(me.polygons); U = {}
    for o in objs:
        U.setdefault(o.data.name, []).append(o)
    a = b = 0; t0 = time.time(); t1 = t0; dead = []
    for i, (nm, L) in enumerate(sorted(U.items(), key=lambda q: -len(q[1][0].data.loops))):
        if time.time() - t1 > 10:
            t1 = time.time(); print('  %d из %d сеток, %.1f → %.1f млн, %.0f с' % (i, len(U), a / 1e6, b / 1e6, t1 - t0), flush=True)
        me = L[0].data; n0 = tri(me); a += n0 * len(L); new = None
        if n0 > 60 and not keep(L[0]) and not (len(me.uv_layers) and any(m and m.use_nodes and any(x.type == "TEX_IMAGE" for x in m.node_tree.nodes) for m in me.materials)):
            fine = FINE.search(L[0].name); new = None if fine and tol < 0.01 and n0 < 3000 else simplify(me, (3e-6 if tol < 0.01 else 0.001) if fine else min(tol, frac * max(L[0].dimensions)), prune=prune and not fine, thin=tol < 0.01 and not fine)
        if new is not None:
            for o in L:
                o.data = new
            dead.append(me)
        b += tri(L[0].data) * len(L)
    bpy.data.batch_remove(dead)                                                       # по одной — 28 мс на сетку (24.12.2026)
    print('  незамкнутых после упрощения: %d %s' % (STAT.get('щель', 0), STAT.get('где', [])[:12]), flush=True); return a, b
