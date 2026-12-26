"""Сетки для моделей техники на numpy: трубы, скруглённые тела, подушки со швами, листы с вырезами, протяжки. Оси игры: x — влево, y — вверх, z — вперёд; нормали гладкие, рёбра с фаской."""
import bpy, numpy as np
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def pchip(x, y, q):
    x, y = np.asarray(x, float), np.asarray(y, float); h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    q = np.clip(q, x[0], x[-1]); i = np.clip(np.searchsorted(x, q) - 1, 0, len(h) - 1); t = (q - x[i]) / h[i]
    return (1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1]
def fix(V, N, F):
    f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); b = (f * (N[F[:, 0]] + N[F[:, 1]] + N[F[:, 2]])).sum(1) < 0; F = F.copy(); F[b] = F[b][:, [0, 2, 1]]; return F
def rot(ax, deg):
    a = np.radians(deg); u = unit(ax); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def bend(P, R, n=8):      # ломаная со скруглёнными углами радиуса R (число или список по внутренним точкам)
    P = [np.array(p, float) for p in P]; o = [P[0]]
    for i in range(1, len(P) - 1):
        r = R[i - 1] if isinstance(R, (list, tuple)) else R; a, b, c = P[i - 1], P[i], P[i + 1]; u, v = unit(a - b), unit(c - b); w = np.arccos(np.clip(u @ v, -1, 1))
        if w > 3.12 or r <= 0: o.append(b); continue
        d = min(r / np.tan(w / 2), np.linalg.norm(a - b) * .49, np.linalg.norm(c - b) * .49); r = d * np.tan(w / 2); e = unit(u + v); q = b + e * (r / np.sin(w / 2)); s, t = b + u * d - q, b + v * d - q; A = np.arccos(np.clip(unit(s) @ unit(t), -1, 1)); m = max(2, int(np.ceil(A / (np.pi / 2) * n)))
        for j in range(m + 1): k = j / m; o.append(q + (np.sin((1 - k) * A) * s + np.sin(k * A) * t) / np.sin(A))
    o.append(P[-1]); return np.array(o)
def bend_loop(P, R, n=8):      # то же для замкнутой ломаной
    k = len(P); mid = (np.array(P[0], float) + np.array(P[-1], float)) / 2; o = bend([mid] + list(P) + [mid], R if not isinstance(R, (list, tuple)) else list(R), n); return o[:-1]
def rrect(w, h, r, n=6, cx=0., cy=0.):
    o = []
    for (sx, sy, a) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1): t = np.radians(a + 90 * i / n); o.append((cx + sx * (w / 2 - r) + r * np.cos(t), cy + sy * (h / 2 - r) + r * np.sin(t)))
    return np.array(o)
def dens(L, st, closed=True):
    L = np.asarray(L, float); o = []; n = len(L)
    for i in range(n if closed else n - 1):
        a, b = L[i], L[(i + 1) % n]; m = max(1, int(np.ceil(np.linalg.norm(b - a) / st - 1e-6))); o += [a + (b - a) * j / m for j in range(m)]
    if not closed: o.append(L[-1])
    o = np.array(o); k = np.linalg.norm(o - np.roll(o, 1, 0), axis=1) > 1e-6
    if not closed: k[0] = True
    return o[k]
def inside(p, poly):
    x, y = p[:, 0][:, None], p[:, 1][:, None]; a, b = poly, np.roll(poly, -1, 0); c = (a[None, :, 1] > y) != (b[None, :, 1] > y); d = np.where(b[:, 1] == a[:, 1], 1e-12, b[:, 1] - a[:, 1]); xx = (b[:, 0] - a[:, 0])[None] * (y - a[None, :, 1]) / d[None] + a[None, :, 0]; return ((c & (x < xx)).sum(1) % 2) == 1
class Kit:
    def __init__(s): s.N = {}; s.cur = None; s.R = np.eye(3); s.T = np.zeros(3)
    def node(s, name): s.cur = s.N.setdefault(name, {}); s.at(); return s
    def at(s, T=(0, 0, 0), R=None): s.T = np.array(T, float); s.R = np.eye(3) if R is None else R; return s
    def put(s, m, V, N, F):
        V, N, F = np.asarray(V, float).reshape(-1, 3), np.asarray(N, float).reshape(-1, 3), np.asarray(F, int).reshape(-1, 3)
        if len(F): s.cur.setdefault(m, []).append((V @ s.R.T + s.T, unit(N) @ s.R.T, fix(V, N, F)))
    def surf(s, m, P, cu=False, cv=False, out=None, sgn=1, N=None):      # сетка точек [nu, nv, 3]
        P = np.asarray(P, float); a, b = P.shape[:2]
        if N is None:
            du = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if cu else np.gradient(P, axis=0); dv = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if cv else np.gradient(P, axis=1); N = unit(np.cross(du, dv)) * sgn
            if out is not None and (N * (P - np.asarray(out, float))).sum() < 0: N = -N
        i, j = np.meshgrid(np.arange(a if cu else a - 1), np.arange(b if cv else b - 1), indexing="ij"); i, j = i.ravel(), j.ravel(); I = lambda x, y: (x % a) * b + (y % b); A, B, C, D = I(i, j), I(i + 1, j), I(i + 1, j + 1), I(i, j + 1); s.put(m, P, N, np.concatenate([np.stack([A, B, C], 1), np.stack([A, C, D], 1)]))
    def frames(s, P, closed, up=None):
        t = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0)); n = len(P)
        if up is not None: u = np.asarray(up, float); u = np.broadcast_to(u, t.shape); a = unit(u - t * (u * t).sum(1, keepdims=True)); return t, a, np.cross(t, a)
        a = np.zeros_like(t); q = np.cross(t[0], [0, 1, 0] if abs(t[0][1]) < .9 else [1, 0, 0]); a[0] = unit(q)
        for i in range(1, n): v = a[i - 1] - t[i] * (a[i - 1] @ t[i]); a[i] = unit(v)
        if closed:
            v = a[-1] - t[0] * (a[-1] @ t[0]); v = unit(v); w = np.arctan2(np.cross(v, a[0]) @ t[0], v @ a[0])
            for i in range(n): k = w * i / n; a[i] = a[i] * np.cos(k) + np.cross(t[i], a[i]) * np.sin(k)
        return t, a, np.cross(t, a)
    def tube(s, m, P, r, n=14, closed=False, caps=True):
        P = np.asarray(P, float); t, a, b = s.frames(P, closed); r = np.broadcast_to(np.asarray(r, float), (len(P),)); w = np.linspace(0, 2 * np.pi, n, endpoint=False); D = a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None]; s.surf(m, P[:, None] + D * r[:, None, None], closed, True, N=D)
        if not closed and caps:
            for i, g in ((0, -1), (-1, 1)): V = np.concatenate([P[i][None], P[i] + D[i] * r[i]]); s.put(m, V, np.repeat((t[i] * g)[None], n + 1, 0), [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)])
    def cyl(s, m, a, b, r, n=20, r2=None, ch=0.):      # цилиндр с фаской
        a, b = np.array(a, float), np.array(b, float); d = unit(b - a); L = np.linalg.norm(b - a); r2 = r if r2 is None else r2; s.lathe(m, [(0, 0), (r - ch, 0), (r, ch), (r2, L - ch), (r2 - ch, L), (0, L)] if ch > 0 else [(0, 0), (r, 0), (r2, L), (0, L)], a, d, n)
    def lathe(s, m, prof, o, ax, n=32, cr=32.):      # тело вращения: (радиус, вдоль оси); рёбра круче cr — острые
        d = unit(ax); o = np.asarray(o, float); u = unit(np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0])); v = np.cross(d, u); w = np.linspace(0, 2 * np.pi, n, endpoint=False); R = np.outer(np.cos(w), u) + np.outer(np.sin(w), v); p = np.array(prof, float); e = np.diff(p, axis=0); en = unit(np.stack([e[:, 1], -e[:, 0]], 1)); c = np.cos(np.radians(cr))
        for i in range(len(e)):
            if np.linalg.norm(e[i]) < 1e-9: continue
            na = unit(en[i] + en[i - 1]) if i > 0 and en[i] @ en[i - 1] > c else en[i]; nb = unit(en[i] + en[i + 1]) if i + 1 < len(e) and en[i] @ en[i + 1] > c else en[i]
            P = np.stack([o + R * p[i, 0] + d * p[i, 1], o + R * p[i + 1, 0] + d * p[i + 1, 1]]); N = np.stack([R * na[0] + d * na[1], R * nb[0] + d * nb[1]]); s.surf(m, P, False, True, N=N)
    def sweep(s, m, P, prof, up, closed=False, cr=32., caps=True):      # сечение [(вбок, вверх)] вдоль линии; up — «вверх» сечения
        P = np.asarray(P, float); t, a, b = s.frames(P, closed, up); Q = np.array(prof, float); k = len(Q); e = np.roll(Q, -1, 0) - Q; en = unit(np.stack([e[:, 1], -e[:, 0]], 1)); ar = np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1]); en *= np.sign(ar); c = np.cos(np.radians(cr))
        vn = lambda i, j: unit(en[i] + en[j]) if en[i] @ en[j] > c else en[i]
        for i in range(k):
            j = (i + 1) % k; na, nb = vn(i, i - 1), vn(i, j); s.surf(m, np.stack([P + b * Q[i, 0] + a * Q[i, 1], P + b * Q[j, 0] + a * Q[j, 1]], 1), closed, False, N=np.stack([b * na[0] + a * na[1], b * nb[0] + a * nb[1]], 1))
        if not closed and caps:
            f = np.array([q for q in delaunay_2d_cdt([Vector(q) for q in Q], [(i, (i + 1) % k) for i in range(k)], [], 1, 1e-8)[2] if len(q) == 3])
            for i, g in ((0, -1), (-1, 1)): s.put(m, P[i] + b[i] * Q[:, :1] + a[i] * Q[:, 1:], np.repeat((t[i] * g)[None], k, 0), f)
    def plate(s, m, poly, th, o=(0, 0, 0), u=(1, 0, 0), v=(0, 1, 0), holes=(), ch=.0012, fm=None, back=True, st=0.):      # лист: контур в осях u, v, толщина назад от лица; fm(q, h) — своя поверхность
        o, u, v = np.asarray(o, float), unit(u), unit(v); n = np.cross(u, v); L = [np.asarray(l, float) for l in (poly, *holes)]
        if fm is None: fm = lambda q, h: o + q[:, :1] * u + q[:, 1:] * v + n * h
        E, b = [], 0
        def shr(l, d):
            t = unit(np.roll(l, -1, 0) - np.roll(l, 1, 0)); ar = np.sum(l[:, 0] * np.roll(l[:, 1], -1) - np.roll(l[:, 0], -1) * l[:, 1]); return l - np.stack([t[:, 1], -t[:, 0]], 1) * d * np.sign(ar)
        I = [shr(L[0], ch)] + [shr(l, -ch) for l in L[1:]]; P = np.concatenate(I)
        for l in I: E += [(b + i, b + (i + 1) % len(l)) for i in range(len(l))]; b += len(l)
        if st > 0:
            lo, hi = I[0].min(0), I[0].max(0); g = np.stack(np.meshgrid(np.arange(lo[0] + st / 2, hi[0], st), np.arange(lo[1] + st / 2, hi[1], st)), -1).reshape(-1, 2); k = inside(g, I[0])
            for h in I[1:]: k &= ~inside(g, h)
            P = np.concatenate([P, g[k]])
        w, _, f, *_ = delaunay_2d_cdt([Vector(q) for q in P], E, [], 0, 1e-7); w = np.array([tuple(q) for q in w]); f = np.array([q for q in f if len(q) == 3]); c = w[f].mean(1); k = inside(c, I[0])
        for h in I[1:]: k &= ~inside(c, h)
        f = f[k]
        def nr(q, h): e = 1e-3; x = fm(q + [e, 0], h) - fm(q - [e, 0], h); y = fm(q + [0, e], h) - fm(q - [0, e], h); return unit(np.cross(x, y))
        N = nr(w, 0.); s.put(m, fm(w, 0.), N, f)
        if back: s.put(m, fm(w, -th), -N, f)
        for i, l in enumerate(L):
            g = 1 if i == 0 else -1; a = fm(I[i], 0.); b_, c_ = fm(l, -ch), fm(l, -th); na = nr(l, 0.); t = unit(np.roll(b_, -1, 0) - np.roll(b_, 1, 0)); ar = np.sum(l[:, 0] * np.roll(l[:, 1], -1) - np.roll(l[:, 0], -1) * l[:, 1]); o_ = np.cross(t, na) * np.sign(ar) * g; s.surf(m, np.stack([a, b_], 1), True, False, N=np.stack([na, o_], 1)); s.surf(m, np.stack([b_, c_], 1), True, False, N=np.stack([o_, o_], 1))
    def rbox(s, m, c, z, r, n=4, R=None, taper=None, disp=None, st=None):      # скруглённый брусок z = (x, y, z); disp(P, N) — смещение по нормали; st — шаг сетки граней
        z = np.asarray(z, float) / 2; r = min(r, z.min() * .999); R = np.eye(3) if R is None else R; c = np.asarray(c, float)
        def ax(h, d): q = np.linspace(0, 1, n + 1)[:-1]; a = -h + r * (1 - np.cos(q * np.pi / 2)) * 1.; k = max(1, int(np.ceil(2 * (h - r) / d))) if d else 1; return np.concatenate([a, np.linspace(-h + r, h - r, k + 1), -a[::-1]])
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3; A, B = np.meshgrid(ax(z[j], st), ax(z[k], st), indexing="ij")
            for g in (-1, 1):
                P = np.zeros(A.shape + (3,)); P[..., j], P[..., k], P[..., i] = A, B, g * z[i]; Q = np.clip(P, -z + r, z - r); N = unit(P - Q); V = Q + N * r
                if disp is not None: V = V + N * np.asarray(disp(V, N))[..., None]
                if taper is not None: V = taper(V)
                if disp is not None or taper is not None: s.surf(m, V @ R.T + c, out=c, N=None if False else unit(s._gn(V, g)) @ R.T)
                else: s.surf(m, V @ R.T + c, N=N @ R.T)
    def _gn(s, V, g): return np.cross(np.gradient(V, axis=0), np.gradient(V, axis=1)) * g
    def bolt(s, p, n, r=.0055, m="bright", hexa=False, wash=True):
        p, n = np.asarray(p, float), unit(n)
        if wash: s.lathe(m, [(0, 0), (r * 1.55, 0), (r * 1.55, .0010), (r * 1.3, .0014), (0, .0014)], p, n, 18); p = p + n * .0014
        if hexa: s.lathe(m, [(0, 0), (r, 0), (r, r * .60), (r * .86, r * .72), (0, r * .72)], p, n, 6)
        else: s.lathe(m, [(0, 0), (r, 0), (r * .96, r * .22), (r * .72, r * .46), (r * .34, r * .56), (0, r * .56)], p, n, 18, 50.); s.lathe("black", [(0, 0), (r * .30, 0), (r * .30, .0002), (0, .0002)], p + n * r * .562, n, 8)
    def export(s, path):      # RF=<мм> — делить грани, пока хорда отходит от кривой больше RF
        import bpy, os; rf = float(os.environ.get("RF", 0)) * 1e-3
        bpy.ops.wm.read_factory_settings(use_empty=True); M, tot = {}, 0
        for nm, g in s.N.items():
            V, N, F, I, b = [], [], [], [], 0; me = bpy.data.meshes.new(nm)
            for i, k in enumerate(g):
                if k not in M: M[k] = bpy.data.materials.new(k)
                me.materials.append(M[k])
                for v, n, f in g[k]: V.append(v); N.append(n); F.append(f + b); I.append(np.full(len(f), i)); b += len(v)
            V, N, F, I = map(np.concatenate, (V, N, F, I)); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) > 1e-11; F, I = F[a], I[a]
            if rf > 0: import pn_ref; n0 = len(F); V, N, F, I = pn_ref.refine(V, N, F, I, rf); print(f"  {nm}: {n0} → {len(F)}")
            me.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], F.tolist()); me.polygons.foreach_set("material_index", I.astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.normals_split_custom_set_from_vertices(np.stack([N[:, 0], -N[:, 2], N[:, 1]], 1).tolist())
            bpy.context.scene.collection.objects.link(bpy.data.objects.new(nm, me)); tot += len(F); print(f"{nm:14} граней {len(F):7}  x {V[:, 0].min():.3f}…{V[:, 0].max():.3f}  y {V[:, 1].min():.3f}…{V[:, 1].max():.3f}  z {V[:, 2].min():.3f}…{V[:, 2].max():.3f}  ", {k: sum(len(f) for _, _, f in g[k]) for k in g})
        bpy.ops.object.select_all(action="SELECT"); bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_texcoords=False, export_normals=True); print("граней всего", tot)
