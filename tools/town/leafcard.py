# leafcard.py <скан> <выход> <масштаб> <части по уровням> <ветви> <ствол> — листья скана → изогнутые карточки по их собственной форме (контур листа — альфа снимка); ветви и ствол упрощены
import bpy, numpy as np, sys, os, time
sys.path.insert(0, os.environ['S'] + '/ph'); from tree import *; import glbw
src = open(os.environ['S'] + '/ph/treelod.py').read(); exec(src[src.index('def dec('):src.index('def sub(')])
n, out, scl = sys.argv[1], sys.argv[2], float(sys.argv[3]); LV = eval(sys.argv[4]); P = load(n); rng = np.random.default_rng(7); t0 = time.time()
L = [p for p in P if 'leaves' in p['mat']][0]; allv = L['v']; lo, hi = allv.min(0), allv.max(0); cen = (lo + hi) / 2; cen[1] = lo[1] + (hi[1] - lo[1]) * .42; ext = (hi - lo) / 2; H = hi[1]
from scipy.spatial import cKDTree
g = np.random.default_rng(1).choice(len(allv), 60000); T = cKDTree(allv[g]); rad = ext.mean() * .22; base = np.percentile(T.query_ball_point(allv[g[:3000]], rad, return_length=True), 92)
# лист: оси острова на развёртке, квадратичная посадка поверхности pos(s, t) по его вершинам
w = weld(L); c = comps(w[L['f']], w.max() + 1)[w]; _, c = np.unique(c, return_inverse=True); nc = c.max() + 1; cnt = np.bincount(c, minlength=nc).astype(float)
mean = lambda a: np.stack([np.bincount(c, a[:, i], nc) for i in range(a.shape[1])], 1) / cnt[:, None]
uv = L['uv'].astype(float); um = mean(uv); d = uv - um[c]; C = mean(np.column_stack([d[:, 0] ** 2, d[:, 0] * d[:, 1], d[:, 1] ** 2])); an = .5 * np.arctan2(2 * C[:, 1], C[:, 0] - C[:, 2]); ax = np.stack([np.cos(an), np.sin(an)], 1); ay = np.stack([-ax[:, 1], ax[:, 0]], 1)
s = (d * ax[c]).sum(1); t = (d * ay[c]).sum(1); mn = lambda a: np.minimum.reduceat(a[o], ix); mx = lambda a: np.maximum.reduceat(a[o], ix); o = np.argsort(c, kind='stable'); ix = np.r_[0, np.cumsum(cnt.astype(int))[:-1]]; s0, s1, q0, q1 = mn(s), mx(s), mn(t), mx(t)
S1 = (2 * (s - s0[c]) / np.maximum(s1 - s0, 1e-9)[c] - 1); T1 = (2 * (t - q0[c]) / np.maximum(q1 - q0, 1e-9)[c] - 1); F = np.stack([np.ones(len(s)), S1, T1, S1 * S1, S1 * T1, T1 * T1], 1); A = np.stack([np.bincount(c, F[:, i] * F[:, j], nc) for i in range(6) for j in range(6)], 1).reshape(nc, 6, 6) + np.eye(6) * 1e-3; B = np.stack([np.bincount(c, F[:, i] * L['v'][:, j], nc) for i in range(6) for j in range(3)], 1).reshape(nc, 6, 3); K = np.linalg.solve(A, B)
er = np.linalg.norm((F[:, :, None] * K[c]).sum(1) - L['v'], axis=1); print('листьев', nc, 'ошибка посадки, мм: медиана', round(np.median(er) * 1e3, 2), '95 %', round(np.percentile(er, 95) * 1e3, 2), 'длина листа, мм', np.percentile(np.linalg.norm(K[:, 1] * 2, axis=1), [5, 50, 95]).round(3) * 1000, flush=True)
def cards(k, grow, rows):
    G = np.array([[a, b] for a in np.linspace(-1.03, 1.03, rows) for b in (-1.05, 1.05)]); Q = np.stack([np.ones(len(G)), G[:, 0], G[:, 1], G[:, 0] ** 2, G[:, 0] * G[:, 1], G[:, 1] ** 2], 1); v = np.einsum('ij,kjm->kim', Q, K[k]); ce = v.mean(1, keepdims=True); v = ce + (v - ce) * grow
    a = (G[None, :, 0] + 1) / 2 * (s1 - s0)[k, None] + s0[k, None]; b = (G[None, :, 1] + 1) / 2 * (q1 - q0)[k, None] + q0[k, None]; u = um[k, None] + a[..., None] * ax[k, None] + b[..., None] * ay[k, None]
    ds = np.einsum('ij,kjm->kim', np.stack([0 * G[:, 0], 0 * G[:, 0] + 1, 0 * G[:, 0], 2 * G[:, 0], G[:, 1], 0 * G[:, 0]], 1), K[k]); dt = np.einsum('ij,kjm->kim', np.stack([0 * G[:, 0], 0 * G[:, 0], 0 * G[:, 0] + 1, 0 * G[:, 0], G[:, 0], 2 * G[:, 1]], 1), K[k]); nn = np.cross(ds, dt); nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-12); m = len(G)
    fl = np.array([[2 * r + x for x in tr] for r in range(rows - 1) for tr in ((0, 2, 1), (1, 2, 3))]); f = (np.arange(len(k))[:, None, None] * m + fl[None]).reshape(-1, 3); return v.reshape(-1, 3), nn.reshape(-1, 3), u.reshape(-1, 2), f, np.repeat(rng.random(len(k)), m)
out_m = {}; perm = rng.permutation(nc)
for lod, (keep, grow, rows, tb, tt, *dup) in enumerate(LV):
    pr = []; k = np.sort(perm[:int(nc * keep)]); q = list(cards(k, grow, rows))
    if dup:      # вторые листья того же побега: рядом, повёрнуты, — крона плотнее, без просветов
        k2 = rng.choice(k, int(len(k) * dup[0])); r2 = cards(k2, grow, rows); m = len(r2[0]) // len(k2); v = r2[0].reshape(-1, m, 3); ce = v.mean(1, keepdims=True); an2 = rng.uniform(-1.2, 1.2, len(k2)); cs, sn = np.cos(an2)[:, None], np.sin(an2)[:, None]; tl = rng.uniform(-.5, .5, len(k2))[:, None]
        w_ = v - ce; w_ = np.stack([w_[..., 0] * cs + w_[..., 2] * sn, w_[..., 1] + w_[..., 0] * tl, w_[..., 2] * cs - w_[..., 0] * sn], 2); n2 = r2[1].reshape(-1, m, 3); n2 = np.stack([n2[..., 0] * cs + n2[..., 2] * sn, n2[..., 1], n2[..., 2] * cs - n2[..., 0] * sn], 2)
        ofs = rng.normal(0, 1, (len(k2), 1, 3)) * np.array([1, .6, 1]) * np.median(np.linalg.norm(K[:, 1] * 2, axis=1)) * 1.6; r2 = [(ce + w_ + ofs).reshape(-1, 3), n2.reshape(-1, 3), r2[2], r2[3] + len(q[0]), r2[4]]; q = [np.concatenate([a_, b_]) for a_, b_ in zip(q, r2)]
    parts = [('leaf', *q)]
    for p in P:
        if 'leaves' in p['mat']: continue
        br = 'branches' in p['mat']; tgt = tb if br else tt; v, nn, u, f = p['v'], p['n'], p['uv'], p['f']
        if br and keep < 1:
            w2 = weld(p); c2 = comps(w2[f], w2.max() + 1)[w2]; sz = np.bincount(c2); big = sz >= np.percentile(sz[sz > 0], 100 * (1 - min(1, keep * 1.3))); mk = big[c2[f[:, 0]]]; f = f[mk]; uq, inv = np.unique(f, return_inverse=True); v, nn, u, f = v[uq], nn[uq], u[uq], inv.reshape(-1, 3)
        v, nn, u, f = dec(v, nn, u, f, min(1.0, tgt / len(f))); parts.append(('branch' if br else 'trunk', v, nn, u, f, None))
    for mt, v, nn, u, f, rnd in parts:
        nn = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-6); dens = T.query_ball_point(v, rad, return_length=True) / base; d_ = (v - cen) / ext; r = np.linalg.norm(d_, axis=1); ao = np.clip(1.15 - .75 * np.clip(dens, 0, 1) * np.clip(1.25 - r, 0, 1) - .25 * np.clip(-d_[:, 1], 0, 1), .28, 1); leaf = mt == 'leaf'
        if leaf: oo = d_ / np.maximum(r, 1e-3)[:, None]; oo[:, 1] += .25; nn = nn * np.sign((nn * oo).sum(1, keepdims=True) + 1e-9) * .6 + oo * .6; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        else: cc = comps(f, len(v)); rnd = rng.random(cc.max() + 1)[cc]
        sway = np.clip(v[:, 1] / H, 0, 1) ** 1.6 * (.35 + .65 * np.clip(r, 0, 1) if mt != 'trunk' else 1.0); pr.append((mt, v * scl, nn, u, (np.column_stack([rnd, sway, ao, np.ones(len(v))]) * 255).round(), f)); print(lod, mt, len(f), 'тр', flush=True)
    out_m[f'lod{lod}'] = pr
glbw.write(f'{O}{out}.glb', out_m); print(out, os.path.getsize(f'{O}{out}.glb') // 1024, 'КБ', round(time.time() - t0), 'с; высота', round(H * scl, 2))
