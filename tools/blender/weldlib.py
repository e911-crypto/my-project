"""Сварные швы и проушины для металлоконструкций (Blender bpy).

weld_seams(parts, coll, material, r) — сварной шов по каждой линии стыка двух деталей: линия пересечения их поверхностей
    (деталь вварена в другую) → выпуклый валик радиуса r вдоль неё (снаружи виден сектор между гранями — угловой шов
    с выпуклой поверхностью). Линии, лежащие внутри третьей детали, отбрасываются (шов не виден).
lug_outline(...) — контур проушины в плоскости (z, y): касательные от опоры к окружности бобышки, дуга вокруг бобышки,
    вогнутые скругления у опоры (плавный переход от балки/днища к проушине).
plate_with_hole(...) — пластина по контуру (z, y) с круглым отверстием, выдавленная по x.

Координаты: функции проушин работают в координатах машины (Godot: x влево, y вверх, z вперёд, м) через mlib.B;
weld_seams — в мировых координатах Blender (как есть у объектов)."""
import math
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
import mlib


# ------------------------------------------------------------------ проушины
def _tangent_points(a, c, r):
    """Точки касания окружности (c, r) прямыми из внешней точки a (2D), обе."""
    ax, ay = a[0] - c[0], a[1] - c[1]
    d2 = ax * ax + ay * ay
    d = math.sqrt(d2)
    if d <= r:
        raise ValueError('точка опоры внутри окружности бобышки')
    th = math.atan2(ay, ax)
    al = math.acos(r / d)
    return [(c[0] + r * math.cos(th + s * al), c[1] + r * math.sin(th + s * al)) for s in (1, -1)]


def _fillet(a, u, d, rf, n=8):
    """Вогнутое скругление в вершине a между лучом u (вдоль опоры, наружу) и лучом d (вдоль края проушины):
    дуга радиуса rf, касательная к обоим лучам. Возвращает точки от луча u к лучу d."""
    u = Vector(u).normalized(); d = Vector(d).normalized()
    phi = math.acos(max(-1.0, min(1.0, u.dot(d))))
    if rf <= 0 or phi < 1e-3 or phi > math.pi - 1e-3:
        return [Vector(a)]
    t = rf / math.tan(phi / 2)
    a = Vector(a)
    p1, p2 = a + u * t, a + d * t
    bis = (u + d).normalized()
    cen = a + bis * (rf / math.sin(phi / 2))
    a1 = math.atan2(p1.y - cen.y, p1.x - cen.x); a2 = math.atan2(p2.y - cen.y, p2.x - cen.x)
    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi      # короткая дуга
    return [Vector((cen.x + rf * math.cos(a1 + da * k / n), cen.y + rf * math.sin(a1 + da * k / n))) for k in range(n + 1)]


def _cr2(a, b):
    return a.x * b.y - a.y * b.x


def lug_outline(af, ar, c, R, top_y, uf=None, ur=None, rf_front=0.0, rf_rear=0.0, rc_front=0.0, rc_rear=0.0, arc_seg=48):
    """Контур проушины в плоскости (z, y) — проушина висит вниз от опоры (низ балки, низ днища, торец балки).
    af, ar — точки (z, y), где край проушины отходит от опоры спереди и сзади (af.z > ar.z); c = (z, y) — центр бобышки,
    R — радиус контура вокруг неё (контур касательно обходит бобышку снизу); top_y(z) — верх части проушины, утопленной
    в опору. uf, ur — направление опоры от точки наружу (от проушины), для скруглений: rf_* — вогнутое скругление
    между опорой и краем (плавный переход), rc_* — выпуклое скругление угла пластины у опоры (видно, когда пластина
    приварена к боковой грани балки). Обход: перед-верх → перед → вокруг бобышки снизу → зад → зад-верх."""
    af, ar, cv = Vector(af), Vector(ar), Vector(c)

    def tangent(a, front):
        # обход идёт справа налево (от переда к заду) под бобышкой: бобышка должна быть справа от направления обхода
        for p in _tangent_points(a, c, R):
            p = Vector(p)
            seg = (p - a) if front else (a - p)
            if _cr2(seg, cv - (a if front else p)) < 0:
                return p
        raise ValueError('нет касательной с нужной стороны')
    tf, tr = tangent(af, True), tangent(ar, False)
    front = _fillet(af, uf, tf - af, rf_front) if (uf is not None and rf_front > 0) else [af]
    rear = _fillet(ar, ur, tr - ar, rf_rear) if (ur is not None and rf_rear > 0) else [ar]

    def corner(p1, u, rc):
        """Выпуклое скругление угла пластины у опоры: от вертикального края (сверху) к опоре (к p1)."""
        if u is None or rc <= 0:
            return [Vector((p1.x, top_y(p1.x))), p1]
        u = Vector(u).normalized(); up = Vector((0.0, 1.0))
        phi = math.acos(max(-1.0, min(1.0, up.dot(-u))))
        t = rc / math.tan(phi / 2)
        k = p1 + u * t
        arc = _fillet(k, up, -u, rc)
        return [Vector((arc[0].x, top_y(arc[0].x)))] + arc
    a1 = math.atan2(tf.y - cv.y, tf.x - cv.x); a2 = math.atan2(tr.y - cv.y, tr.x - cv.x)
    while a2 > a1: a2 -= 2 * math.pi                  # по часовой — через низ бобышки
    n = max(4, int(abs(a2 - a1) / (2 * math.pi) * arc_seg))
    arc = [Vector((cv.x + R * math.cos(a1 + (a2 - a1) * k / n), cv.y + R * math.sin(a1 + (a2 - a1) * k / n))) for k in range(n + 1)]
    pts = corner(front[0], uf, rc_front) + front[1:] + arc + rear[:0:-1] + corner(rear[0], ur, rc_rear)[::-1]
    out = []
    for p in pts:                                     # без повторов подряд
        if not out or (p - out[-1]).length > 1e-5:
            out.append(p)
    if (out[0] - out[-1]).length < 1e-5: out.pop()
    return [(p.x, p.y) for p in out]


def plate_with_hole(coll, name, outer_zy, x, thickness, material, hole=None, hole_seg=32, bevel=0.004):
    """Пластина толщиной thickness с центром по x (координаты машины): контур outer_zy [(z, y)], отверстие hole=(z, y, r)."""
    B = mlib.B
    loops = [list(outer_zy)]
    if hole:
        hz, hy, hr = hole
        loops.append([(hz + hr * math.cos(2 * math.pi * k / hole_seg), hy + hr * math.sin(2 * math.pi * k / hole_seg)) for k in range(hole_seg)])
    flat = [p for lp in loops for p in lp]
    tris = tessellate_polygon([[Vector((z, y, 0.0)) for z, y in lp] for lp in loops])
    bm = bmesh.new()
    xa, xb = x - thickness / 2, x + thickness / 2
    va = [bm.verts.new(B(xa, y, z)) for z, y in flat]
    vb = [bm.verts.new(B(xb, y, z)) for z, y in flat]
    for t in tris:
        try:
            bm.faces.new([va[i] for i in t]); bm.faces.new([vb[i] for i in t[::-1]])
        except ValueError:
            pass
    off = 0
    for lp in loops:
        m = len(lp)
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((va[off + i], va[off + j], vb[off + j], vb[off + i]))
        off += m
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = mlib._mesh_obj(name, bm)
    return mlib._finish(obj, coll, material, bevel)


# ------------------------------------------------------------------ сварные швы
def _world_tris(o):
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    Mw = o.matrix_world
    V = [Mw @ v.co for v in me.vertices]
    T = [tuple(t.vertices) for t in me.loop_triangles]
    o.evaluated_get(dg).to_mesh_clear()
    return V, T


def _tri_tri_segment(A, Bt, eps=1e-9):
    """Отрезок пересечения двух треугольников (3 Vector каждый) или None (касание, совпадающие плоскости)."""
    nB = (Bt[1] - Bt[0]).cross(Bt[2] - Bt[0])
    if nB.length < 1e-14: return None
    nB.normalize()
    dA = [(p - Bt[0]).dot(nB) for p in A]
    if (dA[0] > eps and dA[1] > eps and dA[2] > eps) or (dA[0] < -eps and dA[1] < -eps and dA[2] < -eps): return None
    nA = (A[1] - A[0]).cross(A[2] - A[0])
    if nA.length < 1e-14: return None
    nA.normalize()
    dB = [(p - A[0]).dot(nA) for p in Bt]
    if (dB[0] > eps and dB[1] > eps and dB[2] > eps) or (dB[0] < -eps and dB[1] < -eps and dB[2] < -eps): return None
    if abs(nA.dot(nB)) > 1 - 1e-9: return None                       # параллельные/совпадающие плоскости

    def cross_pts(P, d):
        out = []
        for i in range(3):
            if abs(d[i]) <= eps: out.append(P[i].copy())
        for i in range(3):
            j = (i + 1) % 3
            if (d[i] > eps and d[j] < -eps) or (d[i] < -eps and d[j] > eps):
                t = d[i] / (d[i] - d[j]); out.append(P[i] + (P[j] - P[i]) * t)
        return out
    pa, pb = cross_pts(A, dA), cross_pts(Bt, dB)
    if len(pa) != 2 or len(pb) != 2: return None
    L = nA.cross(nB)
    ta = sorted([(p.dot(L), p) for p in pa], key=lambda q: q[0]); tb = sorted([(p.dot(L), p) for p in pb], key=lambda q: q[0])
    lo = ta[0] if ta[0][0] >= tb[0][0] else tb[0]
    hi = ta[1] if ta[1][0] <= tb[1][0] else tb[1]
    if hi[0] - lo[0] <= 1e-7: return None
    return lo[1], hi[1]


def _inside(tree, p):
    co, n, i, dist = tree.find_nearest(p)
    return co is not None and (p - co).dot(n) < -1e-5


def _chain(segs, tol=1e-4):
    """Цепочки из отрезков: концы сводятся с точностью tol. Возвращает [(точки, замкнута)]."""
    key = lambda p: (round(p.x / tol), round(p.y / tol), round(p.z / tol))
    adj, pos = {}, {}
    edges = []
    for a, b in segs:
        ka, kb = key(a), key(b)
        if ka == kb: continue
        pos.setdefault(ka, a); pos.setdefault(kb, b)
        ei = len(edges); edges.append((ka, kb))
        adj.setdefault(ka, []).append(ei); adj.setdefault(kb, []).append(ei)
    used = [False] * len(edges)
    out = []

    def walk(start, ei):
        path = [start]; cur = start
        while ei is not None:
            used[ei] = True
            a, b = edges[ei]; nxt = b if a == cur else a
            path.append(nxt); cur = nxt
            ei = next((e for e in adj[cur] if not used[e]), None) if len(adj[cur]) == 2 else None
        return path
    for k in [k for k, es in adj.items() if len(es) != 2]:           # от концов и узлов ветвления
        for ei in adj[k]:
            if not used[ei]:
                p = walk(k, ei); out.append(([pos[q] for q in p], False))
    for ei in range(len(edges)):                                       # замкнутые петли
        if not used[ei]:
            p = walk(edges[ei][0], ei)
            closed = p[0] == p[-1]
            out.append(([pos[q] for q in (p[:-1] if closed else p)], closed))
    return out


def _simplify(pts, closed, ang=math.radians(3), min_seg=0.004):
    """Убирает почти коллинеарные и слишком частые точки (концы открытой линии сохраняются)."""
    if len(pts) < 3: return pts
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = out[-1], pts[i], pts[i + 1]
        if (b - a).length < min_seg: continue
        d1, d2 = (b - a), (c - b)
        if d1.length > 1e-9 and d2.length > 1e-9 and d1.angle(d2) < ang: continue
        out.append(b)
    out.append(pts[-1])
    return out


def _tube(bm, pts, closed, r, seg):
    """Валик радиуса r вдоль полилинии; открытые концы — сужение (кратер шва)."""
    n = len(pts)
    if n < 2: return
    T = []
    for i in range(n):
        if closed:
            d = (pts[(i + 1) % n] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()
        else:
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        T.append(d.normalized() if d.length > 1e-12 else Vector((1, 0, 0)))
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N = (ref - T[0] * ref.dot(T[0])).normalized()
    rings = []
    for i in range(n):
        if i > 0:                                                # параллельный перенос рамки
            N = (N - T[i] * N.dot(T[i])); N = N.normalized() if N.length > 1e-9 else (T[i].orthogonal().normalized())
        Bn = T[i].cross(N)
        rr = r
        rings.append([bm.verts.new(pts[i] + (N * math.cos(2 * math.pi * k / seg) + Bn * math.sin(2 * math.pi * k / seg)) * rr) for k in range(seg)])
    m = len(rings)
    for i in range(m if closed else m - 1):
        a, b = rings[i], rings[(i + 1) % m]
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if not closed:                                               # концы: полусферическая «капля»
        for end, sgn in ((0, -1), (m - 1, 1)):
            ring = rings[end]; p = pts[end]; t = T[end] * sgn
            Nn = (ring[0].co - p).normalized(); Bn = T[end].cross(Nn)   # та же рамка, что у кольца (вершины k совпадают)
            prev = ring
            for s in (0.55, 0.9):
                rr = r * math.cos(s * math.pi / 2)
                cen = p + t * r * math.sin(s * math.pi / 2)
                cur = [bm.verts.new(cen + (Nn * math.cos(2 * math.pi * k / seg) + Bn * math.sin(2 * math.pi * k / seg)) * rr) for k in range(seg)]
                for k in range(seg):
                    k2 = (k + 1) % seg
                    f = (prev[k], prev[k2], cur[k2], cur[k])
                    bm.faces.new(f if sgn > 0 else f[::-1])
                prev = cur
            tip = bm.verts.new(p + t * r)
            for k in range(seg):
                k2 = (k + 1) % seg
                f = (prev[k], prev[k2], tip)
                bm.faces.new(f if sgn > 0 else f[::-1])


def weld_seams(parts, coll, material, name='weld', r=0.007, seg=8, skip_pair=None, min_len=0.012, log=None):
    """Швы по линиям пересечения поверхностей деталей parts. skip_pair(a_name, b_name) → True — пару не варить.
    Возвращает (объект швов или None, сводка)."""
    data = {}
    for o in parts:
        V, T = _world_tris(o)
        if not T: continue
        tree = BVHTree.FromPolygons(V, T)
        lo = Vector((min(v.x for v in V), min(v.y for v in V), min(v.z for v in V)))
        hi = Vector((max(v.x for v in V), max(v.y for v in V), max(v.z for v in V)))
        data[o.name] = (V, T, tree, lo, hi)
    names = list(data)
    pairs = 0; segs_total = 0; polylines = []
    for i, an in enumerate(names):
        Va, Ta, ta, loa, hia = data[an]
        for bn in names[i + 1:]:
            if skip_pair and skip_pair(an, bn): continue
            Vb, Tb, tb, lob, hib = data[bn]
            if any(hia[k] < lob[k] - 1e-4 or hib[k] < loa[k] - 1e-4 for k in range(3)): continue
            ov = ta.overlap(tb)
            if not ov: continue
            segs = []
            for fi, fj in ov:
                A = [Va[q] for q in Ta[fi]]; Bt = [Vb[q] for q in Tb[fj]]
                s = _tri_tri_segment(A, Bt)
                if s is None: continue
                mid = (s[0] + s[1]) * 0.5
                hidden = False
                for cn in names:                                  # шов внутри третьей детали не виден
                    if cn == an or cn == bn: continue
                    Vc, Tc, tc, loc, hic = data[cn]
                    if all(loc[k] - 1e-4 <= mid[k] <= hic[k] + 1e-4 for k in range(3)) and _inside(tc, mid):
                        hidden = True; break
                if not hidden:
                    segs.append(s)
            if not segs: continue
            pairs += 1; segs_total += len(segs)
            for pts, closed in _chain(segs):
                L = sum((pts[k + 1] - pts[k]).length for k in range(len(pts) - 1)) + ((pts[0] - pts[-1]).length if closed else 0)
                if L < min_len: continue
                polylines.append((an, bn, _simplify(pts, closed), closed, L))
    if not polylines:
        return None, {'pairs': 0, 'lines': 0, 'length': 0.0}
    bm = bmesh.new()
    for an, bn, pts, closed, L in polylines:
        if len(pts) < 2: continue
        if closed and len(pts) < 3: closed = False            # замкнутая цепочка из двух точек — это отрезок (иначе грани трубки дублируются)
        _tube(bm, pts, closed, r, seg)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = mlib._mesh_obj(name, bm)
    obj = mlib._finish(obj, coll, material, 0.0, smooth_angle=89.0)
    summ = {'pairs': pairs, 'lines': len(polylines), 'length': sum(p[4] for p in polylines),
            'by_pair': {}}
    for an, bn, pts, closed, L in polylines:
        k = (an.split('.')[0], bn.split('.')[0])
        summ['by_pair'][k] = summ['by_pair'].get(k, 0.0) + L
    return obj, summ
