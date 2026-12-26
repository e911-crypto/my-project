"""Кузовные поверхности на numpy: листы по заданной поверхности fm(s, t) с вырезами и отгибами, уплотнители и рейки вдоль линий, выгрузка. Оси игры: x — влево, y — вверх, z — вперёд.
Наружная сторона — там, куда смотрит (ds × dt). Пользуются paz_body.py и модели пикапов."""
import bpy, numpy as np
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector
def pchip(x, y, q):
    x, y = np.asarray(x, float), np.asarray(y, float); h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    q = np.clip(q, x[0], x[-1]); i = np.clip(np.searchsorted(x, q) - 1, 0, len(h) - 1); t = (q - x[i]) / h[i]
    return (1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1]
def nrm(fm, s, t, e=.0025):
    n = np.cross(fm(s + e, t) - fm(s - e, t), fm(s, t + e) - fm(s, t - e)); return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
def off(h, fm):
    def g(s, t):
        d = h(s, t) if callable(h) else h; return fm(s, t) + nrm(fm, np.asarray(s, float), np.asarray(t, float)) * np.asarray(d)[..., None]
    return g
NODES = {}; CUR = [None]
def node(nm): CUR[0] = NODES.setdefault(nm, {})
def put(m, V, N, F): CUR[0].setdefault(m, []).append((np.asarray(V, float).reshape(-1, 3), np.asarray(N, float).reshape(-1, 3), np.asarray(F, int).reshape(-1, 3)))
def inside(p, poly):
    x, y = p[:, 0][:, None], p[:, 1][:, None]; a, b = poly, np.roll(poly, -1, 0); c = (a[None, :, 1] > y) != (b[None, :, 1] > y); xx = (b[:, 0] - a[:, 0])[None] * (y - a[None, :, 1]) / np.where(b[:, 1] == a[:, 1], 1e-12, b[:, 1] - a[:, 1])[None] + a[None, :, 0]
    return ((c & (x < xx)).sum(1) % 2) == 1
def far(p, loops, d):
    ok = np.ones(len(p), bool)
    for L in loops:
        a, b = L, np.roll(L, -1, 0); ab = b - a; q = np.clip(((p[:, None] - a[None]) * ab[None]).sum(2) / np.maximum((ab ** 2).sum(1), 1e-12)[None], 0, 1); ok &= (np.linalg.norm(p[:, None] - a[None] - q[..., None] * ab[None], axis=2).min(1) > d)
    return ok
def rr(x0, y0, x1, y1, r=(.03,) * 4, st=.012):      # прямоугольник со скруглениями: низ x0, низ x1, верх x1, верх x0; против часовой
    r = (r,) * 4 if np.isscalar(r) else r; o = []
    for (cx, cy, a0), q in zip([(x0, y0, 180), (x1, y0, 270), (x1, y1, 0), (x0, y1, 90)], r):
        sx, sy = (1 if cx == x0 else -1), (1 if cy == y0 else -1); n = max(3, int(q * 1.571 / min(st, .008)) + 1)
        o += [(cx + sx * q + q * np.cos(np.radians(a0 + 90 * i / n)), cy + sy * q + q * np.sin(np.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return dens(np.array(o), st)
def dens(L, st, closed=True):
    o = []; n = len(L)
    for i in range(n if closed else n - 1):
        a, b = L[i], L[(i + 1) % n]; m = max(1, int(np.ceil(np.linalg.norm(b - a) / st - 1e-6))); o += [a + (b - a) * j / m for j in range(m)]
    if not closed: o.append(L[-1])
    o = np.array(o); k = np.linalg.norm(o - np.roll(o, 1, 0), axis=1) > 1e-5
    if not closed: k[0] = True
    return o[k]
def frame(L, fm, closed=True):
    p = fm(L[:, 0], L[:, 1]); n = nrm(fm, L[:, 0], L[:, 1])
    if closed: t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else: t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12); m = np.cross(t, n); return p, n, m / np.linalg.norm(m, axis=1, keepdims=True), t      # m — вправо от хода: наружу у контура против часовой
def band(m, A, Na, B, Nb, closed=True, flip=False):
    n = len(A); V = np.concatenate([A, B]); N = np.concatenate([Na, Nb]); F = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; F += [(i, j, n + j), (i, n + j, n + i)] if not flip else [(i, n + j, j), (i, n + i, n + j)]
    put(m, V, N, F)
def fix(V, N, F):
    f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); b = (f * (N[F[:, 0]] + N[F[:, 1]] + N[F[:, 2]])).sum(1) < 0; F = F.copy(); F[b] = F[b][:, [0, 2, 1]]; return F
def patch(m, out, holes=(), fm=None, st=.018, fl=.012, flh=None, rnd=.0015, back=False, only=None, rings=()):      # лист по поверхности fm с вырезами и отгибами кромок внутрь
    L = [out] + list(holes); lo, hi = out.min(0), out.max(0); g = np.stack(np.meshgrid(np.arange(lo[0] + st * .5, hi[0], st), np.arange(lo[1] + st * .5, hi[1], st)), -1).reshape(-1, 2); g = g[inside(g, out)]
    for h in holes: g = g[~inside(g, h)]
    g = np.concatenate([g[i:i + 4000][far(g[i:i + 4000], L, st * .42)] for i in range(0, len(g), 4000)]) if len(g) else g
    if len(rings):      # ряды точек вдоль кромки: скругление края идёт по линиям сетки, а не наискось (иначе зубцы на блике)
        R_ = []
        for d_ in rings: q = shrink(dens(out, st), d_); q = q[inside(q, out)]; R_.append(q[far(q, [out], d_ * .94)])
        P0 = np.concatenate(R_); k_ = max(rings) + st * .6; g = np.concatenate([g[i:i + 4000][far(g[i:i + 4000], [out], k_)] for i in range(0, len(g), 4000)]); g = np.concatenate([P0, g])
        if len(holes): g = g[far(g, list(holes), st * .42)]
        for h in holes: g = g[~inside(g, h)]
    P = np.concatenate(L + [g]); E = []; b = 0
    for l in L: E += [(b + i, b + (i + 1) % len(l)) for i in range(len(l))]; b += len(l)
    v, _, f, *_ = delaunay_2d_cdt([Vector(q) for q in P], E, [], 0, 1e-7); v = np.array([tuple(q) for q in v]); f = np.array([q for q in f if len(q) == 3]); c = v[f].mean(1); k = inside(c, out)
    for h in holes: k &= ~inside(c, h)
    f = f[k]; V = fm(v[:, 0], v[:, 1]); N = nrm(fm, v[:, 0], v[:, 1]) * (-1 if back else 1); put(m, V, N, fix(V, N, f))
    for i, l in enumerate(L):
        d = fl if i == 0 or flh is None else flh[i - 1] if isinstance(flh, list) else flh
        if d <= 0: continue
        p, n, mm, _ = frame(l, fm); s = 1 if i == 0 else -1; o = mm * s; h = 1 if not back else -1
        q = p + o * rnd - n * rnd * h; r = p + o * rnd - n * d * h; band(m, p, n * h, q, o, flip=(s * h) > 0); band(m + "_in" if m == "body" else m, q, o, r, o, flip=(s * h) > 0)      # отгиб в стыке панелей: краска в тени
def sweep(m, L, prof, fm=None, closed=True, cr=35., caps=True):      # сечение prof [(поперёк, над поверхностью)] вдоль линии L; против часовой, если смотреть вдоль хода
    p, n, mm, t = frame(L, fm, closed); Q = np.array(prof, float); k = len(Q); e = np.roll(Q, -1, 0) - Q; en = np.stack([e[:, 1], -e[:, 0]], 1); en /= np.maximum(np.linalg.norm(en, axis=1, keepdims=True), 1e-12)
    ar = .5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1]); en *= np.sign(ar)
    def vn(i, j): a, b = en[i], en[j]; return (a + b) / np.linalg.norm(a + b) if a @ b > np.cos(np.radians(cr)) else a
    for i in range(k):
        j = (i + 1) % k; na, nb = vn(i, (i - 1) % k), vn(i, j); A = p + mm * Q[i, 0] + n * Q[i, 1]; B = p + mm * Q[j, 0] + n * Q[j, 1]; NA, NB = mm * na[0] + n * na[1], mm * nb[0] + n * nb[1]
        c = len(p); V, N = np.concatenate([A, B]), np.concatenate([NA, NB]); F = np.array([x for a in range(c if closed else c - 1) for x in ((a, (a + 1) % c, c + (a + 1) % c), (a, c + (a + 1) % c, c + a))]); put(m, V, N, fix(V, N, F))
    if not closed and caps:
        for i, s in ((0, -1), (-1, 1)):
            V = p[i] + mm[i] * Q[:, :1] + n[i] * Q[:, 1:]; N = np.repeat(t[i][None] * s, k, 0); F = np.array([(0, a, a + 1) for a in range(1, k - 1)]); put(m, V, N, fix(V, N, F))
def circ(x, y, r, n=48): a = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1)
def box(w, h, c=.001, y0=0.): return [(-w / 2 + c, y0), (w / 2 - c, y0), (w / 2, y0 + c), (w / 2, y0 + h - c), (w / 2 - c, y0 + h), (-w / 2 + c, y0 + h), (-w / 2, y0 + h - c), (-w / 2, y0 + c)]
def cyl(m, a, b, r, n=20, r2=None):
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(d, u); t = np.linspace(0, 2 * np.pi, n, endpoint=False); R = np.outer(np.cos(t), u) + np.outer(np.sin(t), v); r2 = r if r2 is None else r2
    A, B = a + R * r, b + R * r2; V, N = np.concatenate([A, B]), np.concatenate([R, R]); F = np.array([x for i in range(n) for x in ((i, (i + 1) % n, n + (i + 1) % n), (i, n + (i + 1) % n, n + i))]); put(m, V, N, fix(V, N, F))
    for C, c, s in ((A, a, -1), (B, b, 1)): V = np.concatenate([[c], C]); N = np.repeat((d * s)[None], n + 1, 0); F = np.array([(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]); put(m, V, N, fix(V, N, F))
def shrink(L, d, fm=None):      # контур внутрь на d
    t = np.roll(L, -1, 0) - np.roll(L, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); return L - np.stack([t[:, 1], -t[:, 0]], 1) * d
gap = lambda L, d: shrink(L, -d)
def grid(m, fm, s, t, back=False):      # гладкая поверхность сеткой s × t
    A, B = np.meshgrid(s, t, indexing="ij"); V = fm(A, B); N = nrm(fm, A, B) * (-1 if back else 1); a, b = A.shape; i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij"); i, j = i.ravel(), j.ravel(); I = i * b + j
    F = np.concatenate([np.stack([I, I + b, I + b + 1], 1), np.stack([I, I + b + 1, I + 1], 1)]); V, N = V.reshape(-1, 3), N.reshape(-1, 3); put(m, V, N, fix(V, N, F))
def export(path):      # RF=<мм> — делить грани, пока хорда отходит от кривой больше RF
    import os; RF = float(os.environ.get("RF", 0)) * 1e-3
    bpy.ops.wm.read_factory_settings(use_empty=True); M, tot = {}, 0
    for nm, g in NODES.items():
        V, N, F, I, b = [], [], [], [], 0; me = bpy.data.meshes.new(nm)
        for i, k in enumerate(g):
            if k not in M: M[k] = bpy.data.materials.new(k)
            me.materials.append(M[k])
            for v, n, f in g[k]: V.append(v); N.append(n); F.append(f + b); I.append(np.full(len(f), i)); b += len(v)
        V, N, F, I = map(np.concatenate, (V, N, F, I)); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) > 1e-10; F, I = F[a], I[a]; N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        if RF > 0: import pn_ref; n0 = len(F); V, N, F, I = pn_ref.refine(V, N, F, I, RF * (3.5 if nm == "floor" else 1.)); print(f"  {nm}: {n0} → {len(F)}")
        me.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], F.tolist()); me.polygons.foreach_set("material_index", I.astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.normals_split_custom_set_from_vertices(np.stack([N[:, 0], -N[:, 2], N[:, 1]], 1).tolist())
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(nm, me)); tot += len(F); print(f"{nm:10} граней {len(F):7}  x {V[:, 0].min():.3f}…{V[:, 0].max():.3f}  y {V[:, 1].min():.3f}…{V[:, 1].max():.3f}  z {V[:, 2].min():.3f}…{V[:, 2].max():.3f}", {k: sum(len(f) for _, _, f in g[k]) for k in g})
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_texcoords=False, export_normals=True); print("граней всего", tot)
