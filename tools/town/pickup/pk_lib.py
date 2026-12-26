"""Общие приёмы кузовов пикапов: кривые, контуры проекций, зеркало, поля расстояний, торцы."""
import numpy as np, body_lib as BL
from body_lib import *
from imp_lib import *
from imp_lib import smax, step, st as st_
from mesh_lib import Kit, unit, bend, bend_loop
_n = BL.nrm; BL.nrm = lambda fm, s, t, e=.0025: fm.n(s, t) if hasattr(fm, "n") else _n(fm, s, t, e); nrm = BL.nrm
K = Kit(); K.N = NODES
def nd(n): node(n); K.node(n)
def crv(P, d=.012): P = np.asarray(P, float); return dens(P, d, False)
def smooth(P, k=6, d=.010):
    P = crv(P, d); w = np.hanning(2 * k + 3)[1:-1]; w /= w.sum(); Q = np.concatenate([2 * P[0] - P[k:0:-1], P, 2 * P[-1] - P[-2:-k - 2:-1]]); o = np.stack([np.convolve(Q[:, i], w, "valid") for i in range(P.shape[1])], 1); o[0], o[-1] = P[0], P[-1]; return o
def ccw(q): return q if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) > 0 else q[::-1]
def cl(q, d=1.5e-3): return ccw(q[np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > d])
def poly(pr, *C): return cl(np.concatenate([pr.uv(np.asarray(c, float)) for c in C]))
def sdf(q, P):      # расстояние до контура, внутри — плюс
    s = q.shape; q = q.reshape(-1, 2); a, b = P, np.roll(P, -1, 0); ab = b - a; o = np.empty(len(q))
    for i in range(0, len(q), 6000): z = q[i:i + 6000]; t = np.clip(((z[:, None] - a) * ab).sum(2) / np.maximum((ab ** 2).sum(1), 1e-12), 0, 1); o[i:i + 6000] = np.linalg.norm(z[:, None] - a - t[..., None] * ab, axis=2).min(1)
    return (np.where(inside(q, P), 1, -1) * o).reshape(s[:-1])
def ldist(q, L):      # расстояние до ломаной со знаком: слева от хода — плюс
    s = q.shape; q = q.reshape(-1, 2); a, ab = L[:-1], np.diff(L, axis=0); o = np.empty(len(q))
    for i in range(0, len(q), 6000):
        z = q[i:i + 6000]; w = z[:, None] - a; t = np.clip((w * ab).sum(2) / np.maximum((ab ** 2).sum(1), 1e-12), 0, 1); r = w - t[..., None] * ab; d = np.linalg.norm(r, axis=2); k = d.argmin(1); j = np.arange(len(z)); o[i:i + 6000] = d[j, k] * np.sign(ab[k, 0] * w[j, k, 1] - ab[k, 1] * w[j, k, 0] + 1e-15)
    return o.reshape(s[:-1])
def ab(a, b): return np.stack(np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)), -1)
def rp(P, r, d=.012): return dens(bend_loop([np.array(p, float) for p in P], r, 7), d)
def zy(P, r, d=.012): return cl(np.array(rp(P, r, d)) * [-1, 1])      # точки (z, y) → контур проекции борта
def mirror(a, b):
    g = NODES[a]; o = NODES.setdefault(b, {})
    for m in g: o.setdefault(m, []).extend((v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]) for v, n, f in list(g[m]))
def sym2(q): return cl(np.concatenate([q[q[:, 0] > 1e-3], (q[q[:, 0] > 1e-3] * [-1, 1])[::-1]]))      # половина контура (x > 0) → весь
def cap_(m, e, s): e = np.asarray(e); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]; h = e[0] + (e[-1] - e[0]) * (u / u[-1])[:, None]; K.surf(m, np.stack([e, h], 1), N=np.broadcast_to(np.asarray(s, float), (len(e), 2, 3)))
def on(fm, q): q = np.asarray(q, float); return fm(q[:, 0], q[:, 1])
def rs(P, n=50, k=3): P = smooth(np.array(P, float), k, .004); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.linspace(0, q[-1], n); return np.stack([np.interp(u, q, P[:, c]) for c in range(P.shape[1])], 1)
def clip(P, C):      # отсечение выпуклым контуром против часовой
    for i in range(len(C)):
        a, b = C[i], C[(i + 1) % len(C)]; d = (b[0] - a[0]) * (P[:, 1] - a[1]) - (b[1] - a[1]) * (P[:, 0] - a[0]); o = []
        for j in range(len(P)):
            k = (j + 1) % len(P)
            if d[j] >= 0: o.append(P[j])
            if d[j] * d[k] < 0: o.append(P[j] + (P[k] - P[j]) * d[j] / (d[j] - d[k]))
        P = np.array(o)
        if len(P) < 3: return P
    return P
