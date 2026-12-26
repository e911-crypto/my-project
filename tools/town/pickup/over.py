"""Наложение формы на фото: силуэт и складки модели (по нормалям) поверх снимка. python3 over.py uaz A|B <фото> <выход> [яркость]"""
import sys, numpy as np, cv2, importlib
K, WW, fo, o = sys.argv[1:5]; g = float(sys.argv[5]) if len(sys.argv) > 5 else 1.; from pcam import load, proj; from imp_lib import *
M = importlib.import_module(K + "_f"); c = load(K, WW); w, h = map(int, c[1]); q = 5; U, V = np.meshgrid(np.arange(0, w, q), np.arange(0, h, q)); uv = np.stack([U, V], -1).reshape(-1, 2).astype(float); O, D = ray_px(c, uv); C0 = O; R0 = np.linalg.norm(O); T = np.linspace(R0 - 3.3, R0 + 3.6, 440); dep = np.full(len(uv), 0.)
for k in range(0, len(uv), 12000):
    d = D[k:k + 12000]; f = M.F(C0 + d[:, None] * T[None, :, None]) < 0; i = f.argmax(1); a, b = T[np.maximum(i - 1, 0)], T[i]; ok = f.any(1)
    for _ in range(16): m = (a + b) / 2; s = M.F(C0 + d * m[:, None]) < 0; b = np.where(s, m, b); a = np.where(s, a, m)
    dep[k:k + 12000] = np.where(ok, b, 0)
P = C0 + D * dep[:, None]; N = grad(M.F, P); N[dep == 0] = 0; N = N.reshape(U.shape + (3,)); dep = dep.reshape(U.shape)
im = cv2.imread(fo); im = np.clip((im / 255.) ** g * 255, 0, 255).astype("u1"); mk = (dep > 0).astype("u1"); mk = cv2.resize(mk, (w, h), interpolation=cv2.INTER_LINEAR); cn, _ = cv2.findContours(cv2.resize((dep > 0).astype("u1") * 255, (w, h), interpolation=cv2.INTER_LINEAR) // 128, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
sh = np.clip(.35 + .65 * (N @ np.array([.45, .75, .48 if WW == "A" else -.48])), 0, 1) * (dep > 0); sh = cv2.resize((sh * 255).astype("u1"), (w, h), interpolation=cv2.INTER_CUBIC); cv2.imwrite(o + "_s.png", sh); cv2.drawContours(im, cn, -1, (0, 0, 255), 2)
if hasattr(M, "LINES"):
    for n, L in M.LINES.items():
        for sg in (1, -1):
            p = proj(c, np.asarray(L) * [sg, 1, 1]); cv2.polylines(im, [np.int32(np.round(p))], False, (0, 255, 0) if sg > 0 else (255, 180, 0), 2)
cv2.imwrite(o, im, [1, 88]); print("силуэт", int((dep > 0).sum()))
