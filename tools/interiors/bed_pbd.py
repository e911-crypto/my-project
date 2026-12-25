"""Постель для жилых комнат: одеяла и подушки — собственный расчёт ткани (cloth.c, позиционные связи): складки, свисание, отворот. python3 bed_pbd.py <вывод.npz>
Оси: x — поперёк кровати (стена на −x), y — вверх (0 — верх матраса), z — вдоль (изголовье −z). Матрас 0,785 × 1,90."""
import sys, os, ctypes, math, time, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); lib = ctypes.CDLL(D + "/cloth.so"); p = lambda a: a.ctypes.data_as(ctypes.c_void_p); f = ctypes.c_float; res = {}; t0 = time.time()
def nrm(P, F):
    N = np.zeros_like(P); g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); [np.add.at(N, F[:, i], g) for i in range(3)]; return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def noise(U, V, r, lo, hi, n=8): return sum(r.uniform(.4, 1) * np.sin(U * r.uniform(-hi, hi) + V * r.choice((-1, 1)) * r.uniform(lo, hi) + r.uniform(0, 7)) for _ in range(n)) / math.sqrt(n)
def run(P, E, L, K, T=None, vol=0, pk=0, steps=150, sub=6, it=14, selfr=0, mu=1.0, off=0.012, damp=0.995, wall=-0.425, foot=0.957, footh=0.10, hx=0.3925, nv=0, outer=0.446):
    P = np.ascontiguousarray(P, 'f4').copy(); E = np.ascontiguousarray(E, 'i4'); L = np.ascontiguousarray(L, 'f4'); K = np.ascontiguousarray(K, 'f4'); T = np.zeros((0, 3), 'i4') if T is None else np.ascontiguousarray(T, 'i4'); C = np.array([hx, -0.163, 0.95, 0.035, wall, foot, footh, outer, mu, off], 'f4')
    lib.sim(len(P), p(P), len(E), p(E), p(L), p(K), len(T), p(T), f(vol), f(pk), steps, sub, it, f(selfr), p(C), f(damp), nv); return P.astype(float)
def duvet(key, x0, x1, z0, z1, fold=0.0, yaw=0.0, amp=0.02, swell=0.02, seed=1, th=0.017, h=0.0165, crease=0.0, steps=210, mess=0.0, outer=0.446):
    """Одеяло: от x0 до x1 поперёк, от z0 (к изголовью) до z1 (к изножью); fold — отворот верхнего края назад, м; swell — запас ткани (складки)."""
    r = np.random.default_rng(seed); W, Ln = x1 - x0, z1 - z0 + fold; nu, nv = int(W / h) + 1, int(Ln / h) + 1; u, v = np.meshgrid(np.linspace(0, W, nu), np.linspace(0, Ln, nv), indexing='ij'); Rf = 0.028; s = fold - v                                   # s > 0 — отвёрнутая часть
    a = math.pi * Rf; z = np.where(v >= fold, z0 + v - fold, np.where(s <= a, z0 - Rf * np.sin(np.clip(s, 0, a) / Rf), z0 + s - a)); y = np.where(v >= fold, 0.0, np.where(s <= a, Rf - Rf * np.cos(np.clip(s, 0, a) / Rf), 2 * Rf)); x = x0 + u + mess * 0.10 * np.sin(v * 5.0 + 1) * (v / Ln)
    y = y + 0.035 + amp * noise(u, v, r, 3, 16) * 0.5 + mess * 0.06 * np.abs(np.sin(u * 9 + 2.4 * v + noise(u, v, r, 2, 6))) ; c, q = math.cos(yaw), math.sin(yaw); xc, zc = (x0 + x1) / 2, (z0 + z1) / 2; X = xc + (x - xc) * c - (z - zc) * q; Z = zc + (x - xc) * q + (z - zc) * c
    P = np.stack([X, y, Z], -1).reshape(-1, 3); I = np.arange(nu * nv).reshape(nu, nv); hu, hv = W / (nu - 1), Ln / (nv - 1); sw = 1 + swell * (0.55 + 0.9 * np.clip(noise(u, v, r, 2, 9), -0.6, 1.2)); E, L, K = [], [], []
    def link(A, B, l, k): E.append(np.stack([A.ravel(), B.ravel()], 1)); L.append((l * 0.5 * (sw.ravel()[A.ravel()] + sw.ravel()[B.ravel()]))); K.append(np.full(A.size, k))
    link(I[:-1], I[1:], hu, 0.95); link(I[:, :-1], I[:, 1:], hv, 0.95); d = math.hypot(hu, hv); link(I[:-1, :-1], I[1:, 1:], d, 0.35); link(I[1:, :-1], I[:-1, 1:], d, 0.35); link(I[:-3], I[3:], 3 * hu, 0.16); link(I[:, :-3], I[:, 3:], 3 * hv, 0.16)
    if fold: E[-1], L[-1], K[-1] = E[-1], np.where(np.abs(v.ravel()[E[-1][:, 0]] + 1.5 * hv - (fold - a / 2)) < a / 2 + 2 * hv, np.minimum(L[-1], np.linalg.norm(P[E[-1][:, 0]] - P[E[-1][:, 1]], axis=1)), L[-1]), K[-1]      # на сгибе изгибные связи помнят сгиб
    P = run(P, np.concatenate(E), np.concatenate(L), np.concatenate(K), steps=steps, selfr=0.027 if fold or mess else 0.0, off=0.6 * th + 0.003, nv=nv, outer=outer)
    F = np.concatenate([np.stack([I[:-1, :-1].ravel(), I[:-1, 1:].ravel(), I[1:, 1:].ravel()], 1), np.stack([I[:-1, :-1].ravel(), I[1:, 1:].ravel(), I[1:, :-1].ravel()], 1)]); N = nrm(P, F)
    if (N[I[nu // 3, (nv * 3) // 4]] @ [0, 1, 0]) < 0: F = F[:, ::-1]; N = -N
    for _ in range(3): G = N.reshape(nu, nv, 3).copy(); G[1:-1, 1:-1] = (G[1:-1, 1:-1] * 2 + G[2:, 1:-1] + G[:-2, 1:-1] + G[1:-1, 2:] + G[1:-1, :-2]) / 6; N = (G / np.linalg.norm(G, axis=2, keepdims=True)).reshape(-1, 3)
    e = np.minimum(np.minimum(u, W - u), np.minimum(v, Ln - v)); t = th * np.sqrt(np.clip(e / 0.045, 0, 1)) * (1 + 0.10 * noise(u, v, r, 9, 26)); t = t.ravel()[:, None]                 # толщина сходит к шву; лёгкая пухлость
    A, B = P + N * t, P - N * 0.55 * t; F2 = np.concatenate([F, F[:, ::-1] + len(P)]); Q = np.concatenate([A, B]); nn = np.concatenate([nrm(A, F), nrm(B, F[:, ::-1])]); b = np.concatenate([I[0], I[-1], I[:, 0], I[:, -1]]); m = nn[b] * 0.5 + nn[b + len(P)] * 0.5; m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9); nn[b] = nn[b] * 0.4 + m * 0.6; nn[b + len(P)] = nn[b + len(P)] * 0.4 + m * 0.6
    uv = np.stack([u, v], -1).reshape(-1, 2); put(key, Q, nn, F2, np.concatenate([uv, uv]))
def pillow(key, w, l, vol, seed, h=0.0145, dent=0.0):
    """Подушка w × l: два полотна, сшитые по краю, наполнение — давлением до объёма vol; лежит на матрасе. Результат: l вдоль x? — нет: w вдоль x, l вдоль z."""
    r = np.random.default_rng(seed); nu, nv = int(w / h) + 1, int(l / h) + 1; u, v = np.meshgrid(np.linspace(-w / 2, w / 2, nu), np.linspace(-l / 2, l / 2, nv), indexing='ij'); e = np.minimum(w / 2 - np.abs(u), l / 2 - np.abs(v)); ed = e < 1e-9; I = np.arange(nu * nv).reshape(nu, nv); J = I.copy(); J[~ed] = nu * nv + np.arange((~ed).sum()); H = 0.05 * np.clip(e / 0.12, 0, 1) ** 0.6
    P = np.concatenate([np.stack([u, 0.08 + H + 0.002 * noise(u, v, r, 9, 30), v], -1).reshape(-1, 3), np.stack([u, 0.08 - H, v], -1)[~ed]]); hu, hv = w / (nu - 1), l / (nv - 1); E, L, K = [], [], []
    for G in (I, J):
        def link(A, B, q, k): E.append(np.stack([A.ravel(), B.ravel()], 1)); L.append(np.full(A.size, q)); K.append(np.full(A.size, k))
        link(G[:-1], G[1:], hu, 0.95); link(G[:, :-1], G[:, 1:], hv, 0.95); d = math.hypot(hu, hv); link(G[:-1, :-1], G[1:, 1:], d, 0.25); link(G[1:, :-1], G[:-1, 1:], d, 0.25); link(G[:-2], G[2:], 2 * hu, 0.10); link(G[:, :-2], G[:, 2:], 2 * hv, 0.10)
    t = lambda G: np.concatenate([np.stack([G[:-1, :-1].ravel(), G[:-1, 1:].ravel(), G[1:, 1:].ravel()], 1), np.stack([G[:-1, :-1].ravel(), G[1:, 1:].ravel(), G[1:, :-1].ravel()], 1)]); F = np.concatenate([t(I), t(J)[:, ::-1]]); vq = lambda P_: np.einsum('ij,ij->', P_[F[:, 0]], np.cross(P_[F[:, 1]], P_[F[:, 2]])) / 6
    F = F if vq(P) > 0 else F[:, ::-1]; P = run(P, np.concatenate(E), np.concatenate(L), np.concatenate(K), T=F, vol=vol, pk=60.0, steps=140, off=0.004, wall=-9, foot=9, hx=2.0, mu=2.0, outer=9)
    if dent: g = np.exp(-((P[:, 0] / 0.14) ** 2 + (P[:, 2] / 0.17) ** 2)); P[:, 1] -= g * dent * np.clip(P[:, 1] / 0.08, 0, 1)
    P[:, 1] -= P[:, 1].min() - 0.0005; put(key, P, nrm(P, F), F, np.concatenate([np.stack([u, v], -1).reshape(-1, 2), np.stack([u, v], -1)[~ed]])); print("   объём, л: %.1f" % (vq(P) * 1000))
def put(key, P, N, F, U):
    res[key + "_P"], res[key + "_N"], res[key + "_F"], res[key + "_U"] = P.astype('f4'), N.astype('f4'), F.astype('i4'), U.astype('f4'); print("%5.1f %s граней %d, x %.3f…%.3f, y %.3f…%.3f, z %.3f…%.3f" % (time.time() - t0, key, len(F), P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max()), flush=True)
if __name__ == "__main__":
    pillow("pillow1", 0.48, 0.66, 0.0185, 1, dent=0.0); pillow("pillow2", 0.48, 0.66, 0.0165, 2, dent=0.018)
    duvet("made", -0.405, 0.455, -0.335, 0.935, outer=0.475, fold=0.24, amp=0.016, swell=0.035, seed=3); duvet("made2", -0.405, 0.50, -0.375, 0.935, amp=0.03, swell=0.05, seed=8, yaw=0.01)
    duvet("loose", -0.40, 0.46, -0.10, 0.92, fold=0.5, yaw=0.05, amp=0.03, swell=0.06, seed=5, mess=1.0)
    np.savez_compressed(sys.argv[1], **res); print("готово")
