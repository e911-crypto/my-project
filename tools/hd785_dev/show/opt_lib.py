"""Общие функции оптимизации сеток (оптимизация 2 и 4, 21.12.2026): точки, дерево поиска, расстояния, перенос нормалей.
Используется make_lod.py; opt_meshes.py содержит те же функции (в работе на момент выноса — не трогался)."""
import numpy as np
from mathutils.bvhtree import BVHTree


def pts(me):
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def tree(P, me):
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", tri)
    return BVHTree.FromPolygons(P.tolist(), tri.reshape(-1, 3).tolist())


def transfer_normals(me0, me1, T=None, P0=None):
    """Нормали углов новой сетки — с исходной поверхности (точка в 15 % от угла к центру грани, интерполяция нормалей углов
    исходного треугольника): затенение крупных треугольников как у исходной плотной сетки."""
    if P0 is None:
        P0 = pts(me0)
    if T is None:
        T = tree(P0, me0)
    me0.calc_loop_triangles()
    nlt = len(me0.loop_triangles)
    tl = np.empty(nlt * 3, np.int64); me0.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tv = np.empty(nlt * 3, np.int64); me0.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    cn = np.empty(len(me0.loops) * 3, np.float32); me0.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3)
    P1 = pts(me1)
    if len(me1.polygons) == 0:
        return
    lv = np.empty(len(me1.loops), np.int64); me1.loops.foreach_get("vertex_index", lv)
    lt = np.empty(len(me1.polygons), np.int64); me1.polygons.foreach_get("loop_total", lt)
    cen = np.empty(len(me1.polygons) * 3); me1.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3)
    Q = P1[lv] + 0.15 * (cen[np.repeat(np.arange(len(lt)), lt)] - P1[lv])
    loc = np.empty((len(Q), 3)); idx = np.empty(len(Q), np.int64)
    for i, q in enumerate(Q.tolist()):
        h = T.find_nearest(q)
        loc[i] = h[0]; idx[i] = h[2]
    A, B, C = P0[tv[idx, 0]], P0[tv[idx, 1]], P0[tv[idx, 2]]
    v0, v1, v2 = B - A, C - A, loc - A
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01; den[den == 0] = 1.0
    bv = (d11 * d20 - d01 * d21) / den; bw = (d00 * d21 - d01 * d20) / den
    W = np.clip(np.stack([1 - bv - bw, bv, bw], 1), 0, 1); W /= W.sum(1, keepdims=True) + 1e-12
    N = (cn[tl[idx]] * W[:, :, None]).sum(1)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    me1.polygons.foreach_set("use_smooth", np.ones(len(me1.polygons), bool))
    me1.normals_split_custom_set(N.tolist())
