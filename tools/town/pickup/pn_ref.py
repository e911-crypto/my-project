"""Сглаживание граней готовой сетки без щелей: ребро делится, если хорда отходит от кривой больше tol (м).
Кривая ребра — кубика по касательным в концах: на гладком ребре касательная берётся из нормалей (PN-треугольники, Vlachos 2001),
на остром — из пересечения двух поверхностей (нормаль × нормаль), поэтому круглые кромки остаются острыми, но становятся круглыми.
Обе стороны ребра получают одну и ту же точку: щелей и разрывов не появляется."""
import numpy as np
def _u(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-20)
def step(V, N, F, I, tol):
    _, w = np.unique(np.round(V / 2e-6).astype(np.int64), axis=0, return_inverse=True); w = w.ravel(); m = len(F)
    A = np.concatenate([F[:, 0], F[:, 1], F[:, 2]]); B = np.concatenate([F[:, 1], F[:, 2], F[:, 0]]); s = w[A] > w[B]; A, B = np.where(s, B, A), np.where(s, A, B)
    key = w[A].astype(np.int64) * (w.max() + 1) + w[B]; _, e, cnt = np.unique(key, return_inverse=True, return_counts=True); e = e.ravel(); n = len(cnt)
    o = np.argsort(e, kind="stable"); i0 = o[np.r_[0, np.cumsum(cnt)[:-1]]]; i1 = o[np.cumsum(cnt) - 1]; a, b = V[A[i0]], V[B[i0]]; d = b - a; L = np.linalg.norm(d, axis=1)
    def tan(X):
        p, q = N[X[i0]], N[X[i1]]; c = (p * q).sum(1); sm = c > .985; t = np.cross(p, q); tl = np.linalg.norm(t, axis=1); t = t / np.maximum(tl, 1e-20)[:, None]; k = _u(p + q)
        T1 = d - (d * k).sum(1)[:, None] * k; T2 = t * (d * t).sum(1)[:, None]; bad = (~sm) & (tl < .12); T = np.where(sm[:, None], T1, T2); return np.where(bad[:, None], d, T)
    Ta, Tb = tan(A), tan(B); ok = ((Ta * d).sum(1) > .55 * L ** 2) & ((Tb * d).sum(1) > .55 * L ** 2) & (cnt <= 2) & (w[A[i0]] != w[B[i0]]); D = (Ta - Tb) / 8 * ok[:, None]; h = np.linalg.norm(D, axis=1); cut = (h > tol) & (h < .16 * L) & (L > 4e-4)
    if not cut.any(): return V, N, F, I, 0
    # новые вершины: своя у каждой пары исходных (нормали по сторонам острой кромки разные), место — общее
    c = cut[e]; pr = A.astype(np.int64) * len(V) + B; u, f, inv = np.unique(pr[c], return_index=True, return_inverse=True); ia, ib, ie = A[c][f], B[c][f], e[c][f]; nv = (V[ia] + V[ib]) / 2 + D[ie]; dd = V[ib] - V[ia]; ns = N[ia] + N[ib]; nn = _u(ns - (dd * ns).sum(1)[:, None] * dd / np.maximum((dd * dd).sum(1), 1e-20)[:, None]); nn = np.where((nn * _u(ns)).sum(1)[:, None] > .5, nn, _u(ns))
    M = np.full(3 * m, -1); M[c] = len(V) + inv.ravel(); M = M.reshape(3, m).T; V2, N2 = np.concatenate([V, nv]), np.concatenate([N, nn]); k = (M >= 0).sum(1); out = [F[k == 0]]; oi = [I[k == 0]]
    q = k == 3; f, x = F[q], M[q]; out += [np.stack(t, 1) for t in ((f[:, 0], x[:, 0], x[:, 2]), (x[:, 0], f[:, 1], x[:, 1]), (x[:, 2], x[:, 1], f[:, 2]), (x[:, 0], x[:, 1], x[:, 2]))]; oi += [I[q]] * 4
    for r in range(3):
        R = [r, (r + 1) % 3, (r + 2) % 3]
        q = (k == 1) & (M[:, r] >= 0); f, x = F[q][:, R], M[q, r]; out += [np.stack([f[:, 0], x, f[:, 2]], 1), np.stack([x, f[:, 1], f[:, 2]], 1)]; oi += [I[q]] * 2
        q = (k == 2) & (M[:, r] < 0); f, x = F[q][:, R], M[q][:, R]; p1, p2 = x[:, 1], x[:, 2]      # целое ребро f0–f1, точки на f1–f2 и f2–f0
        g = np.linalg.norm(V2[f[:, 0]] - V2[p1], axis=1) < np.linalg.norm(V2[f[:, 1]] - V2[p2], axis=1); out.append(np.stack([p2, p1, f[:, 2]], 1)); oi.append(I[q]); out += [np.where(g[:, None], np.stack([f[:, 0], f[:, 1], p1], 1), np.stack([f[:, 0], f[:, 1], p2], 1)), np.where(g[:, None], np.stack([f[:, 0], p1, p2], 1), np.stack([f[:, 1], p1, p2], 1))]; oi += [I[q]] * 2
    return V2, N2, np.concatenate(out), np.concatenate(oi), int(cut.sum())
def refine(V, N, F, I, tol=6e-5, passes=4):
    V, N, F, I = np.asarray(V, float), _u(np.asarray(N, float)), np.asarray(F), np.asarray(I)
    for _ in range(passes):
        V, N, F, I, c = step(V, N, F, I, tol)
        if c == 0: break
    return V, N, F, I
if __name__ == "__main__":      # проба: цилиндр 12 граней с торцами
    w = np.linspace(0, 2 * np.pi, 12, endpoint=False); e = np.stack([np.cos(w), np.sin(w), 0 * w], 1); r = .015; V = np.concatenate([e * r, e * r + [0, 0, .1], e * r + [0, 0, .1], [[0, 0, .1]]]); N = np.concatenate([e, e, np.tile([0, 0, 1.], (13, 1))]); j = (np.arange(12) + 1) % 12; i = np.arange(12)
    F = np.concatenate([np.stack([i, j, j + 12], 1), np.stack([i, j + 12, i + 12], 1), np.stack([i + 24, j + 24, 0 * i + 36], 1)]); a = refine(V, N, F, np.zeros(len(F), int)); q = np.hypot(a[0][:, 0], a[0][:, 1]); s = np.abs(a[1][:, 2]) < .5; print("граней", len(F), "→", len(a[2]), "радиус стенки", q[s].min().round(6), q[s].max().round(6))
    from collections import Counter
    k = np.unique(np.round(a[0] / 1e-7), axis=0, return_inverse=True)[1].ravel(); c = Counter(tuple(sorted(p)) for t in k[a[2]] for p in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))); print("открытых рёбер", sum(v == 1 for v in c.values()), "(ждём столько же, сколько по нижней кромке)")
