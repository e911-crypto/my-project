import numpy as np
def load(K, W): d = np.load("/tmp/claude-0/s/718508550657/scratchpad/m48/cars/" + K + "_cam.npz"); return d["ca" if W == "A" else "cb"], d["sz"][0 if W == "A" else 1]
def proj(c, P):
    p, sz = c; P = np.asarray(P, float); f = np.exp(p[0]) * 1000; cy, sy, cp, sp, cr, sr = np.cos(p[1]), np.sin(p[1]), np.cos(p[2]), np.sin(p[2]), np.cos(p[3]), np.sin(p[3])
    fw = np.array([sy * cp, sp, cy * cp]); r = np.cross(fw, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, fw); r, u = cr * r + sr * u, -sr * r + cr * u; q = P - p[4:7]; t = q @ fw; return np.stack([sz[0] / 2 + f * (q @ r) / t, sz[1] / 2 - f * (q @ u) / t], -1)
def dist(q, L):      # расстояние со знаком до ломаной
    L = np.asarray(L, float); a, b = L[:-1], L[1:]; e = b - a; t = ((q - a) * e).sum(1) / (e ** 2).sum(1); t[0] = min(t[0], 1); t[1:-1] = np.clip(t[1:-1], 0, 1); t[-1] = max(t[-1], 0)
    if len(t) == 1: pass
    d = q - a - t[:, None] * e; i = np.argmin((d ** 2).sum(1)); return (e[i, 0] * d[i, 1] - e[i, 1] * d[i, 0]) / np.linalg.norm(e[i])
def on_z(c, uv, z):      # точка фото на плоскости z
    from scipy.optimize import least_squares
    s = least_squares(lambda v: proj(c, [v[0], v[1], z]) - uv, [.3, 1.]); return s.x
