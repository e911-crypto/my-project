# Обстановка вольера Свинёнка: подстилка из стружки (каждая — изогнутая лента), корм, половинка яйца, мисочка с водой, колесо, домик. python3 ham_cage.py <папка>
# Оси и начало — как у hamster.gd: пол вольера y = 0 (Y0 = 1,09 м прибавляется в игре), мм → м. Места предметов совпадают с препятствиями в hamster.gd. Размеры — ОЦЕНКА.
import sys, numpy as np; sys.path.insert(0, '/tmp/claude-0/s/858335381994/scratchpad/ph'); import glbw
from skimage.measure import marching_cubes
OUT = sys.argv[1]; R = np.random.default_rng(5); unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9); sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); srgb = lambda *c: np.array(c, float) / 255
FL = 7.0; HOUSE = (-110, -155, 110, -15); WHEEL = (-315, -112, -125, -12); BOWL = (-200, 100); EGG = (140, 70)
def noise(p, f, seed):
    r = np.random.default_rng(seed); o = 0
    for _ in range(8): k = r.normal(0, f, p.shape[-1]); o = o + np.sin(p @ k + r.random() * 6.283)
    return o / 8 ** 0.5
G = {}
def add(m, v, n, c, f):
    e = G.setdefault(m, [[], [], [], [], 0]); c = np.broadcast_to(c, v.shape); e[0].append(v); e[1].append(unit(n)); e[2].append(c); e[3].append(np.asarray(f) + e[4]); e[4] += len(v)
def grid(nu, nv): i, k = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); a = (i * nv + k).reshape(-1); return np.concatenate([np.stack([a, a + 1, a + nv], 1), np.stack([a + 1, a + nv + 1, a + nv], 1)])
def orient(v, n, f): q = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return f if (q * n[f[:, 0]]).sum() > 0 else f[:, ::-1]
def lathe(pr, nv=72):      # профиль (r, y) → тело вращения
    pr = np.array(pr, float); h = np.linspace(0, 2 * np.pi, nv); v = np.stack([pr[:, :1] * np.cos(h), np.repeat(pr[:, 1:], nv, 1), pr[:, :1] * np.sin(h)], -1); t = np.gradient(pr, axis=0); n = np.stack([t[:, 1:] * np.cos(h), np.repeat(-t[:, :1], nv, 1), t[:, 1:] * np.sin(h)], -1); v, n = v.reshape(-1, 3), unit(n.reshape(-1, 3)); return v, n, orient(v, n, grid(len(pr), nv))
# опилки: неровная подложка
x = np.linspace(-306, 306, 250); z = np.linspace(-166, 166, 140); X, Z = np.meshgrid(x, z, indexing='ij'); q = np.stack([X, Z], -1).reshape(-1, 2); hgt = lambda q: FL - 3.4 + 1.3 * noise(q, 0.035, 1) + 0.7 * noise(q, 0.14, 2) + 0.35 * noise(q, 0.6, 3) + 5.0 * np.exp(-(np.minimum(306 - np.abs(q[:, 0]), 166 - np.abs(q[:, 1])) / 14.0))
y = hgt(q); v = np.stack([q[:, 0], y, q[:, 1]], 1); gx = (hgt(q + [0.8, 0]) - hgt(q - [0.8, 0])) / 1.6; gz = (hgt(q + [0, 0.8]) - hgt(q - [0, 0.8])) / 1.6; n = np.stack([-gx, np.ones(len(q)), -gz], 1); k = np.clip(0.80 + 0.13 * noise(q, 0.9, 4) + 0.10 * noise(q, 0.2, 6), 0.45, 1.1)[:, None]; add('dust', v, n, srgb(196, 158, 108) * k, orient(v, unit(n), grid(250, 140)))
# стружка
NS = 4200; nl, nw = 11, 4; t = np.linspace(0, 1, nl); s = np.linspace(-1, 1, nw); T, W = np.meshgrid(t, s, indexing='ij'); gf = grid(nl, nw)
for i in range(NS):
    while True:
        px, pz = R.uniform(-300, 300), R.uniform(-160, 160); inh = HOUSE[0] < px < HOUSE[2] and HOUSE[1] < pz < HOUSE[3]
        if np.hypot(px - BOWL[0], pz - BOWL[1]) < 36 or np.hypot(px - EGG[0], pz - EGG[1]) < 20 or (WHEEL[0] < px < WHEEL[2] and WHEEL[1] < pz < WHEEL[3] and R.random() < 0.8): continue
        if np.hypot((px - 85) / 60, (pz - 70) / 60) < 1 and R.random() < 0.55: continue
        break
    L = R.uniform(7, 21); w = R.uniform(1.4, 4.2); a = R.choice([R.uniform(0.15, 1.0), R.uniform(1.0, 5.4)], p=[0.62, 0.38]); tw = R.normal(0, 0.35); ph = a * (T - 0.5); rad = L / a; wd = w * 0.5 * W * (1 - 0.55 * np.abs(2 * T - 1) ** R.uniform(2, 7)) * (1 + 0.10 * np.sin(T * R.uniform(8, 22) + R.random() * 6))
    p = np.stack([np.sin(ph) * rad, (1 - np.cos(ph)) * rad * R.choice([1, -1], p=[0.7, 0.3]), wd], -1); th = tw * (T - 0.5); p = np.stack([p[..., 0], p[..., 1] * np.cos(th) - p[..., 2] * np.sin(th), p[..., 1] * np.sin(th) + p[..., 2] * np.cos(th)], -1).reshape(-1, 3)
    ya, pt, rl = R.uniform(0, 6.283), R.normal(0, 0.20), R.normal(0, 0.28); M = np.array([[np.cos(ya), 0, np.sin(ya)], [0, 1, 0], [-np.sin(ya), 0, np.cos(ya)]]) @ np.array([[np.cos(pt), -np.sin(pt), 0], [np.sin(pt), np.cos(pt), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, np.cos(rl), -np.sin(rl)], [0, np.sin(rl), np.cos(rl)]]); p = p @ M.T; lift = R.uniform(-1.6, 1.9); p = p + [px, 0, pz]; g0 = hgt(np.array([[px, pz]]))[0]; p[:, 1] += g0 + lift - min(p[:, 1].min() * 0.75, 0); P2 = p.reshape(nl, nw, 3); n = unit(np.cross(np.gradient(P2, axis=1), np.gradient(P2, axis=0))); n = n * (1 if n[..., 1].mean() > 0 else -1)
    base = srgb(*[(231, 199, 150), (219, 182, 128), (240, 214, 172), (205, 164, 110)][R.integers(4)]) * R.uniform(0.88, 1.05); gr = 1 + 0.10 * np.sin(W * R.uniform(2, 6) + R.random() * 6) + R.normal(0, 0.025, (1, nw)); c = np.clip(base * gr[..., None] * (1 - 0.10 * (np.abs(W) > 0.9))[..., None], 0, 1); f = gf; qn = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); f = f if (qn * n.reshape(-1, 3)[f[:, 0]]).sum() > 0 else f[:, ::-1]; add('shaving', p, n.reshape(-1, 3), c.reshape(-1, 3), f)
# корм
src = open('/tmp/claude-0/s/858335381994/scratchpad/ph/hamster.py').read(); i = src.index('def seed_mesh'); env = {'np': np, 'unit': unit, 'sst': sst, 'srgb': srgb}; exec(src[i:src.index('v, n, c, f = seed_mesh()')], env); seed_mesh = env['seed_mesh']
def blob(r, nu=16, nv=22, dent=0.0, tip=0.0):
    u, h = np.meshgrid(np.linspace(0, np.pi, nu), np.linspace(0, 2 * np.pi, nv), indexing='ij'); d = np.stack([np.sin(u) * np.cos(h), np.cos(u), np.sin(u) * np.sin(h)], -1).reshape(-1, 3); v = d * r * (1 - tip * np.clip(d[:, 2:], 0, 1) ** 2 * [1, 1, 0]); v[:, 1] -= dent * r[1] * np.exp(-((d[:, 0] / 0.35) ** 2)) * (d[:, 1] > 0) * np.exp(-((d[:, 2] - 0.2) / 0.6) ** 2); P2 = v.reshape(nu, nv, 3); n = unit(v / (r * r)); return v, n, orient(v, n, grid(nu, nv))
def rnd(): a, b, g = R.uniform(0, 6.283), R.normal(0, 0.25), R.normal(0, 0.35); ca, sa, cb, sb, cg, sg = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(g), np.sin(g); return np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]) @ np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]]) @ np.array([[cg, -sg, 0], [sg, cg, 0], [0, 0, 1]])
for i in range(74):
    kind = R.choice(['seed', 'wheat', 'pea', 'corn', 'pellet', 'oat'], p=[0.24, 0.24, 0.10, 0.10, 0.12, 0.20]); a = R.uniform(0, 6.283); rr = R.uniform(26, 62) if R.random() < 0.8 else R.uniform(60, 95); px, pz = EGG[0] + 6 + np.cos(a) * rr * 1.05, EGG[1] + np.sin(a) * rr * 0.95
    if abs(px) > 296 or abs(pz) > 156 or pz < 0: continue
    if kind == 'seed': v, n, c, f = seed_mesh(R.uniform(9, 11.5), R.uniform(4.4, 5.6), 2.9)
    elif kind == 'pellet':
        L = R.uniform(7, 13); v, n, f = lathe([(0, 0), (2.0, 0), (2.3, 0.3), (2.35, L * 0.5), (2.3, L - 0.3), (2.0, L), (0, L)], 24); v = v[:, [0, 2, 1]] - [0, 0, L / 2]; n = n[:, [0, 2, 1]]; f = orient(v, n, f); v = v + n * (0.16 * noise(v, 1.6, 40 + i))[:, None]; c = srgb(150, 122, 78) * np.clip(1 + 0.16 * noise(v, 2.2, 60 + i), 0.6, 1.3)[:, None]
    else:
        r, cc, dn, tp = {'wheat': ((1.55, 1.5, 3.3), (196, 146, 86), 0.35, 0.2), 'oat': ((1.4, 1.25, 4.8), (222, 196, 142), 0.2, 0.6), 'pea': ((3.0, 2.9, 3.0), (142, 156, 78), 0.0, 0.0), 'corn': ((3.7, 2.2, 4.4), (236, 170, 48), 0.25, 0.55)}[kind]; v, n, f = blob(np.array(r) * R.uniform(0.9, 1.1), dent=dn, tip=tp); c = srgb(*cc) * np.clip(1 + 0.07 * noise(v, 0.9, 80 + i) - (0.18 * (v[:, 2] < -r[2] * 0.7) if kind == 'corn' else 0), 0.6, 1.2)[:, None]
    M = rnd(); v = v @ M.T; n = n @ M.T; v = v + [px, hgt(np.array([[px, pz]]))[0] + 1.2 - v[:, 1].min(), pz]; add('food', v, n, np.clip(c, 0, 1), f)
# половинка варёного яйца, надгрызена с края
def mesh(fn, lo, hi, h):
    ax = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]; g = np.stack(np.meshgrid(*ax, indexing='ij'), -1); v, f, _, _ = marching_cubes(fn(g), 0.0, spacing=(h, h, h)); v = v + np.array(lo); e = h * 0.4; n = unit(np.stack([fn(v + e * (np.arange(3) == i)) - fn(v - e * (np.arange(3) == i)) for i in range(3)], -1)); return v, n, orient(v, n, f)
smax = lambda a, b, k: (lambda h: np.maximum(a, b) + h * h * k * 0.25)(np.maximum(k - np.abs(a - b), 0) / k)
bites = [(R.uniform(-1, 1), R.uniform(2.2, 3.2)) for _ in range(13)]
def egg(p):
    q = p * [1, 1, 1]; w = 20.5 * (1 - 0.10 * q[..., 2] / 27); d = (np.sqrt((q[..., 0] / w) ** 2 + (q[..., 1] / w) ** 2 + (q[..., 2] / 27.5) ** 2) - 1) * 18; d = smax(d, q[..., 1] - 0.25 * np.sin(q[..., 0] * 0.35), 1.2)
    for a, r in bites: b = np.array([-np.cos(a * 0.9) * 19.5, 0.5, np.sin(a * 0.9) * 22]); d = smax(d, r - np.linalg.norm(p - b, axis=-1), 0.5)
    return d
v, n, f = mesh(egg, (-23, -23, -30), (23, 3, 30), 0.9); v = v + n * (0.05 * noise(v, 0.8, 31))[:, None]; add('egg', v + [EGG[0], FL + 17.6, EGG[1]], n, srgb(244, 240, 230) * np.clip(1 + 0.012 * noise(v, 0.4, 32), 0.9, 1.02)[:, None], f)
yk = lambda p: (np.sqrt((p[..., 0] / 12.6) ** 2 + ((p[..., 1] + 1.0) / 3.2) ** 2 + ((p[..., 2] + 3) / 13.2) ** 2) - 1) * 3.0; v, n, f = mesh(yk, (-15, -5, -18), (15, 4, 13), 0.7); cr = noise(v, 1.3, 33) * 0.16 + noise(v, 3.2, 34) * 0.12; v = v + n * cr[:, None]; e = 0.5; add('yolk', v + [EGG[0], FL + 18.0, EGG[1]], n + 0.25 * np.stack([noise(v, 2.6, 35 + i) for i in range(3)], 1), np.clip(srgb(242, 184, 66) * (1 + 0.5 * cr)[:, None], 0, 1), f)
for i in range(38): r = R.uniform(0.4, 1.3); v, n, f = blob(np.array([r, r * 0.8, r * 1.1]), 7, 9); a = R.uniform(0, 6.283); d = R.uniform(18, 34); px, pz = EGG[0] - abs(np.cos(a)) * d, EGG[1] + np.sin(a) * d; add('yolk', v + [px, hgt(np.array([[px, pz]]))[0] + 1.6, pz], n, srgb(240, 188, 80) if R.random() < 0.6 else srgb(242, 238, 228), f)
# мисочка с водой: глазурь, тёмный ободок
pr = [(0, 1.0), (21, 1.0), (24.5, 1.4), (27, 4), (29.5, 9), (31.2, 14.6), (31.8, 16.0), (31.2, 16.9), (29.8, 16.6), (28.6, 14.8), (27, 9), (24, 4.6), (19, 3.2), (0, 3.0)]; pr = np.array(pr); tt = np.linspace(0, len(pr) - 1, 60); pr = np.stack([np.interp(tt, np.arange(len(pr)), pr[:, i]) for i in range(2)], 1); pr = np.stack([np.convolve(np.pad(pr[:, i], 2, 'edge'), [0.1, 0.2, 0.4, 0.2, 0.1], 'valid') for i in range(2)], 1); v, n, f = lathe(pr, 96); c = srgb(226, 222, 212) + (srgb(74, 92, 120) - srgb(226, 222, 212)) * np.exp(-((v[:, 1:2] - 15.6) / 1.1) ** 2); add('glaze', v + [BOWL[0], FL - 2.5, BOWL[1]], n, c, f)
v, n, f = lathe([(0, 0), (14, 0), (27.0, 0), (28.0, 0.25), (28.5, 0.7)], 96); add('water', v + [BOWL[0], FL + 8.6, BOWL[1]], n * np.sign(n[:, 1:2] + 1e-9), srgb(255, 255, 255), f)
# домик из чёрного пористого материала: скруглённые кромки, арка
def box(p, c, h, r): q = np.abs(p - np.array(c)) - np.array(h) + r; return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def house(p):
    d = box(p, (0, 52, -85), (110, 57, 70), 7); d = smax(d, -box(p, (0, 44, -85), (98, 53, 58), 6), 2); ar = np.maximum(np.hypot(p[..., 0], np.maximum(p[..., 1] - 46, 0)) - 34, -100); ar = np.maximum(ar, np.where(p[..., 2] > -50, -9, 50) * 1.0); return smax(d, -ar, 3) + 0.55 * noise(p, 0.16, 50) + 0.3 * noise(p, 0.45, 51)
v, n, f = mesh(house, (-116, -2, -160), (116, 114, -10), 2.2); add('foam', v, n, srgb(255, 255, 255), f)
M_ = {m: np.concatenate(e[0]) * 1e-3 for m, e in G.items()}
pr = lambda ms: [(m, M_[m], np.concatenate(G[m][1]), None, np.c_[np.round(np.clip(np.concatenate(G[m][2]), 0, 1) * 255), np.full(len(M_[m]), 255)].astype('u1'), np.concatenate(G[m][3])) for m in ms]
glbw.write(OUT + '/cage.glb', {'bed': pr(['dust', 'shaving']), 'food': pr(['food', 'egg', 'yolk']), 'bowl': pr(['glaze', 'water']), 'house': pr(['foam'])})
# колесо: обод с рёбрами, спинка со спицами, ось и подставка
G.clear(); nv = 288; h = np.linspace(0, 2 * np.pi, nv); prf = [(88.6, -31), (92, -32), (94.2, -30), (94.6, 0), (94.2, 30), (92.5, 32), (90.6, 31), (90.2, 28)]
def ring(prf, rib, col):
    P2 = np.array(prf, float); r = np.repeat(P2[:, :1], nv, 1); zz = np.repeat(P2[:, 1:], nv, 1); v = np.stack([r * np.cos(h), r * np.sin(h), zz], -1); n = unit(np.cross(np.gradient(v, axis=1), np.gradient(v, axis=0))); return v.reshape(-1, 3), n.reshape(-1, 3)
v, n = ring(prf, 0, 0); out = np.stack([np.cos(np.tile(h, len(prf))), np.sin(np.tile(h, len(prf))), np.zeros(len(v))], 1); n = n * np.sign((n * out).sum(1).reshape(len(prf), nv).mean(1).repeat(nv))[:, None]; add('plastic', v, n, srgb(255, 255, 255), orient(v, n, grid(len(prf), nv)))
hh = np.linspace(0, 2 * np.pi, 1153); zz = np.linspace(-31, 30, 5); rr = 90.6 - 2.1 * np.maximum(np.cos(hh * 48), 0) ** 3; dr = np.gradient(rr, hh); v = np.stack([np.repeat((rr * np.cos(hh))[None], 5, 0), np.repeat((rr * np.sin(hh))[None], 5, 0), np.repeat(zz[:, None], len(hh), 1)], -1); n = -np.stack([rr * np.cos(hh) + dr * np.sin(hh), rr * np.sin(hh) - dr * np.cos(hh), 0 * hh], -1); n = np.repeat(unit(n)[None], 5, 0); add('plastic', v.reshape(-1, 3), n.reshape(-1, 3), srgb(255, 255, 255), orient(v.reshape(-1, 3), n.reshape(-1, 3), grid(5, len(hh))))
def back(p):
    r = np.hypot(p[..., 0], p[..., 1]); a = np.arctan2(p[..., 1], p[..., 0]); d = np.maximum(r - 92, 14 - r) * 0 + (r - 92); d = np.maximum(d, np.abs(p[..., 2] + 32) - 1.5); k = 6; th = (a + np.pi / k) % (2 * np.pi / k) - np.pi / k; ho = np.hypot(r - 52, th * 52) - 17.5; return np.maximum(d, -ho)
v, n, f = mesh(back, (-94, -94, -35), (94, 94, -29), 0.95); add('plastic', v, n, srgb(255, 255, 255), f); v, n, f = lathe([(0, 0), (11, 0), (12, 1), (12, 9), (10, 10.5), (0, 11)], 40); v = v[:, [0, 2, 1]] + [0, 0, -33]; n = n[:, [0, 2, 1]]; add('plastic', v, n, srgb(255, 255, 255), orient(v, n, f)); W1 = dict(G); M_ = {m: np.concatenate(e[0]) * 1e-3 for m, e in G.items()}; w1 = pr(['plastic'])
G.clear(); st = lambda p: np.minimum(np.minimum(box(p, (0, 50, 0), (6, 56, 12), 4), box(p, (0, 4, 4), (34, 4, 30), 3.5)), np.hypot(np.hypot(p[..., 0], p[..., 1] - 98), 0) - 10 + np.maximum(np.abs(p[..., 2] - 8) - 14, 0) * 9); v, n, f = mesh(st, (-38, -2, -30), (38, 112, 38), 1.6); add('plastic', v, n, srgb(230, 220, 235), f); M_ = {m: np.concatenate(e[0]) * 1e-3 for m, e in G.items()}; w2 = pr(['plastic']); glbw.write(OUT + '/wheel.glb', {'wheel': w1, 'stand': w2}); import os; print({f: round(os.path.getsize(OUT + '/' + f) / 1e6, 2) for f in ('cage.glb', 'wheel.glb')})
