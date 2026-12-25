# Джунгарский хомяк «Свинёнок»: цельная шкурка (поле расстояний → сетка), скелет, 100+ тыс. настоящих волосков, усы, лапки с пальцами, уши, веки.
# python3 hamster.py <out.glb> [тыс. волосков]. Работа в мм, оси: x — влево от зверька, y — вверх, z — вперёд; пол y = 0. Пропорции — ОЦЕНКА по справочным размерам Phodopus sungorus.
import numpy as np, json, struct, sys
from skimage.measure import marching_cubes
OUT = sys.argv[1]; NH = int(float(sys.argv[2]) * 1000) if len(sys.argv) > 2 else 110000
R = np.random.default_rng(77); V = lambda *a: np.array(a, float)
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
BONES = [('root', None, V(0, 0, 0)), ('hips', 'root', V(0, 23, -20)), ('spine', 'hips', V(0, 25, -4)), ('chest', 'spine', V(0, 24.5, 11)), ('neck', 'chest', V(0, 26, 19)), ('head', 'neck', V(0, 27, 24)), ('jaw', 'head', V(0, 21.5, 31)), ('nose', 'head', V(0, 25, 45)), ('tail', 'hips', V(0, 14, -40))]
for s, q in ((1, 'L'), (-1, 'R')):
    BONES += [('ear' + q, 'head', V(8.2 * s, 36.5, 25.5)), ('whisk' + q, 'head', V(3 * s, 23, 42)), ('lidu' + q, 'head', None), ('lidd' + q, 'head', None), ('arm' + q, 'chest', V(10.6 * s, 18.5, 14)), ('fore' + q, 'arm' + q, V(10.8 * s, 11.5, 16.5)), ('hand' + q, 'fore' + q, V(9.4 * s, 3.8, 22)), ('fing' + q, 'hand' + q, V(9.4 * s, 1.9, 26)),
              ('thigh' + q, 'hips', V(13.5 * s, 17, -20)), ('shin' + q, 'thigh' + q, V(15.6 * s, 8.5, -14.5)), ('foot' + q, 'shin' + q, V(15 * s, 3.2, -25.5)), ('toes' + q, 'foot' + q, V(15 * s, 1.9, -16))]
SB = {'root': 5, 'hips': 5, 'spine': 5, 'chest': 4.5, 'neck': 3.5, 'head': 3, 'jaw': 1.2, 'tail': 1.2}
P = []      # тело: (вид, данные, кость, сглаживание)
def E(c, r, b, k=5.0): P.append(('e', (V(*c), V(*r)), b, k))
def C(a, b_, ra, rb, b, k=3.0): P.append(('c', (V(*a), V(*b_), ra, rb), b, k))
E((0, 22.5, -21), (19, 17.6, 21.5), 'hips'); E((0, 23.8, -2), (17.4, 16.2, 22), 'spine', 9); E((0, 22.4, 14), (14.6, 14.2, 15), 'chest', 8); E((0, 25.5, 22), (12, 11.6, 10), 'neck', 7); E((0, 28, 29.3), (11.4, 10.6, 13), 'head', 6)
for s, q in ((1, 'L'), (-1, 'R')): E((7.4 * s, 22.2, 29.5), (7.2, 7.0, 8.8), 'head', 4)
E((0, 24.4, 40), (5.6, 5.2, 7.2), 'head', 4)
for s, q in ((1, 'L'), (-1, 'R')): E((2.7 * s, 22.7, 43.6), (3.1, 2.9, 3.6), 'head', 1.6)
E((0, 19.4, 38.6), (3.7, 2.5, 5.2), 'jaw', 2.2); C((0, 13, -40), (0, 11.5, -47), 2.2, 1.2, 'tail', 3)
for s, q in ((1, 'L'), (-1, 'R')):
    E((10.6 * s, 17, 15.5), (5.6, 7.6, 7), 'arm' + q, 4); C((10.8 * s, 12, 16.5), (9.4 * s, 4.4, 21.6), 3.1, 1.9, 'fore' + q, 3); E((13.4 * s, 14.8, -19.5), (7.2, 10.2, 11.6), 'thigh' + q, 5); C((15.4 * s, 8.6, -15.5), (15 * s, 3.9, -25.3), 3.3, 2.1, 'shin' + q, 3)
def dist(pr, p):
    if pr[0] == 'e':
        c, r = pr[1]; q = p - c; k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    a, b, ra, rb = pr[1]; ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * 0.25
def sdf(p, prims=P):
    d = None
    for pr in prims: e = dist(pr, p); d = e if d is None else smin(d, e, pr[3])
    return d
def grad(f, p, h=0.05): return unit(np.stack([f(p + V(*(h * (np.arange(3) == i)))) - f(p - V(*(h * (np.arange(3) == i)))) for i in range(3)], -1))
# глаза: на поверхности черепа, выпуклые
EYE = {}; ER = 2.75
for s, q in ((1, 'L'), (-1, 'R')):
    o = V(0, 28.2, 30); d = unit(V(0.84 * s, 0.24, 0.50)); lo, hi = 0.0, 30.0
    for _ in range(40): m = (lo + hi) / 2; lo, hi = (m, hi) if sdf((o + d * m)[None])[0] < 0 else (lo, m)
    n = grad(sdf, (o + d * lo)[None])[0]; n = unit(n * 0.6 + d * 0.4); c = o + d * lo - n * 1.15; ax = unit(np.cross(V(0, 1, 0), n)); EYE[q] = (c, n, ax, unit(np.cross(n, ax)))
BONES = [(n, p, EYE[n[-1]][0] if x is None else x) for n, p, x in BONES]; BI = {b[0]: i for i, b in enumerate(BONES)}
def body(p):
    d = sdf(p)
    for q in 'LR': d = -smin(-d, np.linalg.norm(p - EYE[q][0], axis=-1) - 2.62, 0.7)
    return d
def mesh(f, lo, hi, h):
    ax = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]; g = np.stack(np.meshgrid(*ax, indexing='ij'), -1); D = np.stack([f(g[i]) for i in range(len(ax[0]))]); v, fa, _, _ = marching_cubes(D, 0.0, spacing=(h, h, h)); v = v + V(*lo)
    for _ in range(2): n = grad(f, v); v = v - n * f(v)[:, None]
    n = grad(f, v); a, b, c = (v[fa[:, i]] for i in range(3))
    if (np.cross(b - a, c - a) * n[fa[:, 0]]).sum() < 0: fa = fa[:, ::-1]
    return v, n, fa      # обход наружу — против часовой (glTF)
def weights(p, prims=P, only=None):
    B = {}
    for pr in prims: e = dist(pr, p); B[pr[2]] = np.minimum(B[pr[2]], e) if pr[2] in B else e
    nm = list(B); D = np.stack([B[b] for b in nm], -1); D = np.exp(-(D - D.min(-1, keepdims=True)) / np.array([SB.get(b, 1.8) for b in nm])); idx = np.argsort(-D, -1)[:, :4]; w = np.take_along_axis(D, idx, -1); w = np.where(w < 0.02, 0, w); w /= w.sum(-1, keepdims=True)
    idx = np.array([BI[b] for b in nm])[idx]; g = 4 - w.shape[-1]; return np.pad(idx, ((0, 0), (0, g))), np.pad(w, ((0, 0), (0, g)))
def rigid(n, b): j = np.zeros((n, 4), int); j[:, 0] = BI[b]; w = np.zeros((n, 4)); w[:, 0] = 1; return j, w
def noise(p, f, seed):      # гладкий шум: сумма синусов
    r = np.random.default_rng(seed); o = 0
    for _ in range(7): k = r.normal(0, f, 3); o = o + np.sin(p @ k + r.random() * 6.283)
    return o / 7 ** 0.5
srgb = lambda *c: np.array(c, float) / 255
PR = {}      # материал → [v, n, col(0..1 sRGB, 4), f, j, w, uv, tan]
def add(m, v, n, col, f, j, w, uv=None, tan=None):
    col = np.broadcast_to(np.asarray(col, float), (len(v), len(np.atleast_1d(col)) if np.ndim(col) == 1 else np.shape(col)[1])); col = np.c_[col, np.ones(len(v))] if col.shape[1] == 3 else col
    uv = np.zeros((len(v), 2)) if uv is None else uv; e = PR.setdefault(m, [[], [], [], [], [], [], [], [], 0]); e[0].append(v); e[1].append(n); e[2].append(col); e[3].append(np.asarray(f) + e[8]); e[4].append(j); e[5].append(w); e[6].append(uv); e[7].append(tan if tan is not None else np.zeros((len(v), 4))); e[8] += len(v)
# ---------- окрас ----------
def coat(p, n):      # доля тёмного верха, доля ремня
    x, y, z = p.T; nz = noise(p, 0.35, 5) * 0.9 + noise(p, 0.9, 6) * 0.5
    b = 16.5 + 9.5 * np.exp(-((z - 17) / 5.0) ** 2) + 8.5 * np.exp(-((z + 1) / 5.5) ** 2) + 7.0 * np.exp(-((z + 27) / 6.5) ** 2); hb = 24.5 - 2.0 * sst(28, 38, z) - 1.5 * sst(34, 40, z) + 7.0 * sst(42.0, 46.5, z); b = np.where(z > 24, hb + (b - hb) * (1 - sst(24, 27, z)), b)
    A = sst(b - 2.2, b + 3.4, y + nz * 1.5); S = np.exp(-(np.abs(x + nz * 0.35) / (1.9 + 0.9 * sst(-10, 14, z) + 0.5 * sst(22, 28, z))) ** 2.6) * sst(0.35, 0.75, n[:, 1]) * (1 - sst(31, 37, z)) * sst(-44, -36, z); return A, S
SLATE, BAND, TIP, STR, WHT, WR = srgb(64, 62, 64), srgb(156, 143, 124), srgb(58, 51, 46), srgb(36, 31, 29), srgb(240, 235, 227), srgb(158, 155, 153)
# ---------- шкурка ----------
bv, bn, bf = mesh(body, (-25, 1, -50), (25, 44, 49), 0.62); bj, bw = weights(bv); A, Sx = coat(bv, bn); limb = sst(9.0, 6.0, bv[:, 1]) * (np.abs(bv[:, 0]) > 7); near_e = np.minimum(*(np.linalg.norm(bv - EYE[q][0], axis=1) for q in 'LR'))
sk = SLATE * 0.72 * A[:, None] + srgb(150, 140, 136) * (1 - A[:, None]); sk = sk + (srgb(214, 160, 150) - sk) * limb[:, None]; sk = sk + (srgb(38, 31, 29) - sk) * sst(4.0, 3.1, near_e)[:, None]; add('skin', bv, bn, sk, bf, bj, bw)
# ---------- уши ----------
earS = {}
for s, q in ((1, 'L'), (-1, 'R')):
    B = V(8.0 * s, 35.8, 25.0); U = unit(V(0.42 * s, 0.88, -0.16)); F = V(0.62 * s, -0.10, 0.78); F = unit(F - U * (F @ U)); W = np.cross(U, F); nu, nv = 30, 26; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing='ij')
    hw = 5.5 * np.sin(np.pi * np.clip(0.17 + 0.83 * u, 0, 1)) ** 0.62 * (1 - 0.10 * u); hw[-1] = 0; cup = 3.0 * np.abs(v) ** 2.2 * (1 - 0.55 * u) - 1.5 * np.sin(np.pi * np.minimum(u * 1.1, 1)) + 0.9 * u ** 3; c = B + U * (u[..., None] * 11.4 - 1.6) + W * (v * hw)[..., None] + F * cup[..., None]
    du = np.gradient(c, axis=0); dv = np.gradient(c, axis=1); nn = unit(np.cross(du, dv)); nn = nn * np.sign((nn[nu // 3, nv // 2] @ F)); th = 0.24 * (1 - np.abs(v) ** 6) * np.minimum(1, (1 - u) * 9 + 0.0); fa = []
    for i in range(nu - 1):
        for k in range(nv - 1): a = i * nv + k; fa += [(a, a + 1, a + nv), (a + 1, a + nv + 1, a + nv)]
    fa = np.array(fa); vv = (c + nn * th[..., None]).reshape(-1, 3); a, b_, c_ = (vv[fa[:, i]] for i in range(3)); fa = fa if (np.cross(b_ - a, c_ - a) * nn.reshape(-1, 3)[fa[:, 0]]).sum() > 0 else fa[:, ::-1]
    e = np.maximum(np.abs(v), u).reshape(-1)[:, None]; inner = srgb(172, 126, 116) * (1 - e ** 5) + srgb(48, 41, 40) * e ** 5; back = np.broadcast_to(srgb(92, 82, 80), vv.shape); uv = np.c_[u.reshape(-1), v.reshape(-1)]
    add('ear', vv, nn.reshape(-1, 3), inner, fa, *rigid(len(vv), 'ear' + q), uv); v2 = (c - nn * th[..., None]).reshape(-1, 3); add('ear', v2, -nn.reshape(-1, 3), back, fa[:, ::-1], *rigid(len(v2), 'ear' + q), uv); earS[q] = (vv, v2, nn.reshape(-1, 3), fa, uv, U)
# ---------- глаза, веки ----------
def sphere(c, r, nu=28, nv=40, pole=V(0, 1, 0), half=False, sc=None):
    pole = unit(pole); a = unit(np.cross(pole, V(0.31, 0.2, 0.93))); b = np.cross(pole, a); th = np.linspace(0, np.pi / 2 if half else np.pi, nu); ph = np.linspace(0, 2 * np.pi, nv + 1); T, H = np.meshgrid(th, ph, indexing='ij'); n = pole * np.cos(T)[..., None] + (a * np.cos(H)[..., None] + b * np.sin(H)[..., None]) * np.sin(T)[..., None]; n = n.reshape(-1, 3); f = []
    for i in range(nu - 1):
        for k in range(nv): m = i * (nv + 1) + k; f += [(m, m + nv + 1, m + 1), (m + 1, m + nv + 1, m + nv + 2)]
    f = np.array(f); v = c + n * r; q = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f = f if (q * n[f[:, 0]]).sum() > 0 else f[:, ::-1]; return v, n, f
def rot(v, ax, a): return v * np.cos(a) + np.cross(ax, v) * np.sin(a) + ax * (v @ ax)[..., None] * (1 - np.cos(a))
OPEN = 1.02; META = {'bones': {b[0]: [round(float(x), 3) for x in b[2]] for b in BONES}, 'eye': {}, 'lid_open': OPEN}
for q in 'LR':
    c, n, ax, up = EYE[q]; ev, en, ef = sphere(c, ER); add('eye', ev, en, srgb(20, 12, 9), ef, *rigid(len(ev), 'head')); META['eye'][q] = {'axis': ax.round(4).tolist(), 'dir': n.round(4).tolist()}
    for nm, sg in (('lidu', 1), ('lidd', -1)):      # веко — половина сферы чуть шире глаза, в покое откинута назад на OPEN рад
        lv, ln, lf = sphere(np.zeros(3), 1.0, 14, 40, up * sg, True); lv = rot(ln, ax, -OPEN * sg * (1.0 if sg > 0 else 0.92)); edge = np.abs(ln @ up)[:, None]; add('lid', c + lv * (ER + 0.16), lv, srgb(34, 27, 25) + (srgb(104, 90, 78) - srgb(34, 27, 25)) * sst(0.10, 0.42, edge), lf, *rigid(len(lv), nm + q))
# ---------- нос, рот, зубы ----------
NP = [('e', (V(0, 25.4, 46.4), V(2.0, 1.45, 1.35)), 'nose', 1.0), ('e', (V(0.95, 24.9, 46.7), V(0.95, 0.95, 0.9)), 'nose', 0.5), ('e', (V(-0.95, 24.9, 46.7), V(0.95, 0.95, 0.9)), 'nose', 0.5), ('c', (V(0, 24.4, 47.0), V(0, 22.4, 46.6), 0.42, 0.34), 'nose', 0.5)]
def nose(p):
    d = sdf(p, NP)
    for s in (1, -1): d = -smin(-d, dist(('c', (V(0.75 * s, 24.85, 47.9), V(1.7 * s, 25.05, 46.9), 0.36, 0.22), 0, 0), p), 0.18)      # ноздри-запятые
    return -smin(-d, dist(('c', (V(0, 25.4, 47.95), V(0, 22.3, 47.05), 0.12, 0.12), 0, 0), p), 0.15)
nv_, nn_, nf_ = mesh(nose, (-3.4, 21, 44), (3.4, 28, 49), 0.14); dk = sst(-0.1, 0.5, np.minimum(*(np.linalg.norm(nv_ - V(0.95 * s, 24.9, 47.5), axis=1) for s in (1, -1))))[:, None]; add('nose', nv_, nn_, srgb(120, 62, 58) * (1 - dk) + srgb(226, 158, 150) * dk, nf_, *rigid(len(nv_), 'nose'))
def tube(pts, rad, nr=8):
    pts = np.asarray(pts, float); T = unit(np.gradient(pts, axis=0)); a = unit(np.cross(T, V(0.13, 0.98, 0.21))); b = np.cross(T, a); h = np.linspace(0, 2 * np.pi, nr, endpoint=False); n = a[:, None] * np.cos(h)[None, :, None] + b[:, None] * np.sin(h)[None, :, None]; v = pts[:, None] + n * np.asarray(rad)[:, None, None]; f = []
    for i in range(len(pts) - 1):
        for k in range(nr): m = i * nr; k2 = (k + 1) % nr; f += [(m + k, m + k2, m + nr + k), (m + k2, m + nr + k2, m + nr + k)]
    f = np.array(f); v = v.reshape(-1, 3); n = n.reshape(-1, 3); q = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return v, n, f if (q * n[f[:, 0]]).sum() > 0 else f[:, ::-1]
def onskin(p, off=0.0):
    p = np.asarray(p, float)
    for _ in range(12): p = p - grad(sdf, p) * (sdf(p) - off)[:, None]
    return p
for s in (1, -1):
    m = onskin(np.array([(0.15 * s, 21.9, 46.2), (1.0 * s, 21.2, 45.8), (2.2 * s, 20.8, 44.4), (3.4 * s, 20.7, 42.2), (4.2 * s, 21.0, 40.2)]), 0.05); v, n, f = tube(m, [0.34, 0.32, 0.28, 0.22, 0.1]); add('nose', v, n, srgb(128, 66, 62), f, *rigid(len(v), 'head'))
    for y0, dl, zz, bn_ in ((22.0, -3.0, 45.0, 'head'), (18.7, 2.4, 43.6, 'jaw')): pts = [V(0.42 * s, y0 + dl * t, zz + 0.35 * np.sin(t * 2.2)) for t in np.linspace(0, 1, 7)]; v, n, f = tube(pts, [0.42, 0.42, 0.41, 0.4, 0.38, 0.32, 0.12]); add('tooth', v, n, srgb(232, 205, 140), f, *rigid(len(v), bn_))
# ---------- семечко подсолнуха в лапках (видно только за едой) ----------
def seed_mesh(L=10.5, W=5.2, T=3.0, nu=26, nv=28):
    u, h = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 2 * np.pi, nv + 1), indexing='ij'); r = np.sin(np.pi * u ** 0.72) ** 0.72 * (1 - 0.12 * u); v = np.stack([np.cos(h) * r * W / 2, np.sin(h) * r * T / 2, (u - 0.5) * L], -1); n = unit(np.stack([np.cos(h) / W, np.sin(h) / T, (u - 0.42) * 0.10], -1)); st = 0.5 + 0.5 * np.sin(h * 7 + 0.6 * np.sin(u * 5)); st = sst(0.55, 0.8, st) * np.sin(np.pi * u) ** 0.4; c = srgb(34, 30, 30) + (srgb(206, 200, 190) - srgb(34, 30, 30)) * st[..., None]; f = []
    for i in range(nu - 1):
        for k in range(nv): m = i * (nv + 1) + k; f += [(m, m + 1, m + nv + 1), (m + 1, m + nv + 2, m + nv + 1)]
    f = np.array(f); v, n, c = v.reshape(-1, 3), n.reshape(-1, 3), c.reshape(-1, 3); q = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return v, n, c, f if (q * n[f[:, 0]]).sum() > 0 else f[:, ::-1]
v, n, c, f = seed_mesh(); tilt_ = lambda a: np.stack([a[:, 2] * 0.35 + a[:, 0] * 0.94, a[:, 1], a[:, 2] * 0.94 - a[:, 0] * 0.35], 1); rx_ = lambda a: rot(a, V(1, 0, 0), -0.95); add('seed', rx_(tilt_(v)) + V(0, 15.2, 45.6), rx_(tilt_(n)), c, f, *rigid(len(v), 'head'))
# ---------- лапки ----------
def digit(pr, base, d, L, up, b, r0, r1): m = base + d * L * 0.5 + V(0, up, 0); t = base + d * L + V(0, -0.35, 0); pr += [('c', (base, m, r0, r0 * 0.92), b, 0.35), ('c', (m, t, r0 * 0.92, r1), b, 0.25)]; return t
for s, q in ((1, 'L'), (-1, 'R')):
    fp = [('c', (V(9.4 * s, 4.6, 21.4), V(9.4 * s, 2.6, 23.4), 1.75, 1.45), 'hand' + q, 0.9), ('e', (V(9.4 * s, 2.0, 24.6), V(2.05, 1.05, 2.1)), 'hand' + q, 1.2)] + [('e', (V((9.4 + x) * s, 1.0, z), V(0.62, 0.5, 0.7)), 'hand' + q, 0.4) for x, z in ((-1.1, 24.4), (1.1, 24.4), (0, 25.7))]; tips = []
    for i in range(4): a = (i - 1.5); tips.append((digit(fp, V((9.4 + a * 0.98) * s, 1.75, 25.9), unit(V(a * 0.17 * s, 0, 1)), 3.3 - 0.35 * abs(a), 0.55, 'fing' + q, 0.60, 0.42), unit(V(a * 0.17 * s, 0, 1)), 'fing' + q))
    hp = [('c', (V(15 * s, 4.2, -25.4), V(15 * s, 2.6, -24.0), 2.0, 1.7), 'foot' + q, 0.9), ('c', (V(15 * s, 2.2, -24.0), V(15 * s, 1.85, -17.2), 1.65, 1.55), 'foot' + q, 0.9), ('e', (V(15 * s, 1.85, -17.4), V(2.45, 1.15, 2.3)), 'foot' + q, 1.0)] + [('e', (V((15 + x) * s, 0.95, z), V(0.7, 0.5, 0.8)), 'foot' + q, 0.4) for x, z in ((-1.4, -17.4), (1.4, -17.4), (-0.5, -16.2), (0.6, -16.2))]; ht = []
    for i in range(5): a = (i - 2.0); ht.append((digit(hp, V((15 + a * 0.98) * s, 1.75, -16.2 - (1.1 if abs(a) > 1.5 else 0)), unit(V(a * 0.16 * s, 0, 1)), 3.7 - 0.55 * abs(a), 0.5, 'toes' + q, 0.64, 0.44), unit(V(a * 0.16 * s, 0, 1)), 'toes' + q))
    for prs, tp, lo, hi in ((fp, tips, (5, -0.4, 18.5), (14, 6.5, 31)), (hp, ht, (10, -0.4, -28.5), (20, 6.8, -10.5))):
        l, h = (lo, hi) if s > 0 else ((-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2])); f_ = lambda p: sdf(p, prs); v, n, f = mesh(f_, l, h, 0.21); crease = noise(v, 2.2, 9)[:, None] * 0.035; tp_ = sst(3.4, 1.2, v[:, 1])[:, None]; add('paw', v, n, np.clip(srgb(206, 150, 140) * (1 - tp_) + srgb(232, 172, 162) * tp_ + crease, 0, 1), f, *weights(v, prs))
        for t, d, b in tp:      # коготки
            pts = [t + d * x + V(0, 0.12 - 0.55 * (x / 1.7) ** 2, 0) for x in np.linspace(-0.2, 1.7, 7)]; v, n, f = tube(pts, [0.27, 0.26, 0.24, 0.2, 0.15, 0.09, 0.02], 7); add('claw', v, n, srgb(222, 206, 188), f, *rigid(len(v), b))
# ---------- волосы ----------
FUR = []
def strands(mat, p, n, d, L, e0, e1, hw, colf, j, w, seg=3, bend=None):
    if mat == 'fur': FUR.append((p, n, d, L, e0, e1, hw, np.zeros_like(p) if bend is None else bend, [np.clip(colf(t), 0, 1) for t in (0.0, 0.40, 0.70, 1.0)], j, w)); return
    return strand_mesh(mat, p, n, d, L, e0, e1, hw, colf, j, w, seg, bend)
def strand_mesh(mat, p, n, d, L, e0, e1, hw, colf, j, w, seg=3, bend=None):
    """p — корень, n — нормаль, d — куда причёсан (касательная), L — длина, e0→e1 — угол к коже у корня и на кончике, hw — полутолщина (мм)"""
    N = len(p); pts = [p]; T = []
    for k in range(seg):
        t = (k + 0.5) / seg; e = e0 + (e1 - e0) * t ** 0.8; dr = unit(n * np.sin(e)[:, None] + d * np.cos(e)[:, None] + (0 if bend is None else bend * t)); pts.append(pts[-1] + dr * (L / seg)[:, None]); T.append(dr)
    T = [T[0]] + [unit(T[k] + T[k + 1]) for k in range(seg - 1)] + [T[-1]]; rnd = R.random(N); nvs = 2 * seg + 1; vv = np.zeros((N, nvs, 3)); nn = np.zeros((N, nvs, 3)); tt = np.zeros((N, nvs, 4)); uv = np.zeros((N, nvs, 2)); cc = np.zeros((N, nvs, 4))
    for i in range(nvs):
        k = i // 2 if i < 2 * seg else seg; t = k / seg; sd = 1 if i % 2 == 0 else -1; vv[:, i] = pts[k]; nn[:, i] = unit(n + T[k] * 0.25 * t); tt[:, i, :3] = T[k]; tt[:, i, 3] = sd; uv[:, i, 0] = t; uv[:, i, 1] = rnd; cc[:, i, :3] = colf(t); cc[:, i, 3] = np.clip(hw * (0.75 + 0.5 * np.sin(np.pi * min(t * 1.2, 1))) * (1 if t < 1 else 0.12) / 0.2, 0, 1)
    F = []
    for k in range(seg - 1): F += [(2 * k, 2 * k + 1, 2 * k + 2), (2 * k + 1, 2 * k + 3, 2 * k + 2)]
    F += [(2 * seg - 2, 2 * seg - 1, 2 * seg)]; f = (np.arange(N)[:, None, None] * nvs + np.array(F)[None]).reshape(-1, 3); rep = lambda a: np.repeat(a, nvs, 0); add(mat, vv.reshape(-1, 3), nn.reshape(-1, 3), np.clip(cc, 0, 1).reshape(-1, 4), f, rep(j), rep(w), uv.reshape(-1, 2), tt.reshape(-1, 4)); return pts[-1]
def scatter(v, n, f, dens, N):
    a, b, c = (v[f[:, i]] for i in range(3)); ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) * 0.5 * dens[f].mean(1); i = R.choice(len(f), N, p=ar / ar.sum()); r1 = np.sqrt(R.random(N)); r2 = R.random(N); bc = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1); return (v[f[i]] * bc[..., None]).sum(1), unit((n[f[i]] * bc[..., None]).sum(1))
def flen(p):      # длина волоса по телу, мм
    x, y, z = p.T; L = 9.4 - 1.6 * sst(16, 8, y) - 4.6 * sst(18, 34, z) - 1.6 * sst(34, 42, z) - 1.0 * sst(42, 46.5, z); L = L + 1.6 * sst(5, 10, np.abs(x)) * sst(24, 30, z) * sst(28, 22, y); lm = sst(11.5, 5.0, y) * (np.abs(x) > 6.5); L = L * (1 - lm) + 1.7 * lm; de = np.minimum(*(np.linalg.norm(p - EYE[q][0], axis=1) for q in 'LR')); L = np.minimum(L, 0.55 + 0.55 * np.maximum(de - 2.9, 0)); dn = np.linalg.norm(p - V(0, 24.8, 47), axis=1); return np.maximum(np.minimum(L, 0.45 + 0.30 * np.maximum(dn - 1.8, 0)), 0.4)
def comb(p, n):
    x, y, z = p.T; o = np.zeros_like(p); h = sst(18, 27, z)[:, None]; lm = (sst(13, 6, y) * (np.abs(x) > 6.5))[:, None]; b = np.stack([np.sign(x) * 0.10, -0.42 * sst(0.9, 0.1, np.abs(n[:, 1])), -np.ones(len(p))], 1); hd = p - V(0, 23.5, 49.5); hd = unit(hd * V(0.75, 0.75, 1.0)) + V(0, 0.0, -0.25); o = b * (1 - h) + hd * h; o = o * (1 - lm) + np.stack([x * 0, -np.ones(len(p)), np.full(len(p), -0.15)], 1) * lm
    for q in 'LR': r = p - EYE[q][0]; k = sst(7, 3, np.linalg.norm(r, axis=1))[:, None]; o = o + unit(r) * k * 0.9      # от глаза во все стороны
    wv = np.stack([noise(p, 0.28, 21), noise(p, 0.28, 22), noise(p, 0.28, 23)], 1); o = unit(o) + wv * 0.13; o = o - n * (o * n).sum(1, keepdims=True); return unit(o)
de = np.minimum(*(np.linalg.norm(bv - EYE[q][0], axis=1) for q in 'LR')); dens = np.clip(6.5 / flen(bv), 0.85, 5.0) * (de > 3.05) * (np.linalg.norm((bv - V(0, 25.0, 47.2)) / V(1.25, 1.0, 1.0), axis=1) > 2.0); dens = dens * np.where((np.abs(bv[:, 0]) < 0.5) & (bv[:, 2] > 45) & (bv[:, 1] < 25), 0, 1)
p, n = scatter(bv, bn, bf, dens, NH); L = flen(p) * np.exp(R.normal(0, 0.13, NH)); d = comb(p, n); long_ = R.random(NH) < 0.05; L = np.where(long_, L * 1.28, L)
from scipy.spatial import cKDTree
az = R.normal(0, 0.16, NH)[:, None]; d = unit(d + np.cross(n, d) * az); sn = sst(30, 44, p[:, 2]); e0 = np.radians(R.normal(50, 7, NH) - 22 * sn); e1 = np.radians(R.normal(13, 7, NH) + 2 * sn); tip0 = p + (n * 0.42 + d * 0.86) * L[:, None]
ci = R.choice(NH, NH // 11, replace=False); _, k = cKDTree(p[ci] / 1.0).query(p); own = ci[k]; bend = (tip0[own] - tip0) / np.maximum(L, 0.6)[:, None] * np.clip(R.normal(0.62, 0.22, NH), 0, 1)[:, None] * np.clip(L / 4, 0.15, 1)[:, None]      # пряди: кончики сходятся к общей
A, Sx = coat(p, n); mix = lambda a, b, k: a + (b - a) * np.asarray(k)[:, None]; br = np.exp(R.normal(0, 0.10, NH))[:, None]; tipd = (R.random(NH) < 0.68) * R.uniform(0.55, 1.0, NH); buff = np.exp(-((A - 0.55) / 0.30) ** 2); dl = np.exp(-((A - 0.86) / 0.12) ** 2) * (p[:, 2] < 26); isA = R.random(NH) < A; gry = R.random(NH)
def col(t):
    a = SLATE + (BAND - SLATE) * sst(0.34, 0.62, t); a = np.repeat(a[None], NH, 0); a = mix(a, a * V(0.62, 0.58, 0.55), dl * 0.7 * sst(0.4, 0.7, t)); a = mix(a, np.broadcast_to(TIP, a.shape), tipd * sst(0.70, 0.95, t)); a = mix(a, a * 0 + srgb(150, 144, 136), gry * 0.35 * sst(0.4, 0.7, t)); a = mix(a, a * 0 + STR + (SLATE * 0.6 - STR) * (1 - sst(0.1, 0.5, t)), Sx * 0.94); w_ = WR + (WHT - WR) * sst(0.10, 0.42, t); return np.where(isA[:, None], a, w_) * br
j, w = weights(p); hw = R.uniform(0.030, 0.050, NH) * np.clip(L / 5, 0.62, 1.0); strands('fur', p, n, d, L, e0, e1, hw, col, j, w, 3, bend)
for q in 'LR':      # уши: короткий пушок, по краю светлее; пучок у основания
    vv, v2, nn, fa, uv, U = earS[q]
    for vs, ns, N, c0, L0 in ((vv, nn, 1500, srgb(226, 216, 206), 0.9), (v2, -nn, 3600, srgb(96, 86, 80), 1.25)):
        p, n = scatter(vs, ns, fa, np.ones(len(vs)) * (0.35 + np.maximum(np.abs(uv[:, 1]), uv[:, 0]) ** 3 * 2), N); d = U - n * (n @ U)[:, None]; d = unit(d + R.normal(0, 0.25, p.shape)); c1 = np.repeat(c0[None], N, 0) * np.exp(R.normal(0, 0.14, N))[:, None]; strands('fur', p, n, d, L0 * np.exp(R.normal(0, 0.25, N)), np.full(N, 0.75), np.full(N, 0.30), np.full(N, 0.028), lambda t: c1, *rigid(N, 'ear' + q), 2)
for b, pr_, e in [(x, None, None) for x in ()]: pass
for q, s in (('L', 1), ('R', -1)):      # лапки сверху опушены белым, пальцы голые
    for bn_, c0, N, hf in (('hand', V(9.4 * s, 3.0, 23.0), 2600, 5.0), ('foot', V(15 * s, 2.8, -21), 5200, 8.0)):
        i0 = 2 * 'LR'.index(q) + (0 if bn_ == 'hand' else 1); vs, ns, fa = PR['paw'][0][i0], PR['paw'][1][i0], PR['paw'][3][i0] - sum(len(x) for x in PR['paw'][0][:i0]); zf = vs[:, 2] - (27.6 if bn_ == 'hand' else -14.2); dn = sst(1.6, -1.6, zf) * (0.25 + 0.75 * sst(-0.45, 0.2, ns[:, 1])); p, n = scatter(vs, ns, fa, dn + 1e-5, N); d = V(0, 0, 1) - n * n[:, 2:3]; d = unit(d + R.normal(0, 0.22, p.shape)); wc = np.repeat(WHT[None], N, 0) * R.uniform(0.86, 1.02, N)[:, None]; strands('fur', p, n, d, R.uniform(0.8, 1.7, N), np.full(N, 0.6), np.full(N, 0.16), np.full(N, 0.034), lambda t: wc * (0.8 + 0.2 * t), *weights(p, [('e', (c0, V(3, 3, hf)), bn_ + q, 1)]), 2)
# веки: короткий мех, чтобы закрытые глаза не выглядели голыми
for q in 'LR':
    c, en, ax, up = EYE[q]
    for nm, sg in (('lidu', 1), ('lidd', -1)):
        N = 900; u = R.normal(size=(N, 3)); u = unit(u); k = u @ up * sg; u = np.where((k < 0.06)[:, None], u - 2 * (u @ up)[:, None] * up, u); u = u[(u @ up * sg > 0.06)]; N = len(u); r = rot(u, ax, -OPEN * sg * (1.0 if sg > 0 else 0.92)); d = up * sg - r * (r @ up)[:, None] * sg; d = rot(up[None] * sg - u * (u @ up)[:, None] * sg, ax, -OPEN * sg * (1.0 if sg > 0 else 0.92)); c1 = (BAND * 0.62 + SLATE * 0.30)[None] * np.exp(R.normal(0, 0.12, N))[:, None]; strands('fur', c + r * (ER + 0.15), r, unit(d + R.normal(0, 0.12, d.shape)), R.uniform(0.7, 1.15, N), np.full(N, 0.50), np.full(N, 0.10), np.full(N, 0.032), lambda t: c1, *rigid(N, nm + q), 2)
# ---------- усы ----------
for q, s in (('L', 1), ('R', -1)):
    pp = []; dd = []; ll = []
    for r_ in range(5):
        for k_ in range(6): pp.append((1.7 * s + 0.62 * k_ * s * 0.9, 24.6 - 0.72 * r_, 46.0 - 0.95 * k_)); a = np.radians(28 + 11 * k_ + R.normal(0, 4)); e = np.radians(24 - 13 * r_ + R.normal(0, 4)); dd.append((np.sin(a) * np.cos(e) * s, np.sin(e), np.cos(a) * np.cos(e))); ll.append((9 + 4.0 * k_) * (1 - 0.06 * abs(r_ - 1.5)) * np.exp(R.normal(0, 0.08)))
    pp = onskin(np.array(pp), -0.1); dd = unit(np.array(dd)); ll = np.minimum(np.array(ll), 28.0); N = len(pp); n = grad(sdf, pp); sg = R.random(N) < 0.6; c0 = np.where(sg[:, None], srgb(236, 232, 224), srgb(70, 60, 52))
    # прямые, плавно загнуты назад и вниз
    e = np.zeros(N); bend = np.stack([np.zeros(N), np.full(N, -0.20), np.full(N, -0.62)], 1); strands('whisker', pp, unit(np.cross(dd, V(0, 1, 0))), dd, ll, e, e, np.full(N, 0.062), lambda t: c0, *rigid(N, 'whisk' + q), 9, bend)
    c, en, ax, up = EYE[q]; pp = onskin(c + up * 4.0 + ax[None] * np.linspace(-1.2, 1.6, 4)[:, None], -0.05); dd = unit(up[None] * 0.8 + en[None] * 0.7 + V(0, 0, -0.3)); N = 4; bend = np.tile(V(0, -0.15, -0.6), (N, 1)); strands('whisker', pp, unit(np.cross(np.repeat(dd, N, 0), V(0, 0, 1))), np.repeat(dd, N, 0), R.uniform(8, 14, N), np.zeros(N), np.zeros(N), np.full(N, 0.045), lambda t: np.repeat(srgb(60, 52, 46)[None], N, 0), *rigid(N, 'head'), 7, bend)
# мордочка у джунгарика короткая: всё впереди глаз сжато на 14 %
WZ = lambda v: np.concatenate([v[..., :2], np.where(v[..., 2:] > 34, 34 + (v[..., 2:] - 34) * 0.86, v[..., 2:])], -1)
for m in PR:
    if m not in ('eye', 'lid'): PR[m][0] = [WZ(v) for v in PR[m][0]]
FUR = [(WZ(f[0]),) + f[1:] for f in FUR]; BONES = [(n, p, x if n.startswith('lid') else WZ(x)) for n, p, x in BONES]; META['bones'] = {b[0]: [round(float(x), 3) for x in b[2]] for b in BONES}
# ---------- запись ----------
J = {'asset': {'version': '2.0', 'generator': 'svinenok'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': [], 'buffers': [{}], 'skins': []}; Bf = bytearray()
def acc(a, typ, tgt=None, norm=False, mm=False):
    while len(Bf) % 4: Bf.append(0)
    bvw = {'buffer': 0, 'byteOffset': len(Bf), 'byteLength': a.nbytes}
    if tgt: bvw['target'] = tgt
    J['bufferViews'].append(bvw); Bf.extend(a.tobytes()); x = {'bufferView': len(J['bufferViews']) - 1, 'componentType': {'f4': 5126, 'u4': 5125, 'u1': 5121, 'u2': 5123}[a.dtype.str[1:]], 'count': a.size if typ == 'SCALAR' else len(a), 'type': typ}
    if norm: x['normalized'] = True
    if mm: x['min'] = a.min(0).tolist(); x['max'] = a.max(0).tolist()
    J['accessors'].append(x); return len(J['accessors']) - 1
J['nodes'].append({'name': 'svinenok', 'children': [1]}); off = 1
for i, (nm, par, x) in enumerate(BONES): q = x - (BONES[BI[par]][2] if par else 0); J['nodes'].append({'name': nm, 'translation': [round(float(t) * 1e-3, 7) for t in q]}); ch = [off + k for k, b in enumerate(BONES) if b[1] == nm]; J['nodes'][-1].update({'children': ch} if ch else {})
ib = np.tile(np.eye(4), (len(BONES), 1, 1)); ib[:, 3, :3] = [-b[2] * 1e-3 for b in BONES]; J['skins'].append({'joints': [off + i for i in range(len(BONES))], 'skeleton': off, 'inverseBindMatrices': acc(ib.astype('<f4').reshape(-1, 16), 'MAT4')})
st = {}
for m, e in PR.items():
    v, n, c, f, jj, ww, uv, tn = (np.concatenate(e[i]) for i in range(8)); J['materials'].append({'name': m, 'doubleSided': m in ('whisker', 'ear', 'lid'), 'pbrMetallicRoughness': {}}); w8 = np.round(ww * 255).astype(int); w8[:, 0] += 255 - w8.sum(1)
    at = {'POSITION': acc((v * 1e-3).astype('<f4'), 'VEC3', 34962, mm=True), 'NORMAL': acc(unit(n).astype('<f4'), 'VEC3', 34962), 'COLOR_0': acc(np.round(np.clip(c, 0, 1) * 255).astype('u1'), 'VEC4', 34962, True), 'TEXCOORD_0': acc(uv.astype('<f4'), 'VEC2', 34962), 'JOINTS_0': acc(jj.astype('u1'), 'VEC4', 34962), 'WEIGHTS_0': acc(w8.astype('u1'), 'VEC4', 34962, True)}
    if m == 'whisker': at['TANGENT'] = acc(tn.astype('<f4'), 'VEC4', 34962)
    J['meshes'].append({'name': m, 'primitives': [{'attributes': at, 'indices': acc(f.reshape(-1).astype('<u4'), 'SCALAR', 34963), 'material': len(J['materials']) - 1}]}); J['nodes'].append({'name': 'm_' + m, 'mesh': len(J['meshes']) - 1, 'skin': 0}); J['nodes'][0]['children'].append(len(J['nodes']) - 1); st[m] = (len(v), len(f))
while len(Bf) % 4: Bf.append(0)
J['buffers'][0]['byteLength'] = len(Bf); js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); open(OUT, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(Bf)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(Bf), 0x004E4942) + bytes(Bf)); json.dump(META, open(OUT.replace('.glb', '.json'), 'w'))
import zlib
cat = lambda i: np.concatenate([np.asarray(f[i], float) for f in FUR]); N = len(cat(3)); o = R.permutation(N); p, n, d, L, e0, e1, hw, bd = (cat(i)[o] for i in range(8)); ck = [np.concatenate([np.asarray(f[8][t], float) for f in FUR])[o] for t in range(4)]; jj = cat(9)[o].astype('u1'); ww = np.round(cat(10)[o] * 255).astype(int); ww[:, 0] += 255 - ww.sum(1)
A = np.zeros((N, 5, 4), '<f2'); A[:, 0, :3] = p; A[:, 0, 3] = L; A[:, 1, :3] = n; A[:, 1, 3] = hw; A[:, 2, :3] = d; A[:, 2, 3] = e0; A[:, 3, :3] = bd; A[:, 3, 3] = e1; A[:, 4, 0] = R.random(N)
Bc = np.zeros((N, 6, 4), 'u1')
for t in range(4): Bc[:, t, :3] = np.round(ck[t] * 255); Bc[:, t, 3] = 255
Bc[:, 4] = jj; Bc[:, 5] = ww.astype('u1'); TW = 3840
def tex(X): k = X.shape[1]; h = -(-N * k // TW); Y = np.zeros((h * TW, 4), X.dtype); Y[:N * k] = X.reshape(-1, 4); return Y.tobytes(), h
(a, ha), (b, hb) = tex(A), tex(Bc); z = zlib.compress(a + b, 9); open(OUT.replace('.glb', '_fur.bin'), 'wb').write(struct.pack('<5I', N, TW, ha, hb, len(a) + len(b)) + z); print('волосков', N, 'МБ', round(len(z) / 1e6, 2))
a = np.concatenate(PR['skin'][0]); print('размер шкурки, мм', np.ptp(a, 0).round(1), 'низ', a[:, 1].min().round(2), 'МБ', round(len(Bf) / 1e6, 1)); print({m: s for m, s in st.items()})
