"""Нияра в новом салоне (22.12.2026) — общие средства: салон со звеньями (hd785_ext_lib.joint, ведомые — drive), поверхности кресла,
поле расстояний до деталей, деформация сеток весами костей (двойные кватернионы, numpy — без модификаторов).
Все точки берутся из деталей и звеньев по именам. Оси расчёта — Blender: (x, −z, y) от осей машины (x влево, y вверх, z вперёд)."""
import json, math, re, os, sys
import numpy as np
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nyk import *

HERE = os.path.dirname(os.path.abspath(__file__))
def g2b(p): return np.array([p[0], -p[2], p[1]], float)
def b2g(p): return np.array([p[0], p[2], -p[1]], float)


def mesh_np(o, M=None):
    """Вершины в мире и треугольники сетки."""
    M = np.array(o.matrix_world) if M is None else M; me = o.data
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', T)
    return V, T.reshape(-1, 3)


class Cab:
    """Салон: детали, звенья, постановка звеньев в положения {узел: значение} (ведомые узлы — по таблицам drive)."""
    def __init__(s, path):
        with bpy.data.libraries.load(path, link=False) as (a, b): b.collections = [c for c in a.collections if c in ('cab_int', 'cab')]
        s.objs = []
        for c in b.collections:
            bpy.context.scene.collection.children.link(c); s.objs += [o for o in c.all_objects if o.type == 'MESH' and len(o.data.vertices)]
        bpy.context.view_layer.update(); s.M0 = {o.name: np.array(o.matrix_world) for o in s.objs}
        s.J, s.drv = {}, {}
        for o in s.objs:
            if o.get('joint'): j = json.loads(o['joint']); s.J[j['node']] = j
            if o.get('drive'): d = json.loads(o['drive']); s.drv[d['node']] = d
        s.val = {}; s.cache = {}

    def clamp(s, val):
        """Значения — в пределах звеньев; что пришлось ограничить — в журнал."""
        out = {}
        for n, v in val.items():
            j = s.J[n]; w = min(max(v, j['min']), j['max']); out[n] = w
            if abs(w - v) > 1e-9: print('ПРЕДЕЛ', n, v, '->', w)
        return out

    def mat(s, n):
        if n not in s.J: return np.eye(4)
        if n in s.cache: return s.cache[n]
        j = s.J[n]; v = s.val.get(n, 0.0); a = g2b(j['axis']); q = g2b(j['pivot']); M = np.eye(4)
        if j['kind'] == 'rot': M[:3, :3] = rot_axis(a, math.radians(v)); M[:3, 3] = q - M[:3, :3] @ q
        else: M[:3, 3] = nrm(a) * v
        s.cache[n] = s.mat(j['parent']) @ M if j['parent'] else M
        return s.cache[n]

    def pose(s, val):
        s.val = dict(s.clamp(val)); s.cache = {}
        for n, d in s.drv.items():
            if d['from'] in s.val and n not in s.val: T = np.array(d['table'], float); s.val[n] = float(np.interp(s.val[d['from']], T[:, 0], T[:, 1]))
        for o in s.objs: o.matrix_world = Matrix((s.mat(o.get('node', '')) @ s.M0[o.name]).tolist())
        bpy.context.view_layer.update()

    def pt(s, n): M = s.mat(n); return M[:3, :3] @ g2b(s.J[n]['pivot']) + M[:3, 3]
    def ax(s, n): return nrm(s.mat(n)[:3, :3] @ g2b(s.J[n]['axis']))
    def chain(s, n):
        c = []
        while n: c.append(n); n = s.J[n]['parent'] if n in s.J else ''
        return c
    def find(s, rx=None, node=None, under=None, notrx=None):
        r = []
        for o in s.objs:
            nd = o.get('node', '')
            if rx and not re.search(rx, o.name): continue
            if notrx and re.search(notrx, o.name): continue
            if node and nd != node: continue
            if under and under not in s.chain(nd): continue
            r.append(o)
        return r


def bvh_of(objs):
    V, F, I, k = [], [], [], 0
    for i, o in enumerate(objs):
        v, t = mesh_np(o); V.append(v); F.append(t + k); I.append(np.full(len(t), i)); k += len(v)
    V, F = np.vstack(V), np.vstack(F); return BVHTree.FromPolygons(V.tolist(), F.tolist(), epsilon=0.0), V, F, np.concatenate(I)


class Field:
    """Высота поверхности над сеткой: луч вдоль dr от плоскости start; s(P) — знаковое расстояние вдоль −dr (минус — внутри)."""
    def __init__(s, objs, eu, ev, dr, lo, hi, start, h=0.005):
        s.eu, s.ev, s.dr, s.lo, s.h, s.st = np.array(eu, float), np.array(ev, float), np.array(dr, float), np.array(lo, float), h, start
        b = bvh_of(objs)[0]; s.n = np.ceil((np.array(hi) - lo) / h).astype(int) + 1; s.D = np.full(tuple(s.n), np.nan)
        for i in range(s.n[0]):
            for j in range(s.n[1]):
                p = s.eu * (lo[0] + i * h) + s.ev * (lo[1] + j * h) + s.dr * start; r = b.ray_cast(Vector(p), Vector(s.dr), 1.0)
                if r[0] is not None: s.D[i, j] = float(np.array(r[0]) @ s.dr)
    def __call__(s, P):
        P = np.asarray(P); q = np.stack([P @ s.eu, P @ s.ev], 1); g = (q - s.lo) / s.h; i = np.floor(g).astype(int); f = g - i
        ok = (i >= 0).all(1) & (i[:, 0] < s.n[0] - 1) & (i[:, 1] < s.n[1] - 1); i = np.clip(i, 0, s.n - 2)
        d = s.D[i[:, 0], i[:, 1]] * (1 - f[:, 0]) * (1 - f[:, 1]) + s.D[i[:, 0] + 1, i[:, 1]] * f[:, 0] * (1 - f[:, 1]) + s.D[i[:, 0], i[:, 1] + 1] * (1 - f[:, 0]) * f[:, 1] + s.D[i[:, 0] + 1, i[:, 1] + 1] * f[:, 0] * f[:, 1]
        r = d - P @ s.dr; r[~ok | np.isnan(r)] = 9.0; return r


class SDF:
    """Поле расстояний в коробке: solid — замкнутые детали (знак по нормали), sheet — остальные (без знака)."""
    def __init__(s, lo, hi, solid, sheet=(), h=0.0025, dmax=0.07):
        s.lo, s.h = np.array(lo, float), h; s.n = np.ceil((np.array(hi) - lo) / h).astype(int) + 1
        G = np.stack(np.meshgrid(*[s.lo[k] + h * np.arange(s.n[k]) for k in range(3)], indexing='ij'), -1).reshape(-1, 3); D = np.full(len(G), dmax)
        for objs, sg in ((solid, True), (sheet, False)):
            objs = [o for o in objs if near_box(o, s.lo - dmax, np.array(hi) + dmax)]
            if not objs: continue
            b = bvh_of(objs)[0]
            for i, p in enumerate(G):
                loc, nr, k, d = b.find_nearest(Vector(p), dmax)
                if loc is None: continue
                if sg and (Vector(p) - loc).dot(nr) < 0: d = -d
                if d < D[i]: D[i] = d
        s.D = D.reshape(s.n); s.hi = s.lo + h * (s.n - 1)
    def __call__(s, P):
        P = np.asarray(P, float); Q = np.clip(P, s.lo, s.hi - 1e-9); g = (Q - s.lo) / s.h; i = np.minimum(np.floor(g).astype(int), s.n - 2); f = g - i; r = 0.0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    r = r + s.D[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c] * (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
        return r + np.linalg.norm(P - Q, axis=1)


def near_box(o, lo, hi):
    M = np.array(o.matrix_world); B = np.array([c[:] for c in o.bound_box]) @ M[:3, :3].T + M[:3, 3]; return bool((B.max(0) >= lo).all() and (B.min(0) <= hi).all())


# ------------------------------------------------------------------ деформация
def dq_of(M):
    q = mat2quat(M[:3, :3]); t = M[:3, 3]; w, x, y, z = q
    return q, 0.5 * np.array([-t[0] * x - t[1] * y - t[2] * z, t[0] * w + t[1] * z - t[2] * y, -t[0] * z + t[1] * w + t[2] * x, t[0] * y - t[1] * x + t[2] * w])


class Skin:
    """Сетка в покое с весами по костям (names) — деформация двойными кватернионами (как «сохранять объём» в Blender)."""
    def __init__(s, V, W, names):
        s.V = np.asarray(V, float); W = W / np.maximum(W.sum(1, keepdims=True), 1e-9); s.names = names; s.dom = W.argmax(1); s.W = W; s.use = np.nonzero(W.max(0) > 1e-4)[0]
    def sub(s, m): return Skin(s.V[m], s.W[m], s.names)
    def __call__(s, SM):
        Q = np.zeros((len(s.names), 4)); D = np.zeros((len(s.names), 4)); ref = None
        for i in s.use:
            q, d = dq_of(SM[s.names[i]])
            Q[i], D[i] = q, d
        sg = np.sign(Q[s.dom] @ Q.T); sg[sg == 0] = 1; w = s.W * sg; q = w @ Q; d = w @ D; n = np.linalg.norm(q, axis=1, keepdims=True); q /= n; d /= n
        a, v = q[:, :1], q[:, 1:]; X = s.V; r = X + 2 * np.cross(v, np.cross(v, X) + a * X)
        return r + 2 * (a * d[:, 1:] - d[:, :1] * v + np.cross(v, d[:, 1:]))


def weights(o, names):
    gi = {n: i for i, n in enumerate(names)}; mp = {g.index: gi.get(g.name) for g in o.vertex_groups}; W = np.zeros((len(o.data.vertices), len(names)), np.float32)
    for v in o.data.vertices:
        for g in v.groups:
            k = mp.get(g.group)
            if k is not None: W[v.index, k] += g.weight
    return W


def inside_depth(bv, P, dmax=0.05):
    """Глубина точек внутри замкнутой детали: чётность лучей по 5 направлениям (внутри — 4 из 5), глубина — до ближайшей грани."""
    DR = [Vector(nrm(q)) for q in ((0.31, 0.83, 0.47), (-0.62, 0.21, 0.75), (0.55, -0.71, 0.43), (-0.28, -0.52, -0.81), (0.77, 0.19, -0.61))]; out = np.zeros(len(P))
    for i, p in enumerate(P):
        p = Vector(p); near = bv.find_nearest(p, dmax)
        if near[0] is None: continue
        k = 0
        for d in DR:
            n, q = 0, p.copy()
            for _ in range(60):
                r = bv.ray_cast(q, d, 5.0)
                if r[0] is None: break
                n += 1; q = r[0] + d * 1e-5
            k += n % 2
        if k >= 4: out[i] = near[3]
    return out
