"""Выпрямление фото на плоскость: python3 ortho.py <маш> <A|B> <фото> <выход> x=0.91 z0 z1 y0 y1 пкс/м  |  z=2.2 x0 x1 y0 y1 пкс/м"""
import sys, numpy as np, cv2
K, W, F, O, PL = sys.argv[1:6]; a0, a1, y0, y1, k = map(float, sys.argv[6:11]); d = np.load(K + "_cam.npz"); c = d["ca" if W == "A" else "cb"]; sz = d["sz"][0 if W == "A" else 1]
def cam(p, P):
    f = np.exp(p[0]) * 1000; cy, sy, cp, sp, cr, sr = np.cos(p[1]), np.sin(p[1]), np.cos(p[2]), np.sin(p[2]), np.cos(p[3]), np.sin(p[3])
    fw = np.array([sy * cp, sp, cy * cp]); r = np.cross(fw, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, fw); r, u = cr * r + sr * u, -sr * r + cr * u; q = P - p[4:7]; t = q @ fw; return sz[0] / 2 + f * (q @ r) / t, sz[1] / 2 - f * (q @ u) / t
im = cv2.imread(F); ax, v = PL.split("="); n = int(abs(a1 - a0) * k); m = int((y1 - y0) * k); s = np.linspace(a0, a1, n); y = np.linspace(y1, y0, m); S, Y = np.meshgrid(s, y); V = np.full_like(S, float(v)); P = np.stack([V, Y, S] if ax == "x" else [S, Y, V], -1)
u, w = cam(c, P.reshape(-1, 3)); g = float(sys.argv[11]) if len(sys.argv) > 11 else 1.0
o = cv2.remap(np.clip((im / 255.) ** g * 255, 0, 255).astype("u1"), u.reshape(m, n).astype("f4"), w.reshape(m, n).astype("f4"), cv2.INTER_CUBIC)
for i in range(int(np.floor(min(a0, a1) * 10)), int(np.ceil(max(a0, a1) * 10)) + 1):
    x = int((i / 10 - a0) / (a1 - a0) * n); cv2.line(o, (x, 0), (x, m), (0, 220, 255) if i % 5 == 0 else (120, 120, 40), 1); cv2.putText(o, "%.1f" % (i / 10), (x + 2, 11), 0, .4, (0, 255, 255), 1)
for i in range(int(y0 * 10), int(y1 * 10) + 1):
    q = int((y1 - i / 10) * k); cv2.line(o, (0, q), (n, q), (0, 220, 255) if i % 5 == 0 else (120, 120, 40), 1); cv2.putText(o, "%.1f" % (i / 10), (2, q + 12), 0, .4, (0, 255, 255), 1)
cv2.imwrite(O, o, [1, 90]); print(o.shape)
