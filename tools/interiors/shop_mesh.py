"""Сборка сеток торгового оборудования (автоматы, банкоматы) на numpy: коробки со снятыми кромками, рамы, тела вращения, трубки, пакеты.
Оси предмета: x — вправо от смотрящего, y — вверх, z — к смотрящему, метры. Направление граней выправляется по нормалям при выгрузке.
Вершина несёт: цвет, шероховатость, металл, вид рельефа (0 гладко, 1 порошковая краска, 2 фольга, 3 матовый пластик), свечение, развёртку атласа."""
import json, math, struct
import numpy as np
PI = math.pi
def V(*a): return np.array(a, float)
def lin(c):
    if isinstance(c, str): c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = np.array(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def nrm(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)

class Mat:
    def __init__(s, c="#ffffff", rough=0.5, metal=0.0, det=0, em=0.0): s.c = lin(c); s.r = rough; s.m = metal; s.d = det; s.e = em
    def t(s, **k):
        q = Mat(); q.c, q.r, q.m, q.d, q.e = s.c, s.r, s.m, s.d, s.e
        for a, b in k.items(): setattr(q, a, lin(b) if a == "c" and isinstance(b, str) else b)
        return q

def rot(ax, a):
    c, s = math.cos(a), math.sin(a); i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[ax]; R = np.eye(4); R[i, i] = R[j, j] = c; R[i, j] = -s; R[j, i] = s; return R
def mov(x, y, z): R = np.eye(4); R[:3, 3] = (x, y, z); return R

class Mesh:
    def __init__(s, white=(0.5, 0.5)): s.P, s.N, s.U, s.A, s.F, s.G = [], [], [], [], [], []; s.n = 0; s.X = [np.eye(4)]; s.white = white; s.g = 0
    def push(s, *Ms):
        X = s.X[-1]
        for m in Ms: X = X @ m
        s.X.append(X); return s
    def pop(s): s.X.pop()
    def __enter__(s): return s
    def __exit__(s, *a): s.pop()
    def add(s, P, N, F, mat, uv=None, tint=None):
        P, N, F = np.asarray(P, float), np.asarray(N, float), np.asarray(F, int); X = s.X[-1]; k = len(P)
        s.P.append(P @ X[:3, :3].T + X[:3, 3]); s.N.append(nrm(N @ X[:3, :3].T)); s.U.append(np.tile(s.white, (k, 1)) if uv is None else np.asarray(uv, float))
        c = np.tile(mat.c, (k, 1)) if tint is None else np.broadcast_to(mat.c * tint, (k, 3)); s.A.append(np.hstack([c, np.tile([mat.r, mat.m, mat.d, mat.e], (k, 1))])); s.F.append(F + s.n); s.G.append(np.full(k, s.g)); s.n += k
    # ---- простые формы
    def rect(s, o, u, v, mat, step=None, uv=None, nn=None, n=(1, 1)):
        """Прямоугольник: угол o, стороны u и v, нормаль u×v (или nn). uv — (u0, v0, u1, v1) атласа: v вниз."""
        o, u, v = V(*o), V(*u), V(*v); nu, nv = n
        if step: nu, nv = max(1, round(np.linalg.norm(u) / step)), max(1, round(np.linalg.norm(v) / step))
        a, b = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); a, b = a.ravel(), b.ravel(); P = o + a[:, None] * u + b[:, None] * v; w = np.cross(u, v) if nn is None else V(*nn)
        i, j = np.meshgrid(np.arange(nu), np.arange(nv)); q = (j * (nu + 1) + i).ravel(); F = np.vstack([np.stack([q, q + 1, q + nu + 2], 1), np.stack([q, q + nu + 2, q + nu + 1], 1)])
        s.add(P, np.tile(w, (len(P), 1)), F, mat, None if uv is None else np.stack([uv[0] + (uv[2] - uv[0]) * a, uv[3] + (uv[1] - uv[3]) * b], 1))
    def box(s, x0, x1, y0, y1, z0, z1, mat, b=0.0015, skip="", step=None, uv=None):
        """Коробка со снятыми кромками; skip — ненужные грани из l r d u b f; uv — картинка на передней грани."""
        lo, hi = V(x0, y0, z0), V(x1, y1, z1); b = min(b, *(hi - lo) * 0.49); c = (lo + hi) / 2; h = (hi - lo) / 2; bv = lambda ax, sg: 0.0 if key[(ax, sg)] in skip else b; key = {(0, -1): "l", (0, 1): "r", (1, -1): "d", (1, 1): "u", (2, -1): "b", (2, 1): "f"}
        idx = {}; P = []; N = []
        for ax in range(3):
            for sg in (-1, 1):
                for sa in (-1, 1):
                    for sb in (-1, 1):
                        a1, a2 = [i for i in range(3) if i != ax]; p = c.copy(); p[ax] += sg * h[ax]; p[a1] += sa * (h[a1] - bv(a1, sa)); p[a2] += sb * (h[a2] - bv(a2, sb)); n = np.zeros(3); n[ax] = sg; k = [0, 0, 0]; k[ax] = sg; k[a1] = sa; k[a2] = sb; idx[(ax, *k)] = len(P); P.append(p); N.append(n)
        F = []; quad = lambda a, b_, c_, d: F.extend([(a, b_, c_), (a, c_, d)])
        for ax in range(3):
            a1, a2 = [i for i in range(3) if i != ax]
            for sg in (-1, 1):
                if key[(ax, sg)] in skip: continue
                if step or (uv is not None and ax == 2 and sg == 1):
                    p = c.copy(); p[ax] += sg * h[ax]; p[a1] -= h[a1] - bv(a1, -1); p[a2] -= h[a2] - bv(a2, -1); u = np.zeros(3); u[a1] = 2 * h[a1] - bv(a1, -1) - bv(a1, 1); v = np.zeros(3); v[a2] = 2 * h[a2] - bv(a2, -1) - bv(a2, 1); n = np.zeros(3); n[ax] = sg
                    s.rect(p, u, v, mat, step, uv if ax == 2 and sg == 1 else None, n); continue
                g = lambda sa, sb: idx[(ax, *[sg if i == ax else sa if i == a1 else sb for i in range(3)])]; quad(g(-1, -1), g(1, -1), g(1, 1), g(-1, 1))
        if b > 0:
            for ax in range(3):                                            # кромки вдоль оси ax
                a1, a2 = [i for i in range(3) if i != ax]
                for s1 in (-1, 1):
                    for s2 in (-1, 1):
                        if key[(a1, s1)] in skip or key[(a2, s2)] in skip: continue
                        def g(face, sx): k = [0, 0, 0]; k[ax] = sx; k[a1] = s1; k[a2] = s2; return idx[(face, *k)]
                        quad(g(a1, -1), g(a1, 1), g(a2, 1), g(a2, -1))
            for a in (-1, 1):
                for b_ in (-1, 1):
                    for c_ in (-1, 1):
                        if key[(0, a)] in skip or key[(1, b_)] in skip or key[(2, c_)] in skip: continue
                        F.append((idx[(0, a, b_, c_)], idx[(1, a, b_, c_)], idx[(2, a, b_, c_)]))
        if F: s.add(P, N, F, mat)
    def holed(s, x0, x1, y0, y1, z, holes, mat, step=0.04, back=None):
        """Лицевая панель на высоте z с прямоугольными вырезами holes: (x0, x1, y0, y1)."""
        def cuts(a, b, extra):
            e = sorted({a, b, *[q for q in extra if a < q < b]}); o = []
            for p, q in zip(e[:-1], e[1:]): n = max(1, round((q - p) / step)); o += list(np.linspace(p, q, n + 1)[:-1])
            return np.array(o + [b])
        X, Y = cuts(x0, x1, [h[i] for h in holes for i in (0, 1)]), cuts(y0, y1, [h[i] for h in holes for i in (2, 3)]); nx = len(X); P = np.stack([np.tile(X, len(Y)), np.repeat(Y, nx), np.full(nx * len(Y), z)], 1); F = []
        for j in range(len(Y) - 1):
            for i in range(nx - 1):
                cx, cy = (X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2
                if any(h[0] < cx < h[1] and h[2] < cy < h[3] for h in holes): continue
                q = j * nx + i; F += [(q, q + 1, q + nx + 1), (q, q + nx + 1, q + nx)]
        s.add(P, np.tile([0, 0, 1.0], (len(P), 1)), F, mat)
    def well(s, x0, x1, y0, y1, z0, z1, mat, step=None, sides="lrdub", back=None):
        """Углубление: стенки, обращённые внутрь; дно — на z0."""
        w, h, d = x1 - x0, y1 - y0, z1 - z0
        for k, o, u, v, n in (("l", (x0, y0, z0), (0, 0, d), (0, h, 0), (1, 0, 0)), ("r", (x1, y0, z0), (0, 0, d), (0, h, 0), (-1, 0, 0)), ("d", (x0, y0, z0), (w, 0, 0), (0, 0, d), (0, 1, 0)), ("u", (x0, y1, z0), (w, 0, 0), (0, 0, d), (0, -1, 0)), ("b", (x0, y0, z0), (w, 0, 0), (0, h, 0), (0, 0, 1))):
            if k in sides: s.rect(o, u, v, back if (k == "b" and back) else mat, step, None, n)
    # ---- обводы
    @staticmethod
    def rrect(w, h, r, seg=5):
        """Скруглённый прямоугольник против часовой стрелки: точки и нормали."""
        r = min(r, w / 2 - 1e-5, h / 2 - 1e-5); P = []; N = []
        for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, PI / 2), (-w / 2 + r, -h / 2 + r, PI), (w / 2 - r, -h / 2 + r, 1.5 * PI)):
            for a in np.linspace(a0, a0 + PI / 2, seg + 1): n = (math.cos(a), math.sin(a)); P.append((cx + r * n[0], cy + r * n[1])); N.append(n)
        return np.array(P), np.array(N)
    def sweep(s, cx, cy, w, h, r, prof, mat, seg=5, soft=0.0035, long=0.0):
        """Обвод профилем prof [(отступ внутрь, z)…] по скруглённому прямоугольнику. Короткие отрезки профиля — скруглённые кромки."""
        C, Nn = s.rrect(w, h, r, seg)
        if long:                                                          # дробление длинных сторон (для расчёта света)
            P2, N2 = [], []
            for i in range(len(C)):
                a, b = C[i], C[(i + 1) % len(C)]; k = max(1, int(np.linalg.norm(b - a) / long))
                for t in range(k): P2.append(a + (b - a) * t / k); N2.append(nrm(Nn[i] + (Nn[(i + 1) % len(C)] - Nn[i]) * t / k))
            C, Nn = np.array(P2), np.array(N2)
        n = len(C); prof = [V(*p) for p in prof]; T = [prof[i + 1] - prof[i] for i in range(len(prof) - 1)]; L = [np.linalg.norm(t) for t in T]; W = [V(-t[1], -t[0]) / max(l, 1e-9) * -1 for t, l in zip(T, L)]      # нормаль отрезка: (наружу, z)
        for i in range(len(T)):
            na, nb = W[i], W[i]
            if L[i] < soft: na = W[i - 1] if i > 0 and L[i - 1] >= soft else nrm(W[i] + (W[i - 1] if i > 0 else W[i])); nb = W[i + 1] if i + 1 < len(T) and L[i + 1] >= soft else nrm(W[i] + (W[i + 1] if i + 1 < len(T) else W[i]))
            P = []; N = []
            for p, w_ in ((prof[i], na), (prof[i + 1], nb)):
                P.append(np.column_stack([C - Nn * p[0] + (cx, cy), np.full(n, p[1])])); N.append(np.column_stack([Nn * w_[0], np.full(n, w_[1])]))
            q = np.arange(n); q1 = (q + 1) % n; s.add(np.vstack(P), np.vstack(N), np.vstack([np.stack([q, q1, q1 + n], 1), np.stack([q, q1 + n, q + n], 1)]), mat)
    def slab(s, cx, cy, w, h, r, z0, z1, mat, b=0.0015, uv=None, seg=5, cap=None):
        """Плитка со скруглёнными углами и снятой кромкой, uv — картинка на лицевой стороне."""
        s.sweep(cx, cy, w, h, r, [(0, z0), (0, z1 - b), (b * 0.3, z1 - b * 0.3), (b, z1)], mat, seg); C, Nn = s.rrect(w, h, r, seg); C = C - Nn * b; n = len(C); P = np.vstack([np.column_stack([C, np.full(n, 0.0)]), [[0, 0, 0]]]); q = np.arange(n)
        U = None if uv is None else np.stack([uv[0] + (uv[2] - uv[0]) * (P[:, 0] / w + 0.5), uv[3] + (uv[1] - uv[3]) * (P[:, 1] / h + 0.5)], 1); s.add(P + (cx, cy, z1), np.tile([0, 0, 1.0], (n + 1, 1)), np.stack([q, (q + 1) % n, np.full(n, n)], 1), cap or mat, U)
    def lathe(s, prof, mat, seg=24, uv=None, crease=35, mats=None, caps=False):
        """Тело вращения вокруг y: prof [(r, y)…]; mats — {номер отрезка: материал}, uv — {номер отрезка: прямоугольник атласа}."""
        prof = np.array(prof, float); T = np.diff(prof, axis=0); W = nrm(np.stack([T[:, 1], -T[:, 0]], 1)); a = np.linspace(0, 2 * PI, seg + 1); ca, sa = np.sin(a), np.cos(a); cr = math.cos(math.radians(crease))
        for i in range(len(T)):
            na = nrm(W[i] + W[i - 1]) if i > 0 and W[i] @ W[i - 1] > cr else W[i]; nb = nrm(W[i] + W[i + 1]) if i + 1 < len(T) and W[i] @ W[i + 1] > cr else W[i]; P = []; N = []
            for p, w in ((prof[i], na), (prof[i + 1], nb)): P.append(np.stack([p[0] * ca, np.full(seg + 1, p[1]), p[0] * sa], 1)); N.append(np.stack([w[0] * ca, np.full(seg + 1, w[1]), w[0] * sa], 1))
            q = np.arange(seg); F = []; k = seg + 1
            if prof[i][0] > 1e-6: F.append(np.stack([q, q + 1, q + k + 1], 1))
            if prof[i + 1][0] > 1e-6: F.append(np.stack([q, q + k + 1, q + k], 1))
            if not F: continue
            U = None
            if uv and i in uv: r = uv[i]; t = ((a / (2 * PI)) + 0.5) % 1.0; t[-1] = t[0]; t = a / (2 * PI); u = r[0] + (r[2] - r[0]) * t; va = r[4] if len(r) > 4 else r[3]; vb = r[5] if len(r) > 4 else r[1]; U = np.vstack([np.stack([u, np.full(k, va)], 1), np.stack([u, np.full(k, vb)], 1)])
            s.add(np.vstack(P), np.vstack(N), np.vstack(F), (mats or {}).get(i, mat), U)
    def tube(s, pts, r, mat, seg=8, closed=False, caps=True):
        P = np.asarray(pts, float); n = len(P); T = np.empty_like(P); T[1:-1] = P[2:] - P[:-2]; T[0] = P[1] - P[0]; T[-1] = P[-1] - P[-2]
        T = nrm(T); u = np.cross(T[0], (0, 1, 0) if abs(T[0][1]) < 0.9 else (1, 0, 0)); u = nrm(u); Q = []; N = []; a = np.arange(seg) * 2 * PI / seg
        for i in range(n):
            u = nrm(u - T[i] * (u @ T[i])); v = np.cross(T[i], u); d = np.outer(np.cos(a), u) + np.outer(np.sin(a), v); Q.append(P[i] + d * r); N.append(d)
        F = []
        for i in range(n - 1): q = np.arange(seg); q1 = (q + 1) % seg; F.append(np.vstack([np.stack([q, q1, q1 + seg], 1), np.stack([q, q1 + seg, q + seg], 1)]) + i * seg)
        s.add(np.vstack(Q), np.vstack(N), np.vstack(F), mat)
        if caps and not closed:
            for i, sg in ((0, -1), (n - 1, 1)): q = np.arange(seg); s.add(np.vstack([Q[i], P[i]]), np.tile(T[i] * sg, (seg + 1, 1)), np.stack([q, (q + 1) % seg, np.full(seg, seg)], 1), mat)
    def cyl(s, p, q, r, mat, seg=16, b=0.0):
        """Цилиндр от p до q с торцами."""
        p, q = V(*p), V(*q); L = np.linalg.norm(q - p); d = (q - p) / L; x = nrm(np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))); R = np.eye(4); R[:3, 0] = x; R[:3, 1] = d; R[:3, 2] = np.cross(x, d); R[:3, 3] = p; b = min(b, r * 0.5, L * 0.4)
        with s.push(R): s.lathe([(0, 0), (r - b, 0), (r, b), (r, L - b), (r - b, L), (0, L)] if b else [(0, 0), (r, 0), (r, L), (0, L)], mat, seg)
    def grid(s, P, mat, uv=None, tint=None, flip=False, both=False):
        """Поверхность по сетке точек P[i, j]; нормали — по соседям."""
        nv, nu = P.shape[:2]; du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); N = nrm(np.cross(du, dv)) * (-1 if flip else 1); i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1)); q = (j * nu + i).ravel(); F = np.vstack([np.stack([q, q + 1, q + nu + 1], 1), np.stack([q, q + nu + 1, q + nu], 1)]); s.add(P.reshape(-1, 3), N.reshape(-1, 3), F, mat, None if uv is None else uv.reshape(-1, 2), tint)
    def raw(s, D, mat):
        s.add(D[0], D[1], D[2], mat)
    def tally(s):
        """Граней по меткам (для бюджета)."""
        o = {}
        for f, g in zip(s.F, s.G): o[int(g[0])] = o.get(int(g[0]), 0) + len(f)
        return o
    def count(s): return sum(len(f) for f in s.F)
    def cat(s):
        P, N, U, A, F, G = (np.concatenate(q) for q in (s.P, s.N, s.U, s.A, s.F, s.G)); g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); ok = np.linalg.norm(g, axis=1) > 1e-12; F, g = F[ok], g[ok]
        fl = (g * N[F].sum(1)).sum(1) < 0; F[fl] = F[fl][:, ::-1]; return P, N, U, A, F, G                                                     # наружу — против часовой стрелки

def fillet(pts, rad, n=6):
    """Ломаная со скруглёнными углами."""
    pts = [V(*p) for p in pts]; o = [pts[0]]
    for a, b, c in zip(pts[:-2], pts[1:-1], pts[2:]):
        u, v = a - b, c - b; r = min(rad, np.linalg.norm(u) * 0.45, np.linalg.norm(v) * 0.45); p, q = b + nrm(u) * r, b + nrm(v) * r
        for t in np.linspace(0, 1, n + 1): o.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    return np.array(o + [pts[-1]])

def bag(w, h, t, nu, nv, rng, seam=0.011, fold=1.0):
    """Пакет-подушка: две стороны (перед +z, зад −z), сварные швы сверху и снизу, складки у швов и углов. Низ шва — y = 0."""
    u = np.linspace(-1, 1, nu); y = np.concatenate([np.linspace(0, seam, 3)[:-1], seam + (h - 2 * seam) * (0.5 - 0.5 * np.cos(np.linspace(0, PI, nv))) , np.linspace(h - seam, h, 3)[1:]]); U, Y = np.meshgrid(u, y); s = np.clip((Y - seam) / (h - 2 * seam), 0, 1); e = np.clip(4 * s * (1 - s), 0, 1)
    body = e ** 0.42 * (1 - np.abs(U) ** 2.6) ** 0.75; pinch = 1 - 0.075 * e ** 0.6 * (1 + 0.15 * np.sin(s * 7 + rng.uniform(0, 6)))
    ph = rng.uniform(0, 6.28, 8); d0, d1 = s * h, (1 - s) * h; wr = np.zeros_like(U)
    for k, (d, a) in enumerate(((d0, 0), (d1, 3))): wr += np.exp(-d / (0.16 * h)) * (np.sin(U * (9 + k * 2) + ph[a]) + 0.6 * np.sin(U * 17 + ph[a + 1] + d * 60)) * 0.5
    wr += 0.45 * np.sin(U * 5 + s * 6 + ph[6]) * np.sin(s * 11 - U * 3 + ph[7]) * np.abs(U); edge = np.exp(-(1 - np.abs(U)) * 7) * np.sin(s * 34 + ph[2] + np.sign(U)) * 0.8; out = []
    for sg in (1, -1):
        z = sg * (t / 2 * body + 0.0025 * fold * e ** 0.3 * (wr + edge) * (1 - np.abs(U) ** 8)); inseam = ((Y < seam) | (Y > h - seam)); z = np.where(inseam, sg * 0.0004, z); x = U * w / 2 * np.where(inseam, 1.0, pinch); out.append(np.stack([x, Y, z], -1))
    bend = rng.uniform(-0.006, 0.006); return [o + np.stack([np.zeros_like(U), np.zeros_like(U), bend * (Y / h) ** 2 + 0.002 * np.sin(U * 2.2 + ph[4]) * (Y > h - seam)], -1) for o in out], (U + 1) / 2, Y / h

_txt = {}
def text3d(text, font, size, depth, bevel=0.0002, res=3, sp=1.0):
    """Объёмные буквы из контуров шрифта: (P, N, F), середина строки на x = 0, низ прописных — y = 0, лицо на z = depth."""
    key = (text, font, size, depth, bevel, res, sp)
    if key in _txt: return _txt[key]
    import bpy
    if not _txt: bpy.ops.wm.read_factory_settings(use_empty=True)
    c = bpy.data.curves.new("t", "FONT"); c.body = text; c.font = bpy.data.fonts.load(font, check_existing=True); c.size = size; c.extrude = max(depth / 2 - bevel, 0); c.bevel_depth = bevel; c.bevel_resolution = 0; c.resolution_u = res; c.align_x = "CENTER"; c.space_character = sp
    o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = o.to_mesh(); me.calc_loop_triangles(); P = np.array([v.co[:] for v in me.vertices]); F = np.array([t.vertices[:] for t in me.loop_triangles]); P[:, 2] += depth / 2
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); keep = (np.linalg.norm(n, axis=1) > 1e-14); F, n = F[keep], nrm(n[keep]); keep = n[:, 2] > -0.5; F, n = F[keep], n[keep]; _txt[key] = (P[F].reshape(-1, 3), np.repeat(n, 3, 0), np.arange(len(F) * 3).reshape(-1, 3)); return _txt[key]

def weld(P, N, U, A, F, X):
    """Слить одинаковые вершины."""
    k = np.hstack([np.round(P * 2e5), np.round(N * 200), np.round(U * 16384), np.round(A * 400), np.round(X * 600)]).astype("i8"); _, a, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); return P[a], N[a], U[a], A[a], inv.ravel()[F], X[a]

def save(path, surf):
    """surf: [(имя, P, N, U, A, L, F)…]; L — свет подсветки rgb (0…1) и затенение."""
    head = []; blob = b""
    for name, P, N, U, A, L, F in surf:
        u8 = lambda q: np.clip(np.round(q * 255), 0, 255).astype("u1"); c = np.hstack([np.sqrt(np.clip(A[:, :3], 0, 1)), np.clip(A[:, 6:7], 0, 1)]); c0 = np.hstack([np.sqrt(np.clip(L[:, :3], 0, 1)), np.clip(L[:, 3:4], 0, 1)])
        u2 = np.stack([A[:, 3], A[:, 4] * 0.9 + A[:, 5]], 1); parts = [P.astype("<f4"), N.astype("<f4"), U.astype("<f4"), u2.astype("<f4"), c.astype("<f4"), u8(c0), F[:, ::-1].astype("<i4")]; off = []
        for p in parts: off.append(len(blob)); blob += p.tobytes()
        head.append(dict(name=name, nv=len(P), ni=int(F.size), off=off))
    h = json.dumps(head).encode(); h += b" " * (-len(h) % 4); open(path, "wb").write(struct.pack("<I", len(h)) + h + blob)
