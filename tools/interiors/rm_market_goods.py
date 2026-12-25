"""Магазин: объёмный товар. proto(ключ, lod) → {материал: (P, N, UV, F)} — лицом к +z, низ на y = 0, метры; fill() — выкладка полки."""
import json, math, random
import numpy as np
from rlib import BV, BN, BF, rot
import rm_market_sku as K
J = {}; _c = {}
def load(p): J.update(json.load(open(p)))
def uvr(q): a, u0, v0, u1, v1 = J[q]; return u0, v0, u1, v1
def sw(at, c): u0, v0, u1, v1 = uvr("sw%d/%s" % (at, c)); return (u0 + u1) / 2, (v0 + v1) / 2
class Mesh:
    def __init__(s): s.d = {}
    def add(s, m, P, N, UV, F):
        q = s.d.setdefault(m, [[], [], [], [], 0]); P = np.asarray(P, float); q[0].append(P); q[1].append(np.asarray(N, float)); q[2].append(np.asarray(UV, float)); q[3].append(np.asarray(F, int).reshape(-1, 3) + q[4]); q[4] += len(P)
    def done(s):
        o = {}
        for m, q in s.d.items():
            P, N, UV, F = [np.concatenate(x) for x in q[:4]]; N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); k = np.linalg.norm(g, axis=1) > 1e-12; F, g = F[k], g[k]; b = (g * N[F].sum(1)).sum(1) < 0; F[b] = F[b][:, ::-1]; o[m] = (P, N, UV, F)
        return o
def rbox(M, at, w, h, d, f, s=None, t=None, b=.002, y=0., low=False, flat=None):
    """Коробка с развёрткой: f — лицо и тыл, s — бока, t — верх; без s/t — цвет упаковки flat."""
    m = "goods%d" % at; H = np.array([w, h, d]) / 2; G = [(uvr(s) if s else None), (uvr(t) if t else None), uvr(f)]
    if low: P = np.concatenate([BV[np.abs(BN[:, a]) > .5] for a in range(3)]) * H; N = np.concatenate([BN[np.abs(BN[:, a]) > .5] for a in range(3)])
    else: P = BV * (H - b * (1 - np.abs(BN))); N = BN
    a = np.argmax(np.abs(N), 1)
    if not low:                              # фаски: развёртка одной из соседних граней, без скачка через атлас
        ax = a[BF]; pr = np.array([1, 2, 0]); best = np.take_along_axis(ax, np.argmin(pr[ax], 1)[:, None], 1)[:, 0]; sgf = N[BF]; ix = BF.ravel(); ow = np.repeat(best, 3); e = np.abs(N[ix]).argmax(1) == ow; src = np.array([BF[i][np.argmax(ax[i] == best[i])] for i in range(len(BF))]); so = np.repeat(np.sign(N[src, best]), 3); P, N, a, FF = P[ix], N[ix], ow, np.arange(len(ix)).reshape(-1, 3)
    else: so = np.sign(N[np.arange(len(N)), a])
    UV = np.zeros((len(P), 2)); q = P / H
    for i in range(3):
        k = a == i; sg = so[k]
        if G[i] is None: UV[k] = sw(at, flat); continue
        u0, v0, u1, v1 = G[i]; u = (-sg * q[k, 2] if i == 0 else q[k, 0] if i == 1 else sg * q[k, 0]) * .5 + .5; v = (.5 + .5 * q[k, 2] * sg if i == 1 else .5 - .5 * q[k, 1]); UV[k] = np.stack([u0 + (u1 - u0) * u, v0 + (v1 - v0) * v], 1)
    if not low: key = np.round(np.hstack([P * 1e5, N * 100, UV * 1e5])).astype("i8"); _, ii, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); P, N, UV, FF = P[ii], N[ii], UV[ii], inv.reshape(-1, 3)
    if low:                                  # видимые стороны: лицо, бока, верх
        F = []
        for i, sg in ((2, 1), (0, 1), (0, -1), (1, 1)):
            k = np.where((a == i) & (N[:, i] * sg > .5))[0]; c = P[k]; o = (i + 1) % 3, (i + 2) % 3; z = np.argsort(np.arctan2(c[:, o[1]], c[:, o[0]])); k = k[z]; F += [(k[0], k[1], k[2]), (k[0], k[2], k[3])]
    else: F = FF
    M.add(m, P + (0, h / 2 + y, 0), N, UV, F)
def bag(M, at, w, h, d, f, lod, seed=0, flatb=.55, sides=(1, -1)):
    """Пакет-подушка со сварными швами сверху и снизу, стоит на донной складке."""
    r = np.random.RandomState(seed); nx, ny = ((8, 11) if lod == 0 else (4, 5)); cr = min(.010, h * .08); u = np.linspace(-1, 1, nx); y = np.concatenate([[0], np.linspace(cr * .8, h - cr, ny - 2), [h]]) if lod == 0 else np.linspace(0, h, ny); t = y / h
    pr = np.clip(t / .10, 0, 1) ** .6 * np.clip((1 - cr / h - t) / .30, 0, 1) ** .62; pr = np.maximum(pr, .02); pr[0] = flatb if flatb else .02; U, T = np.meshgrid(u, t, indexing='ij'); PR = np.interp(T, t, pr); q = np.clip(1 - np.abs(U) ** 3.2, 0, 1) ** .62; D = d / 2 * PR * q
    lump = sum(r.uniform(-.09, .09) * np.cos(U * r.uniform(1, 4) + r.uniform(0, 6)) * np.cos(T * r.uniform(2, 9) + r.uniform(0, 6)) for _ in range(5)); D = D * (1 + lump) + .0006; X = U * w / 2 * (1 - .05 * PR) ; Y = T * h; u0, v0, u1, v1 = uvr(f)
    ben = r.uniform(-1, 1) * .012 * np.clip((T - .72) / .28, 0, 1) ** 1.5      # верх чуть завален
    for sg in sides:
        Z = sg * D + ben; P = np.stack([X, Y, Z], -1); a = np.gradient(P, axis=0); b = np.gradient(P, axis=1); N = np.cross(a, b) * sg; i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing='ij'); k = (i * ny + j).ravel(); uu = U * .5 + .5 if sg > 0 else .5 - U * .5
        M.add("goods%d" % at, P.reshape(-1, 3), N.reshape(-1, 3), np.stack([u0 + (u1 - u0) * uu, v1 + (v0 - v1) * T], -1).reshape(-1, 2), np.concatenate([np.stack([k, k + ny, k + 1], 1), np.stack([k + 1, k + ny, k + ny + 1], 1)]))
def lathe(M, at, prof, seg, lab=None):
    """prof: [(r0, y0, r1, y1, цвет | 'L' | 'glass')…]; этикетка lab: лицо (u = 0,25) к +z."""
    a = np.linspace(-math.pi, math.pi, seg + 1); ca, sa = np.cos(a), np.sin(a); uu = .25 - (a - math.pi / 2) / (2 * math.pi); n = len(prof); dr = [np.array([p[3] - p[1], p[0] - p[2]]) / max(math.hypot(p[3] - p[1], p[0] - p[2]), 1e-9) for p in prof]; ly = [p for p in prof if p[4] == "L"]; ly = (min(p[1] for p in ly), max(p[3] for p in ly)) if ly else None
    for i, (r0, y0, r1, y1, c) in enumerate(prof):
        def nm(j):
            if 0 <= j < n and dr[j] @ dr[i] > .8 and abs((prof[j][2] if j < i else prof[j][0]) - (r0 if j < i else r1)) < 2e-4: v = dr[i] + dr[j]; return v / np.linalg.norm(v)
            return dr[i]
        P, N, UV = [], [], []
        for r, y, q in ((r0, y0, nm(i - 1)), (r1, y1, nm(i + 1))):
            P.append(np.stack([r * ca, np.full(seg + 1, y), r * sa], 1)); N.append(np.stack([q[0] * ca, np.full(seg + 1, q[1]), q[0] * sa], 1))
            if c == "L": u0, v0, u1, v1 = uvr(lab); UV.append(np.stack([u0 + (u1 - u0) * uu, np.full(seg + 1, v1 + (v0 - v1) * (y - ly[0]) / (ly[1] - ly[0]))], 1))
            else: UV.append(np.tile(sw(at, c) if c != "glass" else (0, 0), (seg + 1, 1)))
        k = np.arange(seg); s = seg + 1; M.add("bottle_water" if c == "glass" else "goods%d" % at, np.concatenate(P), np.concatenate(N), np.concatenate(UV), np.concatenate([np.stack([k, k + s, k + 1], 1), np.stack([k + 1, k + s, k + s + 1], 1)]))
def chain(pts):
    """[(r, y, цвет участка до следующей точки)…] → участки."""
    return [(a[0], a[1], b[0], b[1], a[2]) for a, b in zip(pts[:-1], pts[1:])]
def proto(k, lod=0, var=0):
    if (k, lod, var) in _c: return _c[(k, lod, var)]
    s = K.S[k]; t = s["t"]; M = Mesh(); mm = [v / 1000 for v in s["dim"]]; at = J[k + ("/f" if k + "/f" in J else "/l")][0]; c1 = s["lab"]["c1"]; seg = 16 if lod == 0 else 7; h1 = sum(map(ord, k)) + var * 131
    if t in ("box", "brick", "tetra", "eggs", "roll", "gable"):
        w, h, d = mm; S_, T_ = (k + "/s", k + "/t") if k + "/s" in J else (None, None)
        if t == "tetra":
            rbox(M, at, w, h, d, k + "/f", S_, T_, .003, low=lod > 0)
            if lod == 0: lathe(M, at, chain([(.0135, h, s["cap"]), (.0135, h + .010, s["cap"]), (.0125, h + .0115, s["cap"]), (0, h + .0115, s["cap"])]), 12)
        elif t == "gable":
            hb = h * .80; u0, v0, u1, v1 = uvr(k + "/f"); m = "goods%d" % at; su = uvr(S_); vb = v0 + (v1 - v0) * .20; vt = v0 + (v1 - v0) * .055; W2, D2 = w / 2, d / 2; hr = h * .945; dz = .0015
            for sg in (1, -1):              # лицо и тыл: стенка, скат, гребень
                X = [(-W2 * sg, u0), (W2 * sg, u1)]; P = []; UV = []; N = []; F = []
                for y, z, v, n in ((0, D2, v1, (0, 0, 1)), (hb, D2, vb, (0, 0, 1)), (hb, D2, vb, (0, .55, .83)), (hr, dz, vt, (0, .55, .83)), (hr, dz, vt, (0, 0, 1)), (h, dz, v0, (0, 0, 1))):
                    for x, u in X: P.append((x, y, z * sg)); UV.append((u, v)); N.append((n[0], n[1], n[2] * sg))
                for i in (0, 4, 8): F += [(i, i + 1, i + 3), (i, i + 3, i + 2)]
                M.add(m, P, N, UV, F)
            for sg in (1, -1):              # бока и заломы под скатом
                x = W2 * sg; P = [(x, 0, D2), (x, 0, -D2), (x, hb, -D2), (x, hb, D2)]; M.add(m, P, [(sg, 0, 0)] * 4, [(su[0], su[3]), (su[2], su[3]), (su[2], su[1]), (su[0], su[1])], [(0, 1, 2), (0, 2, 3)]); P = [(x, hb, D2), (x, hb, -D2), (x * .52, hb + .018, 0), (x, hr, 0)]; M.add(m, P, [(sg, .3, .3), (sg, .3, -.3), (sg, .4, 0), (sg, .1, 0)], [sw(at, c1)] * 4, [(0, 1, 2), (0, 2, 3), (1, 3, 2)])
        elif t == "eggs": rbox(M, at, w, h * .62, d, k + "/f", S_, T_, .009, h * .38, lod > 0); rbox(M, at, w * .975, h * .40, d * .94, k + "/f", None, None, .006, 0, lod > 0, "grey") if 0 else M.add("goods%d" % at, *(lambda P: (P[0], P[1], np.tile(sw(at, "grey"), (len(P[0]), 1)), BF))((BV * (np.array([w * .97, h * .40, d * .92]) / 2 - .006 * (1 - np.abs(BN))) * np.where(BV[:, 1:2] < 0, (.93, 1, .86), 1) + (0, h * .20, 0), BN)))
        elif t == "roll": rbox(M, at, w, h, d, k + "/f", S_, T_, .022, low=lod > 0)
        else: rbox(M, at, w, h, d, k + "/f", S_, T_, .0012 if t == "box" else .006, low=lod > 0, flat=c1)
    elif t == "bag":
        fb = .0 if s["dim"][2] < 30 else .5; bag(M, at, *mm, k + "/f", lod, h1, fb, (1,)); (bag(M, at, *mm, k + "/f", 1, h1, fb, (-1,)) if lod == 0 else None)
    else:
        r, h = mm; L = k + "/l"; b = s.get("body"); cp = s.get("cap")
        if t in ("can", "slim"):
            lh = J and (h - (.009 if t == "can" else .016)); y0 = (h - lh) / 2; e = .0011 if t == "can" else -.0025; tn = "tin"
            lathe(M, at, ([(0, .003, r - .004, .003, tn)] if 0 else []) + chain([(r - .003 + min(e, 0), 0, tn), (r + e, .0012, tn), (r + e, y0 - .0008, tn), (r, y0, "L"), (r, y0 + lh, tn), (r + e, h - y0 + .0008, tn), (r + e, h - .001, tn), (r - .002 + e, h, tn), (r - .0035 + e, h - .004, "tin2"), (0, h - .004, tn)]), seg, L)
        elif t == "jar":
            f = s["fill"]; lh = h * .52; y0 = h * .10; lathe(M, at, chain([(r - .006, 0, f), (r, .006, f), (r, y0, f), (r + .0003, y0, "L"), (r + .0003, y0 + lh, f), (r, y0 + lh, f), (r, h * .72, f), (r * .93, h * .79, f), (r * .80, h * .845, f), (r * .80, h * .86, cp), (r * .87, h * .862, cp), (r * .87, h * .965, cp), (r * .84, h * .98, cp), (r * .70, h * .982, cp), (0, h * .982, cp)]), seg, L)
        elif t == "cup": rb = r * .80; lh = h - .012; f = lambda y: rb + (r - .002 - rb) * y / h; ld = s["lid"]; lathe(M, at, chain([(rb - .003, 0, "white"), (rb, .003, "L"), (f(lh), .003 + lh, "white"), (f(h - .004), h - .005, ld), (r, h - .0045, ld), (r, h - .0008, ld), (r - .0015, h, ld), (r * .9, h, ld), (r * .88, h - .0012, ld), (0, h - .0012, ld)]), seg, L)
        elif t in ("pet", "petw"):
            b = b or "glass"; lh = h * (.30 if t == "pet" else .26); y0 = h * .30 if t == "pet" else h * .36; P = [(r * .72, 0, b), (r * .95, h * .02, b), (r, h * .06, b), (r, h * .12, b), (r * .965, h * .14, b), (r, h * .16, b), (r, y0 - .002, b), (r * .985, y0, b), (r * .987, y0, "L"), (r * .987, y0 + lh, b), (r, y0 + lh + .002, b), (r, h * .68, b), (r * .93, h * .74, b), (r * .72, h * .82, b), (r * .42, h * .895, b), (.0135, h * .925, b), (.0135, h * .938, b), (.0165, h * .940, b), (.0165, h * .945, cp), (.0150, h * .947, cp), (.0150, h * .995, cp), (.0138, h, cp), (0, h, cp)]
            seg = 14 if lod == 0 else 7
            if lod: P = [P[i] for i in (0, 2, 6, 8, 9, 11, 13, 14, 15, 19, 20, 22)]
            if t == "petw": lathe(M, at, [q for q in chain(P) if q[4] == "glass"], seg, L); lathe(M, at, [q for q in chain(P) if q[4] != "glass"], seg, L)
            else: lathe(M, at, chain(P), seg, L)
        elif t == "oil": lh = h * .36; y0 = h * .16; lathe(M, at, chain([(r * .8, 0, b), (r, h * .02, b), (r, y0, b), (r + .0002, y0, "L"), (r + .0002, y0 + lh, b), (r, y0 + lh, b), (r * .90, h * .58, b), (r * .92, h * .64, b), (r * .80, h * .74, b), (r * .45, h * .86, b), (.0145, h * .90, b), (.0145, h * .915, cp), (.0165, h * .918, cp), (.0165, h * .985, cp), (.014, h, cp), (0, h, cp)]), seg, L)
        else: lh = h * .52; y0 = h * .08; lathe(M, at, chain([(r * .85, 0, b), (r, h * .02, b), (r, y0, b), (r + .0002, y0, "L"), (r + .0002, y0 + lh, b), (r, y0 + lh, b), (r * .97, h * .68, b), (r * .80, h * .77, b), (r * .55, h * .80, b), (r * .55, h * .805, cp), (r * .64, h * .806, cp), (r * .60, h * .87, cp), (r * .34, h * .90, cp), (r * .24, h * .985, cp), (r * .18, h, cp), (0, h, cp)]), seg, L)
    _c[(k, lod, var)] = M.done(); return _c[(k, lod, var)]
def width(k): s = K.S[k]; d = s["dim"]; return (d[0] if len(d) == 3 else d[0] * 2) / 1000
def depth(k): s = K.S[k]; d = s["dim"]; return (d[2] if len(d) == 3 else d[0] * 2) / 1000
def height(k): s = K.S[k]; d = s["dim"]; return d[1] / 1000 + (.012 if s["t"] == "tetra" else 0)
STACK = {"box": 1, "brick": 1, "can": 1, "eggs": 1, "roll": 1, "cup": 1, "tetra": 0, "gable": 0, "slim": 0}
def put(B, k, p, ry=0., lod=0, tilt=0., var=0):
    """B — накопитель {материал: [P, N, UV, F, n]}."""
    A = rot(tilt, ry, 0) if tilt == 0 else rot(0, ry, 0) @ rot(tilt, 0, 0)
    for m, (P, N, UV, F) in proto(k, lod, var).items(): q = B.setdefault(m, [[], [], [], [], 0]); q[0].append(P @ A.T + p); q[1].append(N @ A.T); q[2].append(UV); q[3].append(F + q[4]); q[4] += len(P)
def flush(R, B):
    for m, q in B.items(): R.add(m, np.concatenate(q[0]), np.concatenate(q[1]), np.concatenate(q[3]), np.concatenate(q[2]))
def fill(B, skus, x0, x1, y, zf, dep, hmax, rnd, gap=.0, back=True, tags=None, grp=(2, 4), full=.93, rows=2):
    """Полка вдоль +x, лицо к +z (край zf): группы по 2–4 лица, местами дыры и выдвинутые вглубь ряды. tags ← (ключ, середина группы)."""
    x = x0 + .012; i = 0; n = 0
    while x < x1 - .03:
        k = skus[i % len(skus)]; i += 1; w = width(k); d = depth(k); h = height(k); m = rnd.randint(*grp) if w < .16 else rnd.randint(1, 2)
        if w > x1 - x - .008:
            c = [q for q in skus if width(q) <= x1 - x - .008]
            if not c: break
            k = rnd.choice(c); w = width(k); d = depth(k); h = height(k); m = 1
        gx = .003 + rnd.random() * .004 + (.004 if K.S[k]["t"] == "bag" else 0); m = min(m, int((x1 - x - .008) / (w + gx))) or 1; xa = x; st = STACK.get(K.S[k]["t"], 0); lay = max(1, min(int((hmax - .025) / h), 6 if h < .05 else 4 if h < .1 else 2 if h < .13 else 1)) if st else 1
        if h > hmax: continue
        low = rnd.random() < .16                   # распроданная группа
        for f in range(m):
            cx = x + w / 2; x += w + gx; off = 0
            if rnd.random() > full: off = 1 if rnd.random() < .6 else 9
            if low and rnd.random() < .55: off = 9 if rnd.random() < .5 else 2
            nr = min(rows, int((dep - .01) / (d + .004)))
            for r in range(nr):
                if r < off: continue
                L = lay - (rnd.randint(0, lay - 1) if (low or rnd.random() < .22) and lay > 1 and r == off else 0)
                for l in range(L):
                    if r > off and l < L - 1 and lay == L and off == 0: continue        # не видно за передним рядом
                    j = (.12 if K.S[k]["t"] in ("can", "pet", "petw", "jar", "oil", "sauce", "slim", "cup") else .035); put(B, k, (cx + rnd.uniform(-1, 1) * .0012, y + l * (h + .0004), zf - .012 - d / 2 - r * (d + .004) - rnd.random() * .006), rnd.gauss(0, j), 0 if r == off else 1, 0, rnd.randint(0, 1) if K.S[k]["t"] == "bag" else 0); n += 1
        if tags is not None: tags.append((k, (xa + x - gx) / 2))
        x += gap
    return n
if __name__ == "__main__":
    import sys; load(sys.argv[1]); T = {0: 0, 1: 0}
    for k in K.S:
        a = [sum(len(q[3]) for q in proto(k, l).values()) for l in (0, 1)]; print(k, K.S[k]["t"], a)
