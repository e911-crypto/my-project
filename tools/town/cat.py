# Кошки у столовой: рыжий толстый кот, чёрно-белая худощавая кошка, белый котёнок. python3 cat.py <папка> <ryzhiy|ryaba|kotenok> [тыс. волосков]
# Мм, стоит на полу; x — влево, y — вверх, z — вперёд. Взрослая кошка: длина тела с головой ≈ 46 см, высота 23–25 см, хвост ≈ 30 см (en.wikipedia.org/wiki/Cat); остальные размеры — ОЦЕНКА.
import sys; sys.path.insert(0, '/tmp/claude-0/s/858335381994/scratchpad/ph')
from furlib import *
OUT, WHO = sys.argv[1], sys.argv[2]; NH = int(float(sys.argv[3]) * 1000) if len(sys.argv) > 3 else 240000
P = {'ryzhiy': dict(f=1.3, leg=1.0, tr=1.04, hk=1.05, tl=285, ta=1.25, sc=1.13, h=1.12, ear=0.95, seed=11), 'ryaba': dict(f=0.05, leg=1.03, tr=1.0, hk=0.97, tl=290, ta=1.0, sc=0.99, h=0.92, ear=1.03, seed=23), 'kotenok': dict(f=0.45, leg=0.80, tr=0.80, hk=1.24, tl=165, ta=0.95, sc=0.55, h=1.45, ear=1.02, seed=37)}[WHO]
F, LG, TR, HK = P['f'], P['leg'], P['tr'], P['hk']; DY = 195 * (LG - 1); lx = 1 + 0.18 * F
B = []; bone = lambda n, p, *x: B.append((n, p, V(*x)))
bone('root', None, 0, 210 + DY, -60 * TR); bone('hips', 'root', 0, 216 + DY, -112 * TR); bone('spine1', 'hips', 0, 226 + DY, -62 * TR); bone('spine2', 'spine1', 0, 226 + DY, -8 * TR); bone('chest', 'spine2', 0, 218 + DY, 48 * TR); bone('neck1', 'chest', 0, 222 + DY, 92 * TR); bone('neck2', 'neck1', 0, 243 + DY, 123 * TR); HJ = V(0, 266 + DY, 149 * TR); bone('head', 'neck2', *HJ); HC = HJ + V(0, 2, 28) * HK; H = lambda x, y, z: HC + V(x, y, z) * HK; bone('jaw', 'head', *H(0, -9, 4))
for s, q in ((1, 'L'), (-1, 'R')):
    bone('scap' + q, 'chest', 21 * s, 236 + DY, 74 * TR); bone('arm' + q, 'scap' + q, 31 * s * lx, 188 + DY, 104 * TR); bone('fore' + q, 'arm' + q, 33 * s * lx, 115 * LG, 62 * TR); bone('hand' + q, 'fore' + q, 29 * s * lx, 33, 76 * TR); bone('fing' + q, 'hand' + q, 29 * s * lx, 11, 88 * TR)
    bone('thigh' + q, 'hips', 27 * s, 200 + DY, -120 * TR); bone('shin' + q, 'thigh' + q, 38 * s * lx, 128 * LG, -72 * TR); bone('foot' + q, 'shin' + q, 33 * s * lx, 72 * LG, -150 * TR); bone('toes' + q, 'foot' + q, 32 * s * lx, 12, -130 * TR)
    bone('ear' + q, 'head', *H(21 * s, 20, -1)); bone('whisk' + q, 'head', *H(9 * s, -13, 40)); bone('lidu' + q, 'head', *H(16.8 * s, 2, 17.6)); bone('lidd' + q, 'head', *H(16.8 * s, 2, 17.6))
NT = 9; T0 = V(0, 217 + DY, -158 * TR); a = np.linspace(0, 1, NT + 1); tx = P['tl'] * a; ang = np.radians(-38 - 34 * np.sin(np.pi * a * 0.8) + 58 * a ** 2); tp_ = [T0]
for i in range(NT): m = 0.5 * (ang[i] + ang[i + 1]); tp_.append(tp_[-1] + V(0, np.sin(m), -np.cos(m)) * P['tl'] / NT)
TP = np.array(tp_); TP[:, 1] = np.maximum(TP[:, 1], 24)
for i in range(NT): bone('tail%d' % i, 'hips' if i == 0 else 'tail%d' % (i - 1), *TP[i])
b = Beast(B, {'*': 10.0 * HK, 'jaw': 3.0 * HK, 'head': 7.0, 'fingL': 3.0, 'fingR': 3.0, 'toesL': 3.0, 'toesR': 3.0, **{'tail%d' % i: 7.0 for i in range(NT)}}, P['seed']); R = b.R; J = {x[0]: x[2] for x in B}
e = lambda c, r, bn, k=8, a=0.0: ('e', (V(*c), V(*r), a), bn, k); c_ = lambda p, q, ra, rb, bn, k=8: ('c', (np.asarray(p, float), np.asarray(q, float), ra, rb), bn, k)
hr = lambda x, y, z: V(x, y, z) * HK; he = lambda x, y, z, rx, ry, rz, bn, k, a=0.0: ('e', (H(x, y, z), hr(rx, ry, rz), a), bn, k * HK)
g = 3.5 * F
BODY = [e((0, 184 + DY, 62 * TR), (41 + 13 * F, 56 + 5 * F, 70), 'chest', 10), e((0, 180 + DY - 9 * F, 5 * TR), (41 + 25 * F, 48 + 17 * F, 64), 'spine2', 26), e((0, 183 + DY - 15 * F, -52 * TR), (39 + 32 * F, 44 + 23 * F, 62), 'spine1', 28), e((0, 196 + DY - 4 * F, -112 * TR), (41 + 17 * F, 44 + 8 * F, 56), 'hips', 26),
    c_((0, 224 + DY, -120 * TR), (0, 226 + DY, 40 * TR), 20 + 5 * F, 22 + 5 * F, 'spine1', 24), c_((0, 208 + DY, 84 * TR), J['neck2'], 40 + 9 * F, 34 + 9 * F, 'neck1', 22), c_(J['neck2'], H(0, -3, -14), 34 + 8 * F, 30 * HK, 'neck2', 16)] + ([e((0, 122 + DY - 12 * F, -62 * TR), (40, 22, 52), 'spine1', 30)] if F > 0.7 else [])
HEAD = [he(0, 4, -8, 28, 24.5, 32, 'head', 9), he(0, 8.5, 13, 21.5, 16, 17, 'head', 9), he(18, -8, 6, 14.5 + g * .4, 14, 19, 'head', 9), he(-18, -8, 6, 14.5 + g * .4, 14, 19, 'head', 9), he(17.5, -17, 1, 13 + g, 12 + g * .7, 16, 'head', 10), he(-17.5, -17, 1, 13 + g, 12 + g * .7, 16, 'head', 10), c_(H(0, 3.0, 21), H(0, -6.0, 41), 11.0 * HK, 7.6 * HK, 'head', 7), he(7.6, -14.0, 38.0, 9.2, 8.2, 9.2, 'head', 4.5), he(-7.6, -14.0, 38.0, 9.2, 8.2, 9.2, 'head', 4.5), he(0, -10, 44, 4.6, 5.0, 4.6, 'head', 3)]
JAW = [he(0, -22.0, 35.0, 7.8, 5.6, 8.4, 'jaw', 5), c_(H(12, -19, 8), H(4, -22, 32), 8.5 * HK, 5.8 * HK, 'jaw', 7), c_(H(-12, -19, 8), H(-4, -22, 32), 8.5 * HK, 5.8 * HK, 'jaw', 7)]
LIMB = []; TIPS = []
for s, q in ((1, 'L'), (-1, 'R')):
    LIMB += [c_(J['scap' + q] + V(4 * s, -8, 0), J['arm' + q], 20 + 3 * F, 25 + 4 * F, 'scap' + q, 18), c_(J['arm' + q], J['fore' + q], 24 + 4 * F, 16.5 + 2 * F, 'arm' + q, 14), c_(J['fore' + q], J['hand' + q], 15.5 + 2 * F, 9.6 + F, 'fore' + q, 7), c_(J['hand' + q], J['fing' + q] + V(0, 2, -3), 9.6 + F, 10.6 + F, 'hand' + q, 5), ('e', (J['fing' + q] + V(0, 0, 3), V(13.4, 9.6, 14.5)), 'hand' + q, 6)]
    LIMB += [('e', (J['thigh' + q] * 0.42 + J['shin' + q] * 0.58 + V(-3 * s, 6, -14), V(21 + 6 * F, 55, 41 + 5 * F), 0.42), 'thigh' + q, 16), c_(J['thigh' + q] + V(2 * s, -4, 0), J['shin' + q], 34 + 5 * F, 20 + 3 * F, 'thigh' + q, 16), c_(J['shin' + q] + V(0, -2, -4), J['foot' + q] + V(0, 6, 4), 19 + 3 * F, 9.2 + F, 'shin' + q, 10), c_(J['foot' + q], J['toes' + q] + V(0, 3, -4), 9.0 + F, 9.8 + F, 'foot' + q, 5), ('e', (J['toes' + q] + V(0, -0.5, 5), V(12.6, 9.4, 15.5)), 'foot' + q, 6)]
    for j, bn, L in ((J['fing' + q], 'fing' + q, 1.0), (J['toes' + q], 'toes' + q, 1.05)):
        for i in range(4): a = i - 1.5; d = unit(V(a * 0.16, 0, 1)); o = j + V(a * 5.9, -1.6, 9.5 - 1.6 * abs(a)); LIMB += [('e', (o + d * 6.0 * L, V(4.3, 7.0, 8.2)), bn, 1.6)]; TIPS.append((o + d * 12.2 * L + V(0, 0.2, 0), d, bn))
TAIL = [c_(TP[i], TP[i + 1], (12.5 - 5.5 * i / NT) * P['ta'], (12.5 - 5.5 * (i + 1) / NT) * P['ta'], 'tail%d' % i, 5) for i in range(NT)]
ALL = BODY + HEAD + JAW + LIMB + TAIL; ER = 9.7 * HK; OPU, OPD = 0.66, 0.50; EYE = {}
for q, s in (('L', 1), ('R', -1)): n = unit(V(0.30 * s, 0.05, 0.95)); ax = unit(np.cross(V(0.24 * s, 1, 0), n)); up = np.cross(n, ax); EYE[q] = (H(16.8 * s, 2, 17.6), n, ax, up)      # ax — ось век: наружный угол глаза чуть выше внутреннего
lo, hi = V(-105, -2, TP[:, 2].min() - 30), V(105, 330 + DY * 1 + 40 * (HK - 1) * 3, H(0, 0, 60)[2])
def sk(p):      # поле тела: считаем только ближние части — так в разы быстрее
    d = sdf(p, ALL)
    for q in 'LR': d = np.maximum(d, ER + 0.25 * HK - np.linalg.norm(p - EYE[q][0], axis=-1))
    d = np.maximum(d, -(dist(('c', (H(-7.0, -17.6, 45.0), H(7.0, -17.6, 45.0), 0.9 * HK, 0.9 * HK), 0, 0), p))); return d
def region(prims, lo, hi, h, cut): return mesh(lambda p: np.maximum(sk(p), cut(p)), lo, hi, h)
zc = HJ[2] - 6; full = lambda p: sk(p); v, n, f = mesh(full, lo, hi, 2.6)      # тело
hv, hn, hf = mesh(lambda p: np.maximum(sk(p), H(0, 0, -16)[2] - p[..., 2]), V(-48, -48, -20) * HK + HC, V(48, 40, 56) * HK + HC, 1.05 * HK)      # голова мельче
pv, pn, pf = mesh(lambda p: np.maximum(sk(p), p[..., 1] - 26.0), V(-60, -2, -165 * TR), V(60, 30, 120 * TR), 1.15)      # лапы мельче
keep = lambda v, f, m: (lambda k: (np.cumsum(k) - 1)[f[m[f].all(1)]])(np.isin(np.arange(len(v)), np.unique(f[m[f].all(1)])))
def part(v, n, f, m): ff = f[m[f].all(1)]; u, iv = np.unique(ff, return_inverse=True); return v[u], n[u], iv.reshape(-1, 3)
parts = [part(v, n, f, ~((v[:, 2] > H(0, 0, -12)[2]) & (v[:, 1] > HC[1] - 47 * HK) & (np.abs(v[:, 0]) < 48 * HK)) & ~(v[:, 1] < 22.0)), part(hv, hn, hf, hv[:, 2] > H(0, 0, -15)[2]), part(pv, pn, pf, pv[:, 1] < 25.0)]
SRT, WHT = srgb(238, 196, 150), srgb(246, 243, 237)
near = lambda p: np.minimum(*(np.linalg.norm(p - EYE[q][0], axis=1) for q in 'LR'))
hl = lambda p: (p - HC) / HK
tq = cKDTree(np.array([TP[i] + (TP[i + 1] - TP[i]) * t for i in range(NT) for t in np.linspace(0, 1, 12)]))
isH = lambda p: sst(-22, -10, hl(p)[:, 2]) * (p[:, 1] > HC[1] - 50 * HK)
def tail_t(p): d, i = tq.query(p); return np.where(d < 34, i / (NT * 12), -1.0)
def mixc(a, b, k): k = np.asarray(k, float); return a + (b - a) * (k[:, None] if k.ndim else k)
def coat(p, n):
    """цвет вершины волоса, цвет подшёрстка, доля тёмных кончиков"""
    N = len(p); x, y, z = p.T; q = hl(p); tt = tail_t(p); h = isH(p); w1, w2 = noise(p, 0.022, 3), noise(p, 0.06, 4); lm = np.clip((95 * LG - y) / 20, 0, 1) * (tt < 0)
    if WHO == 'kotenok': return np.repeat(srgb(247, 244, 238)[None], N, 0), np.repeat(srgb(250, 247, 243)[None], N, 0), np.zeros(N)
    if WHO == 'ryzhiy':
        base = np.repeat(srgb(203, 147, 98)[None], N, 0); dk = srgb(140, 80, 44); pale = srgb(240, 208, 168)
        side = z / 21.0 + 0.55 * w1 + 0.18 * w2 + 0.12 * np.sin(y * 0.05); st = 0.5 + 0.5 * np.cos(side * 2 * np.pi); st = sst(0.50, 0.86, st + 0.10 * w2) * sst(105, 135, y - DY) * (1 - 0.5 * sst(205, 235, y - DY))      # полосы на боках
        dors = np.exp(-(np.abs(x + 2 * w2) / 9.0) ** 3) * sst(0.55, 0.85, n[:, 1]) * (tt < 0); leg = sst(0.52, 0.82, 0.5 + 0.5 * np.cos(y / 17.0 * 2 * np.pi + 0.9 * w1)) * lm * sst(26, 40, y); ring = sst(0.50, 0.80, 0.5 + 0.5 * np.cos(np.maximum(tt, 0) * 9.5 * 2 * np.pi + 0.5 * w2)) * (tt >= 0) * 0.85 + sst(0.88, 0.95, tt)
        fx = np.abs(q[:, 0]); m1 = sst(0.45, 0.8, 0.5 + 0.5 * np.cos((q[:, 0] + 0.10 * (q[:, 1] - 20) * np.sign(q[:, 0])) / 7.6 * 2 * np.pi + 0.35 * w2)) * sst(8, 15, q[:, 1]) * sst(19, 13, fx) * sst(-28, -10, q[:, 2]); ck = np.maximum(np.exp(-((q[:, 1] - 1.5 + 0.10 * (q[:, 2] - 20)) / 2.0) ** 2), np.exp(-((q[:, 1] + 9 + 0.30 * (q[:, 2] - 20)) / 2.2) ** 2)) * sst(20, 25, fx) * sst(22, 8, q[:, 2]); hd = np.maximum(m1, ck)
        k = np.where(h > 0.5, hd, np.clip(np.maximum.reduce([st * (1 - lm) * (tt < 0), dors, leg, np.clip(ring, 0, 1)]), 0, 1)); col = mixc(base, dk, k * 0.92); bl = sst(-0.25, -0.75, n[:, 1]) * (tt < 0) * (1 - h) * sst(60, 90, y); muz = h * np.maximum(sst(-8, -14, q[:, 1]) * sst(24, 32, q[:, 2]), sst(-17, -22, q[:, 1]) * sst(-5, 10, q[:, 2])); ey = np.exp(-((near(p) - ER * 1.12) / (2.2 * HK)) ** 2) * h; col = mixc(col, pale, np.clip(np.maximum.reduce([bl * 0.8, muz * 0.95, ey * 0.55, sst(20, 8, y) * 0.5]), 0, 1)); return col, mixc(np.repeat(srgb(236, 210, 176)[None], N, 0), col, 0.25), np.full(N, 0.22)
    # чёрно-белая: белые манишка, живот, морда клином, «носочки»
    bk = np.repeat(srgb(27, 23, 22)[None], N, 0); nz = 6.5 * w1 + 3.0 * w2
    chest = sst(-3, 3, (z - 70 * TR) * 0.55 - np.abs(x) * 0.75 - (y - DY - 208) * 0.42 + nz * 0.8 - 6) * sst(150, 180, y + 60) * (y > 90); belly = sst(-2, 3, 148 + DY - y - np.abs(x) * 0.22 + nz * 0.7) * (np.abs(x) < 60) * (tt < 0) * (1 - lm) * sst(-0.05, -0.45, n[:, 1] - 0.1); sock = np.where(z > -20, sst(-2, 2, 40 + nz * 1.3 + 12 * (x > 0) - y), sst(-2, 2, 62 + nz * 1.4 - 16 * (x > 0) - y)) * (tt < 0)
    bz = sst(-1.5, 1.5, (3.2 + 0.40 * np.maximum(12 - q[:, 1], 0) ** 1.12 + 0.9 * w2) - np.abs(q[:, 0] + 0.8)) * sst(8, 14, q[:, 2]) * sst(21, 15, q[:, 1] + 1.5 * w2); jw = sst(-13, -19, q[:, 1] + 1.6 * w1 + 0.10 * np.abs(q[:, 0])); wh = np.where(h > 0.5, np.maximum(bz, jw), np.clip(np.maximum.reduce([chest, belly, sock]), 0, 1)); wh = np.maximum(wh, sst(0.93, 0.965, tt)); wh = (R.random(N) < wh) * 1.0; return mixc(bk, WHT, wh), mixc(np.repeat(srgb(40, 34, 32)[None], N, 0), srgb(236, 232, 226), wh), np.zeros(N)
SKN = {'ryzhiy': srgb(196, 140, 104), 'ryaba': srgb(120, 100, 96), 'kotenok': srgb(232, 196, 184)}[WHO]
for v, n, f in parts:
    c, u, _ = coat(v, n); k = 0.55 * c + 0.20 * SKN * (0.3 if WHO == 'ryaba' else 1); e_ = sst(ER * 1.16, ER * 1.05, near(v))[:, None]; k = k + ({'ryzhiy': srgb(150, 92, 78), 'ryaba': srgb(24, 18, 17), 'kotenok': srgb(206, 140, 130)}[WHO] - k) * e_; pad = (sst(4.0, 1.4, v[:, 1]) * sst(-0.5, -0.8, n[:, 1]))[:, None]; k = k + ((srgb(214, 142, 132) if WHO != 'ryaba' else srgb(70, 52, 50)) - k) * pad; b.add('skin', v, n, k, f, b.weights(v, ALL))
# ---------- уши ----------
earS = {}; EH, EW = 47 * HK * P['ear'], 21.5 * HK * P['ear']
for s, q in ((1, 'L'), (-1, 'R')):
    o = H(20.5 * s, 17.5, -2); U = unit(V(0.36 * s, 0.93, 0.02)); Fd = V(0.46 * s, -0.10, 0.84); Fd = unit(Fd - U * (Fd @ U)); W = np.cross(U, Fd); nu, nv = 36, 31; u, w = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing='ij'); hw = EW * (1 - u ** 1.35) ** 0.80 * (1 - 0.04 * np.sin(np.pi * u)) + 0.7 * HK * (1 - u); cup = 15.5 * HK * np.abs(w) ** 1.9 * (1 - 0.72 * u) - 5.0 * HK * np.sin(np.pi * np.minimum(u * 0.9 + 0.1, 1)) + 2.2 * HK * u ** 2
    c = o + U * (u * EH - 5 * HK)[..., None] + W * (w * hw + 1.5 * HK * s * u * (1 - u))[..., None] + Fd * cup[..., None]; nn = unit(np.cross(np.gradient(c, axis=0), np.gradient(c, axis=1)) + 1e-9); nn = nn * np.sign(nn[nu // 3, nv // 2] @ Fd); th = 0.62 * HK * (1 - np.abs(w) ** 8) * np.minimum(1, (1 - u) * 12); vv = (c + nn * th[..., None]).reshape(-1, 3); v2 = (c - nn * th[..., None]).reshape(-1, 3); nf_ = nn.reshape(-1, 3); fa = orient(vv, nf_, grid(nu, nv)); ed = np.maximum(np.abs(w), u).reshape(-1)[:, None]; uv = np.c_[u.reshape(-1), w.reshape(-1)]; pk = srgb(226, 158, 146) if WHO != 'ryaba' else srgb(150, 108, 102); bc = {'ryzhiy': srgb(176, 104, 54), 'ryaba': srgb(26, 22, 21), 'kotenok': srgb(238, 214, 204)}[WHO]
    b.add('ear', vv, nf_, pk * (1 - 0.35 * ed ** 6) + bc * 0.35 * ed ** 6, fa, b.rigid(len(vv), 'ear' + q), uv); b.add('ear', v2, -nf_, bc, fa[:, ::-1], b.rigid(len(v2), 'ear' + q), uv); earS[q] = (vv, v2, nf_, fa, uv, U)
# ---------- глаза и веки ----------
b.meta.update({'eye': {}, 'lid_open': [OPU, OPD], 'who': WHO, 'h': round(float(J['chest'][1]) * P['sc'], 1), 'tail': NT, 'k': P['sc']})
for q in 'LR':
    c, n, ax, up = EYE[q]; ev, en, ef = sphere(c, ER, 44, 65, n); d = unit(ev - c); cx = (d * n).sum(1); bulge = 1 + 0.085 * sst(0.55, 1.0, cx); ev = c + d * ER * bulge[:, None]; b.add('eye', ev, d, np.c_[np.repeat(cx[:, None] * 0.5 + 0.5, 3, 1)], ef, b.rigid(len(ev), 'head'), np.stack([(d * ax).sum(1), (d * up).sum(1)], 1), np.c_[np.repeat(ax[None], len(ev), 0), np.ones(len(ev))]); b.meta['eye'][q] = {'axis': ax.round(4).tolist(), 'dir': n.round(4).tolist()}
    rim = {'ryzhiy': srgb(150, 92, 78), 'ryaba': srgb(24, 18, 17), 'kotenok': srgb(206, 140, 130)}[WHO]
    for nm, sg, OP in (('lidu', 1, OPU), ('lidd', -1, OPD)):
        lv, ln, lf = sphere(np.zeros(3), 1.0, 18, 57, up * sg, True); lr = rot(ln, ax, -OP * sg); eg = np.abs(ln @ up)[:, None]; rr = ER * (1 + 0.085 * sst(0.55, 1.0, lr @ n)) + 0.30 * HK + 0.55 * HK * sst(0.0, 0.25, eg[:, 0]) + 0.60 * HK * sst(0.30, 0.75, eg[:, 0]); lc, _, _ = coat(c + lr * rr[:, None], lr); b.add('lid', c + lr * rr[:, None], lr, rim + (lc * 0.75 - rim) * sst(0.07, 0.20, eg), lf, b.rigid(len(lv), nm + q))
# ---------- нос, пасть ----------
NP = [he(0, -4.4, 47.2, 5.2, 2.9, 3.6, 'head', 1.5), he(2.9, -6.4, 47.0, 2.7, 2.8, 2.9, 'head', 1.6), he(-2.9, -6.4, 47.0, 2.7, 2.8, 2.9, 'head', 1.6), c_(H(0, -7.2, 48.6), H(0, -12.2, 48.0), 1.7 * HK, 0.9 * HK, 'head', 1.4)]
def nose(p):
    d = sdf(p, NP)
    for s in (1, -1): d = -smin(-d, dist(('c', (H(2.1 * s, -6.6, 50.6), H(5.2 * s, -5.8, 47.6), 1.05 * HK, 0.6 * HK), 0, 0), p), 0.5 * HK)
    return -smin(-d, dist(('c', (H(0, -5.5, 51.2), H(0, -12.5, 49.8), 0.35 * HK, 0.35 * HK), 0, 0), p), 0.4 * HK) + 0.035 * HK * noise(p, 2.6 / HK, 8)
v, n, f = mesh(nose, H(-9, -15, 41), H(9, 1, 53), 0.34 * HK); dk = sst(-0.2, 1.3, np.minimum(*(np.linalg.norm(v - H(2.6 * s, -6.5, 49.6), axis=1) for s in (1, -1))) / HK)[:, None]; nc = {'ryzhiy': srgb(204, 124, 108), 'ryaba': srgb(74, 50, 48), 'kotenok': srgb(238, 160, 152)}[WHO]; b.add('nose', v, n, nc * (0.35 + 0.65 * dk), f, b.rigid(len(v), 'head'))
def onskin(p, off=0.0):
    for _ in range(14): p = p - grad(sk, p, 0.3) * (sk(p) - off)[:, None]
    return p
for s in (1, -1):
    m = onskin(np.array([H(*q) for q in ((0.2 * s, -12.6, 47.6), (2.0 * s, -16.6, 46.4), (6.0 * s, -19.6, 43.2), (10.5 * s, -20.4, 37.5), (14.0 * s, -19.0, 31.0))]), 0.1); v, n, f = tube(m, np.array([0.9, 0.95, 0.85, 0.6, 0.2]) * HK * 0.75); b.add('nose', v, n, srgb(60, 34, 32) if WHO != 'kotenok' else srgb(170, 96, 92), f, b.rigid(len(v), 'head'))
    pts = [H(4.3 * s, -15.5 - 8.0 * t, 42.4 + 1.2 * np.sin(t * 2.2)) for t in np.linspace(0, 1, 7)]; v, n, f = tube(pts, np.array([1.25, 1.2, 1.1, 0.95, 0.75, 0.45, 0.08]) * HK); b.add('tooth', v, n, srgb(238, 230, 212), f, b.rigid(len(v), 'head'))
tn = [he(0, -18.0, 30, 6.0, 1.5, 12, 'jaw', 1)]; v, n, f = mesh(lambda p: sdf(p, tn) + 0.10 * HK * noise(p, 2.2 / HK, 9), H(-8, -22, 16), H(8, -14, 44), 0.6 * HK); b.add('nose', v, n, srgb(214, 116, 116), f, b.rigid(len(v), 'jaw'))
for t, d, bn in TIPS: pts = [t + d * x + V(0, 2.6 - 0.20 * x * x * 0.55, 0) for x in np.linspace(-1.2, 1.7, 7)]; v, n, f = tube(pts, np.array([0.9, 0.9, 0.8, 0.66, 0.48, 0.28, 0.05]), 7); b.add('claw', v, n, srgb(226, 208, 194), f, b.rigid(len(v), bn))
# ---------- шерсть ----------
sv = np.concatenate([p[0] for p in parts]); sn = np.concatenate([p[1] for p in parts]); off = np.cumsum([0] + [len(p[0]) for p in parts]); sf = np.concatenate([p[2] + o for p, o in zip(parts, off)])
def flen(p, n):
    x, y, z = p.T; q = hl(p); h = isH(p); tt = tail_t(p); L = 15.0 + 3.0 * sst(0.0, -0.8, n[:, 1]) + 3 * sst(50, 100, z) * sst(0.2, -0.3, n[:, 1]); lm = sst(178 * LG, 62, y); L = L + (7.0 - L) * lm; L = np.where(y < 28, 4.0 + 3.0 * sst(12, 28, y), L); L = np.where(tt >= 0, 17.0 - 3 * tt, L); LH = 5.2 + 11 * sst(6, -18, q[:, 2]) + 7.5 * sst(-8, -22, q[:, 1]) * sst(26, 4, q[:, 2]) + 3.5 * F * sst(18, 26, np.abs(q[:, 0])); LH = np.minimum(LH, 1.8 + 0.42 * np.maximum(np.linalg.norm(q - V(0, -5, 47), axis=1) - 5.0, 0)); L = L + (np.minimum(LH, L) - L) * h; L = np.minimum(L, 1.5 * HK + 0.55 * np.maximum(near(p) - ER * 1.04, 0)); return np.maximum(L * P['h'] ** (1 - 0.4 * h), 1.2)
def comb(p, n):
    x, y, z = p.T; q = hl(p); h = isH(p)[:, None]; tt = tail_t(p); lm = np.clip((125 * LG - y) / 40, 0, 1)[:, None] * (tt < 0)[:, None]; o = np.stack([np.sign(x) * 0.08, -0.50 * sst(0.95, 0.2, np.abs(n[:, 1])), -np.ones(len(p))], 1); o = o * (1 - lm) + V(0, -1, -0.18) * lm; low = sst(24, 14, y)[:, None]; o = o * (1 - low) + V(0, -0.35, 1.0) * low
    i = np.clip((np.maximum(tt, 0) * NT).astype(int), 0, NT - 1); o = np.where((tt >= 0)[:, None], unit(TP[i + 1] - TP[i]), o); hd = unit((q - V(0, -4.5, 50)) * V(0.95, 0.85, 1.0)) + V(0, 0, -0.30); o = o * (1 - h) + hd * h
    for s in 'LR': r = p - EYE[s][0]; k = sst(ER * 2.0, ER * 1.1, np.linalg.norm(r, axis=1))[:, None]; o = o + unit(r) * k * 0.8
    o = unit(o) + np.stack([noise(p, 0.05, 21 + i) + 0.6 * noise(p, 0.16, 31 + i) for i in range(3)], 1) * (0.11 + 0.10 * (WHO == 'kotenok')); o = o - n * (o * n).sum(1, keepdims=True); return unit(o)
L0 = flen(sv, sn); q = hl(sv); dn = np.clip(15.0 / L0, 0.9, 6.0) * (near(sv) > ER * 1.045) * (np.linalg.norm((q - V(0, -5.6, 47.5)) / V(1.5, 1.05, 1.0), axis=1) > 3.9) * ~((np.abs(q[:, 0]) < 0.8) & (q[:, 2] > 44) & (q[:, 1] < -6)) * ~((sv[:, 1] < 3.5) & (sn[:, 1] < -0.6))
p, n = b.scatter(sv, sn, sf, dn, NH); L = flen(p, n) * np.exp(R.normal(0, 0.13, NH)); L = np.where(R.random(NH) < 0.05, L * 1.3, L); d = comb(p, n); d = unit(d + np.cross(n, d) * R.normal(0, 0.15, NH)[:, None]); fl_ = 1 + 0.55 * (WHO == 'kotenok'); lie = sst(4, 14, L); e0 = np.radians((R.normal(24, 6, NH) + 14 * lie) * fl_); e1 = np.radians(R.normal(7, 6, NH) * fl_); bend = b.clump(p, n, d, L, 13, 0.52, 0.22) * np.clip(L / 14, 0.1, 1)[:, None]
top, und, tk = coat(p, n); br = np.exp(R.normal(0, 0.085, NH))[:, None]; tipd = R.random(NH) < tk; hue = 1 + R.normal(0, 0.03, NH)[:, None] * V(1, 0, -1)
def col(t): a = mixc(und, top, np.full(NH, sst(0.20, 0.55, t))); a = np.where(tipd[:, None], a * (1 - 0.35 * sst(0.7, 1.0, t)), a); a = a * (1 + 0.10 * sst(0.55, 1.0, t)) if WHO == 'ryzhiy' else a; return a * br * hue
b.strands(p, n, d, L, e0, e1, R.uniform(0.085, 0.140, NH) * np.clip(L / 14, 0.55, 1.0) * (0.80 if WHO == 'kotenok' else 1), col, b.weights(p, ALL), bend)
for q in 'LR':      # уши: снаружи короткая шерсть, внутри — длинные светлые пучки от переднего края
    vv, v2, nn, fa, uv, U = earS[q]; ec = coat(np.repeat(H(0, 22, -8)[None], 1, 0), V(0, 1, 0)[None])[0][0] if WHO != 'ryaba' else srgb(27, 23, 22); ed = np.maximum(np.abs(uv[:, 1]), uv[:, 0])
    p, n = b.scatter(v2, -nn, fa, np.ones(len(vv)), 7000); d = U - n * (n @ U)[:, None]; d = unit(d + R.normal(0, 0.18, p.shape)); c1 = np.repeat(ec[None], len(p), 0) * np.exp(R.normal(0, 0.09, len(p)))[:, None]; b.strands(p, n, d, 3.6 * HK * np.exp(R.normal(0, 0.2, len(p))), 0.45, 0.10, 0.075, lambda t: c1, b.rigid(len(p), 'ear' + q))
    lt = {'ryzhiy': srgb(246, 222, 190), 'ryaba': srgb(214, 208, 202), 'kotenok': srgb(252, 250, 246)}[WHO]; p, n = b.scatter(vv, nn, fa, 0.10 + ed ** 5 * 1.2, 1500); d = U - n * (n @ U)[:, None]; d = unit(d + R.normal(0, 0.25, p.shape)); b.strands(p, n, d, 3.0 * HK, 0.6, 0.25, 0.05, lambda t: np.repeat(lt[None], len(p), 0), b.rigid(len(p), 'ear' + q))
    s = 1 if q == 'L' else -1; p, n = b.scatter(vv, nn, fa, np.exp(-((uv[:, 0] - 0.16) / 0.13) ** 2) * sst(0.15, 0.9, -uv[:, 1] * s) + 0.3 * np.exp(-((uv[:, 0] - 0.08) / 0.07) ** 2) + 1e-6, 460); d = unit(U * 0.55 + V(0.75 * s, 0.1, 0.35) + R.normal(0, 0.20, p.shape)); b.strands(p, n, unit(d - n * (d * n).sum(1, keepdims=True) * 0.6), R.uniform(9, 21, len(p)) * HK, 0.75, 0.25, 0.055, lambda t: np.repeat(lt[None], len(p), 0), b.rigid(len(p), 'ear' + q))
for q in 'LR':      # веки
    c, en, ax, up = EYE[q]
    for nm, sg, OP in (('lidu', 1, OPU), ('lidd', -1, OPD)):
        u = unit(R.normal(size=(2600, 3))); u = u * 1.0; k = u @ up * sg; u = np.where((k < 0)[:, None], u - 2 * (u @ up)[:, None] * up, u); u = u[u @ up * sg > 0.11]; N = len(u); r = rot(u, ax, -OP * sg); d = rot(up[None] * sg - u * (u @ up)[:, None] * sg, ax, -OP * sg); rr = ER * (1 + 0.085 * sst(0.55, 1.0, r @ en)) + 0.8 * HK; pp = c + r * rr[:, None]; cc, _, _ = coat(pp, r); cc = cc * np.exp(R.normal(0, 0.09, N))[:, None]; b.strands(pp, r, unit(d + R.normal(0, 0.12, d.shape)), R.uniform(1.8, 3.0, N) * HK, 0.40, 0.08, 0.07, lambda t: cc, b.rigid(N, nm + q))
# ---------- усы и брови ----------
for q, s in (('L', 1), ('R', -1)):
    pp, dd, ll = [], [], []
    for r_ in range(4):
        for k in range(6 - (r_ == 0) * 2): pp.append(H((8.5 + 1.4 * k) * s, -9.5 - 3.0 * r_, 45.0 - 2.5 * k)); dd.append(unit(V(s * (0.85 + 0.05 * k), 0.26 - 0.17 * r_, 0.38 - 0.24 * k))); ll.append((26 + 9.5 * k - 3 * abs(r_ - 1)) * HK * (0.8 if WHO == 'kotenok' else 1))
    pp = onskin(np.array(pp), -0.2); N = len(pp); dd = unit(np.array(dd) + R.normal(0, 0.05, (N, 3))); wc = np.repeat(srgb(246, 244, 240)[None], N, 0); b.whiskers(pp, dd, np.array(ll) * np.exp(R.normal(0, 0.12, N)), 0.13, wc, b.rigid(N, 'whisk' + q), V(0, -0.30, -0.35)); m = 6; pb = onskin(np.array([H((13 + 1.6 * i) * s, 14.5 - 0.4 * i, 24 - 0.8 * i) for i in range(m)]), 0.0); b.whiskers(pb, unit(np.repeat(V(0.35 * s, 0.85, 0.30)[None], m, 0) + R.normal(0, 0.10, (m, 3))), R.uniform(16, 34, m) * HK, 0.10, np.repeat(srgb(244, 242, 238)[None], m, 0), b.rigid(m, 'head'), V(0.1 * s, 0.1, -0.5))
b.save(OUT + '/' + WHO + '.glb', P['sc'])
