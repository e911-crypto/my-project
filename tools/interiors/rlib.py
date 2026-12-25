"""Геометрия помещений на numpy: брусок с фаской и «взвешенными» нормалями, цилиндры, тела вращения, трубы, листы,
сканы glTF. Каждый предмет — отдельный «предмет обстановки» (для проверки пересечений, опоры и столкновений).
Координаты — оси модели здания (x вдоль, y вверх, z поперёк)."""
import numpy as np, math, json, os
V = lambda *a: np.array(a, dtype=np.float64)

def rot(rx=0.0, ry=0.0, rz=0.0):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Y @ X @ Z

def _box():
    """Единичный куб с фаской: 24 вершины (угол × 3 грани), нормали — граней: фаска читается как скругление."""
    vs = []; ns = []; ix = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for a in range(3):
                    n = [0, 0, 0]; n[a] = (sx, sy, sz)[a]; ix[(sx, sy, sz, a)] = len(vs); vs.append((sx, sy, sz)); ns.append(n)
    F = []
    def q(a, b, c, d, n):
        P = np.array(vs, float)[[a, b, c]] - 0.12 * (np.array(vs, float)[[a, b, c]] - np.array(ns, float)[[a, b, c]] * np.array(vs, float)[[a, b, c]] * np.array(ns, float)[[a, b, c]])
        if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), n) < 0: a, b, c, d = a, d, c, b
        F.append((a, b, c)); F.append((a, c, d))
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            k = []
            for (u, v) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                t = [0, 0, 0]; t[a] = s; t[b] = u; t[c] = v; k.append(ix[(*t, a)])
            n = [0, 0, 0]; n[a] = s; q(*k, n)
        for u in (-1, 1):                       # рёбра вдоль оси a
            for v in (-1, 1):
                t0 = [0, 0, 0]; t1 = [0, 0, 0]; t0[a] = -1; t1[a] = 1; t0[b] = t1[b] = u; t0[c] = t1[c] = v
                n = [0, 0, 0]; n[b] = u; n[c] = v
                q(ix[(*t0, b)], ix[(*t1, b)], ix[(*t1, c)], ix[(*t0, c)], n)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                k = [ix[(sx, sy, sz, a)] for a in range(3)]
                if sx * sy * sz < 0: k = k[::-1]
                F.append(tuple(k))
    return np.array(vs, float), np.array(ns, float), np.array(F)
BV, BN, BF = _box()

def rbox(h, b, n=4):
    """Короб с настоящим скруглением рёбер и углов: n звеньев на четверть. Мелкая фаска в одну грань на крупном радиусе читалась гранёной (заказчик, кадр 119)."""
    h = np.asarray(h, float); P = []; N = []; F = []; k = 0
    ax = [np.concatenate([-hh + b * (1 - np.sin((n - np.arange(n)) / n * math.pi / 4) / math.sin(math.pi / 4)), [-(hh - b)], [hh - b], hh - b * (1 - np.sin(np.arange(1, n + 1) / n * math.pi / 4) / math.sin(math.pi / 4))]) for hh in h]
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3; U, W = np.meshgrid(ax[u], ax[v], indexing="ij"); m, q = U.shape
        for sg in (-1, 1):
            p = np.zeros((m * q, 3)); p[:, a] = sg * h[a]; p[:, u] = U.ravel(); p[:, v] = W.ravel(); i = np.clip(p, -(h - b), h - b); d = p - i; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
            P.append(i + d * b); N.append(d); I, J = np.meshgrid(np.arange(m - 1), np.arange(q - 1), indexing="ij"); t = k + (I * q + J).ravel(); f = np.concatenate([np.stack([t, t + q, t + q + 1], 1), np.stack([t, t + q + 1, t + 1], 1)])
            F.append(f if sg > 0 else f[:, ::-1]); k += m * q
    return np.concatenate(P), np.concatenate(N), np.concatenate(F)

class Room:
    def __init__(s):
        s.items = []; s.outs = []; s.cur = None; s.mats = []; s.stack = [(np.eye(3), np.zeros(3))]
    # --- предмет, система координат предмета
    def item(s, name, kind="furn", col=True, at=None, ry=0.0):
        """kind: arch — стены/пол, furn — стоит на полу/мебели, wall — крепится, ceil — к потолку; at/ry — точка и поворот предмета."""
        s.cur = {"name": name, "kind": kind, "col": col, "P": [], "N": [], "UV": [], "F": [], "M": [], "n": 0, "o": V(*((0, 0, 0) if at is None else at)), "a": ry}; s.items.append(s.cur)
        s.stack = [(rot(0, ry, 0), V(*((0, 0, 0) if at is None else at)))]; return s
    def m(s, name):
        if name not in s.mats: s.mats.append(name)
        return s.mats.index(name)
    def add(s, mat, P, N, F, UV=None):
        R, t = s.stack[-1]; c = s.cur; P = np.asarray(P, float) @ R.T + t; N = np.asarray(N, float) @ R.T
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); F = np.asarray(F, np.int64)
        c["P"].append(P); c["N"].append(N); c["UV"].append(np.zeros((len(P), 2)) if UV is None else np.asarray(UV, float)); c["F"].append(F + c["n"]); c["M"].append(np.full(len(F), s.m(mat))); c["n"] += len(P)
    # --- примитивы
    def box(s, mat, size, pos, r=(0, 0, 0), b=0.002):
        h = np.array(size, float) / 2; b = min(b, h.min() * 0.6); In = np.abs(BN)
        if b >= 0.010: P, N, F = rbox(h, b, 4 if b < 0.03 else 6); R = rot(*r); s.add(mat, P @ R.T + V(*pos), N @ R.T, F); return
        P = BV * (h - b * (1 - In)) ; R = rot(*r); s.add(mat, P @ R.T + V(*pos), BN @ R.T, BF)
    def e(s, mat, x0, x1, y0, y1, z0, z1, b=0.002):
        s.box(mat, (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), b=b)
    def quad(s, mat, a, b, c, d, uv=((0, 1), (1, 1), (1, 0), (0, 0))):
        """Лист: a — левый низ, b — правый низ, c — правый верх, d — левый верх (вид с лицевой стороны)."""
        P = np.array([a, b, c, d], float); n = np.cross(P[1] - P[0], P[3] - P[0]); s.add(mat, P, np.repeat(n[None], 4, 0), [(0, 1, 2), (0, 2, 3)], uv)
    def lathe(s, mat, pts, pos=(0, 0, 0), seg=32, r=(0, 0, 0), sharp=35.0, uvk=None):
        """Тело вращения вокруг y: pts — [(радиус, высота)…] снизу вверх по наружной стороне; острые изломы — с двойной вершиной."""
        pts = [np.array(p, float) for p in pts]; ring = []; k = len(pts)
        ds = [(pts[i + 1] - pts[i]) / max(np.linalg.norm(pts[i + 1] - pts[i]), 1e-9) for i in range(k - 1)]; nn = [np.array([d[1], -d[0]]) for d in ds]
        segs = []
        for i in range(k - 1):
            def nrm(j, own):
                o = j - 1 if own == j else j
                if j == 0 or j == k - 1: return nn[own]
                a = nn[j - 1]; b = nn[j]
                if math.degrees(math.acos(max(-1, min(1, float(a @ b))))) > sharp: return nn[own]
                v = a + b; return v / np.linalg.norm(v)
            segs.append((pts[i], nrm(i, i), pts[i + 1], nrm(i + 1, i)))
        a = np.arange(seg + 1) / seg * 2 * math.pi; ca, sa = np.cos(a), np.sin(a); P = []; N = []; F = []; U = []; n = 0; L = 0.0
        for (p0, n0, p1, n1) in segs:
            for (p, q) in ((p0, n0), (p1, n1)):
                P.append(np.stack([p[0] * ca, np.full(seg + 1, p[1]), p[0] * sa], 1)); N.append(np.stack([q[0] * ca, np.full(seg + 1, q[1]), q[0] * sa], 1))
                U.append(np.stack([np.arange(seg + 1) / seg, np.full(seg + 1, p[1])], 1) if uvk is None else np.stack([0.5 + p[0] * ca * uvk, 0.5 + p[0] * sa * uvk], 1))
            i = np.arange(seg); A = n + i; B = n + i + 1; C = n + seg + 1 + i; D = C + 1; n += 2 * (seg + 1)
            if p0[0] > 1e-6: F.append(np.stack([A, C, B], 1))
            if p1[0] > 1e-6: F.append(np.stack([B, C, D], 1))
        R = rot(*r); s.add(mat, np.concatenate(P) @ R.T + V(*pos), np.concatenate(N) @ R.T, np.concatenate(F), np.concatenate(U))
    def cyl(s, mat, p0, p1, r, seg=20, r2=None, b=None, cap=True):
        p0, p1 = V(*p0), V(*p1); d = p1 - p0; L = np.linalg.norm(d); r2 = r if r2 is None else r2; b = min(r * 0.18, 0.003, L * 0.3) if b is None else b
        pts = [(r - b, 0), (r, b), (r2, L - b), (r2 - b, L)]
        if cap: pts = [(0, 0)] + pts + [(0, L)]
        y = d / L; x = np.cross(y, (0, 0, 1.0)); x = x / np.linalg.norm(x) if np.linalg.norm(x) > 1e-6 else V(1, 0, 0); z = np.cross(x, y)
        R0, t0 = s.stack[-1]; M = np.stack([x, y, z], 1); s.stack.append((R0 @ M, R0 @ p0 + t0)); s.lathe(mat, pts, seg=seg, sharp=50.0); s.stack.pop()
    def tube(s, mat, pts, r, seg=10, close=False, bend=0.0, bs=5):
        """Труба по ломаной; bend — радиус гиба в углах."""
        P = [V(*p) for p in pts]
        if bend > 0:
            Q = [P[0]] if not close else []; n = len(P)
            for i in (range(n) if close else range(1, n - 1)):
                a, b, c = P[i - 1], P[i], P[(i + 1) % n]; u = a - b; v = c - b; k = min(bend, np.linalg.norm(u) * 0.49, np.linalg.norm(v) * 0.49)
                A = b + u / np.linalg.norm(u) * k; C = b + v / np.linalg.norm(v) * k
                for j in range(bs + 1): t = j / bs; Q.append((1 - t) ** 2 * A + 2 * t * (1 - t) * b + t * t * C)
            if not close: Q.append(P[-1])
            P = Q
        n = len(P); T = []
        for i in range(n):
            d = (P[(i + 1) % n] - P[i - 1]) if (close or 0 < i < n - 1) else (P[1] - P[0] if i == 0 else P[-1] - P[-2]); T.append(d / max(np.linalg.norm(d), 1e-9))
        u = np.cross(T[0], (0, 1.0, 0)); u = u if np.linalg.norm(u) > 0.1 else np.cross(T[0], (1.0, 0, 0)); a = np.arange(seg) / seg * 2 * math.pi; VV = []; NN = []; F = []
        for i in range(n):
            u = u - T[i] * (u @ T[i]); u = u / np.linalg.norm(u); w = np.cross(T[i], u); o = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w; VV.append(P[i] + o * r); NN.append(o)
        for i in range(n if close else n - 1):
            j = (i + 1) % n; k = np.arange(seg); k2 = (k + 1) % seg; F += [np.stack([i * seg + k, i * seg + k2, j * seg + k], 1), np.stack([i * seg + k2, j * seg + k2, j * seg + k], 1)]
        L = np.concatenate([[0], np.cumsum([np.linalg.norm(P[i + 1] - P[i]) for i in range(n - 1)])]); uv = np.stack([np.tile(np.abs(a - math.pi) * r, n), np.repeat(L, seg)], 1) * 3 if mat.startswith("fabric") else None
        s.add(mat, np.concatenate(VV), np.concatenate(NN), np.concatenate(F), uv)
        if not close:
            for i, sg in ((0, -1), (n - 1, 1)):
                c = np.vstack([VV[i], P[i]]); k = np.arange(seg); f = np.stack([k, (k + 1) % seg, np.full(seg, seg)], 1); s.add(mat, c, np.repeat((T[i] * sg)[None], seg + 1, 0), f if sg > 0 else f[:, ::-1])
    def grid(s, mat, H, x0, x1, z0, z1, uvk=1.0):
        """Поверхность y = H[i][j] (i по x, j по z)."""
        H = np.asarray(H, float); a, b = H.shape; X, Z = np.meshgrid(np.linspace(x0, x1, a), np.linspace(z0, z1, b), indexing='ij'); gx, gz = np.gradient(H, (x1 - x0) / (a - 1), (z1 - z0) / (b - 1))
        P = np.stack([X, H, Z], -1).reshape(-1, 3); N = np.stack([-gx, np.ones_like(H), -gz], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing='ij'); k = (i * b + j).ravel()
        s.add(mat, P, N, np.concatenate([np.stack([k, k + 1, k + b], 1), np.stack([k + 1, k + b + 1, k + b], 1)]), np.stack([(X - x0) * uvk, (Z - z0) * uvk], -1).reshape(-1, 2))
    def soup(s, mat, P, N, F, pos, R, k):
        """Россыпь одинаковых кусочков: pos (n,3), R (n,3,3), k (n,3) — размеры по осям."""
        n = len(pos); P0 = P[None] * k[:, None, :]; N0 = N[None] / k[:, None, :]; s.add(mat, (np.einsum('nij,nvj->nvi', R, P0) + pos[:, None]).reshape(-1, 3), np.einsum('nij,nvj->nvi', R, N0).reshape(-1, 3), (F[None] + (np.arange(n) * len(P))[:, None, None]).reshape(-1, 3))
    def wall(s, mat, ax, n0, n1, a0, a1, y0, y1, ops=()):
        """Стена с проёмами (u0,u1,v0,v1): ax='x' — вдоль x между z=n0 и z=n1."""
        us = sorted({a0, a1} | {u for o in ops for u in o[:2] if a0 < u < a1})
        for u0, u1 in zip(us[:-1], us[1:]):
            um = (u0 + u1) / 2; cov = sorted((max(o[2], y0), min(o[3], y1)) for o in ops if o[0] < um < o[1] and o[3] > y0 and o[2] < y1); y = y0
            for a, b in cov + [(y1, y1)]:
                if a > y + 1e-6: (s.e(mat, u0, u1, y, a, n0, n1, 0) if ax == 'x' else s.e(mat, n0, n1, y, a, u0, u1, 0))
                y = max(y, b)
    def scan(s, S, name, pos=(0, 0, 0), ry=0.0, k=1.0, r=None, mat=None, tint=None, nodes=None):
        """Скан Poly Haven: S — каталог сканов (scan_load); каждый материал скана → «scan_<имя>[_i]»."""
        for (mi, P, N, UV, F, nd) in S[name]:
            if nodes and not any(q in nd for q in nodes): continue
            R = rot(*(r or (0, ry, 0))); s.add(mat or ("scan_%s_%d%s" % (name, mi, "@" + tint if tint else "")), P * k @ R.T + V(*pos), N @ R.T, F, UV)
    def done(s):
        for c in s.items:
            for q in ("P", "N", "UV", "F", "M"): c[q] = np.concatenate(c[q]) if c[q] else np.zeros((0, 3))
        s.items = [c for c in s.items if len(c["F"])]; return s

def ico(sub=1):
    t = (1 + 5 ** 0.5) / 2; P = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    P = [np.array(p) / np.linalg.norm(p) for p in P]
    for _ in range(sub):
        C = {}; G = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in C: q = P[a] + P[b]; P.append(q / np.linalg.norm(q)); C[k] = len(P) - 1
            return C[k]
        for a, b, c in F: x, y, z = mid(a, b), mid(b, c), mid(c, a); G += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        F = G
    P = np.array(P); return P, P.copy(), np.array(F)

def rrot(rnd, n, tilt=math.pi):
    """Случайные повороты: вокруг вертикали — любые, наклон — до tilt."""
    return np.stack([rot(rnd.uniform(-tilt, tilt), rnd.uniform(0, 6.283), rnd.uniform(-tilt, tilt)) for _ in range(n)])

def scan_load(root, names, tris=None):
    """glTF Poly Haven → [(номер материала, P, N, UV, F, имя узла)…]; имена материалов скана не нужны: текстуры берёт упаковщик."""
    out = {}; tris = tris or {}
    for n in names:
        d = os.path.join(root, n); g = json.load(open(os.path.join(d, n + ".gltf"))); B = [open(os.path.join(d, b["uri"]), "rb").read() for b in g["buffers"]]; res = []
        def acc(i):
            a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a["componentType"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
            return np.frombuffer(B[v["buffer"]], dt, a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], k)
        for nd in g["nodes"]:
            if "mesh" not in nd: continue
            t = np.array(nd.get("translation", [0, 0, 0]), float); q = nd.get("rotation", [0, 0, 0, 1]); sc = np.array(nd.get("scale", [1, 1, 1]), float); x, y, z, w = q
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            for p in g["meshes"][nd["mesh"]]["primitives"]:
                A = p["attributes"]; P = acc(A["POSITION"]).astype(float) * sc @ R.T + t; N = acc(A["NORMAL"]).astype(float) @ R.T; UV = acc(A["TEXCOORD_0"]).astype(float); F = acc(p["indices"]).astype(np.int64).reshape(-1, 3)
                res.append((p.get("material", 0), P, N, UV, F, nd.get("name", "")))
        out[n] = res
    return out
