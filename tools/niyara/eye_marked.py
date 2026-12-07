"""Контур разреза глаз, отмеченный заказчиком красной линией на увеличенной вырезке фото: (1) совмещение вырезки с фото —
масштаб и сдвиг по максимуму корреляции (красные пиксели исключены), (2) средняя линия красного штриха (граница внутренней области,
расширенной на полтолщины штриха), (3) разбиение на верх/низ по уголкам, перевод в координаты фото → reom/eye_contour.json.
python eye_marked.py ref7/eyes_marked.jpg"""
import sys, json, numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"
M = np.asarray(Image.open(S + sys.argv[1]).convert("RGB")).astype(np.float32)
r, g, b = M[..., 0], M[..., 1], M[..., 2]; red = (r > 150) & (r - g > 80) & (r - b > 80)
redd = ndi.binary_dilation(red, iterations=3)
P = np.asarray(Image.open(S + "nw/photo.jpg").convert("L")).astype(np.float32)
G = M.mean(2)
best = (-1,)
for s in np.arange(7.0, 11.0, 0.05):
    w, h = int(round(M.shape[1] / s)), int(round(M.shape[0] / s))
    t = cv2.resize(G, (w, h), interpolation=cv2.INTER_AREA); m = (cv2.resize((~redd).astype(np.float32), (w, h), interpolation=cv2.INTER_AREA) > 0.99).astype(np.float32)
    res = cv2.matchTemplate(P, t, cv2.TM_CCORR_NORMED, mask=m); _, mv, _, ml = cv2.minMaxLoc(res)
    if np.isfinite(mv) and mv > best[0]: best = (mv, s, ml)
mv, s, (tx, ty) = best
# уточнение: субпиксельный сдвиг и масштаб (NCC на сетке)
def ncc(s_, tx_, ty_):
    H, W = M.shape[:2]; yy, xx = np.mgrid[0:H:3, 0:W:3]; ok = ~redd[yy, xx]
    px = tx_ + (xx + .5) / s_ - .5; py = ty_ + (yy + .5) / s_ - .5
    v = ndi.map_coordinates(P, [py[ok], px[ok]], order=1); q = G[yy, xx][ok]; v = (v - v.mean()) / v.std(); q = (q - q.mean()) / q.std(); return (v * q).mean()
cur = (s, float(tx), float(ty)); cv_ = ncc(*cur)
for step in ((0.02, 0.5, 0.5), (0.01, 0.25, 0.25), (0.005, 0.1, 0.1)):
    imp = True
    while imp:
        imp = False
        for d in ((step[0], 0, 0), (-step[0], 0, 0), (0, step[1], 0), (0, -step[1], 0), (0, 0, step[2]), (0, 0, -step[2])):
            c2 = (cur[0] + d[0], cur[1] + d[1], cur[2] + d[2]); v2 = ncc(*c2)
            if v2 > cv_: cur, cv_, imp = c2, v2, True
s, tx, ty = cur
print("совмещение с фото: масштаб ×%.3f, сдвиг (%.2f, %.2f) px фото, корреляция %.3f" % (s, tx, ty, cv_))
# средняя линия штриха по каждому глазу
lab, n = ndi.label(red); sz = ndi.sum(red, lab, range(1, n + 1)); comps = np.argsort(sz)[-2:] + 1
out = {}
for k in comps:
    R = lab == k; inner = ndi.binary_fill_holes(R) & ~R
    half = np.percentile(ndi.distance_transform_edt(R)[R], 97)
    mid = ndi.binary_dilation(inner, iterations=int(round(half)))
    cs, _ = cv2.findContours(mid.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=len)[:, 0, :].astype(float)
    i0 = np.argmin(c[:, 0]); i1 = np.argmax(c[:, 0]); c = np.roll(c, -i0, axis=0); i1 = (i1 - i0) % len(c)
    a1 = c[: i1 + 1]; a2 = np.r_[c[i1:], c[:1]][::-1]
    up, lo = (a1, a2) if a1[:, 1].mean() < a2[:, 1].mean() else (a2, a1)
    def to_photo(Q): return np.c_[tx + (Q[:, 0] + .5) / s - .5, ty + (Q[:, 1] + .5) / s - .5]
    def clean(Q):
        Q = to_photo(Q); Q = Q[np.argsort(Q[:, 0], kind="stable")]
        xs = np.linspace(Q[0, 0], Q[-1, 0], 200); ys = np.interp(xs, Q[:, 0], Q[:, 1]); return np.c_[xs, ys]
    U = clean(up); L_ = clean(lo); cl = (U[0] + L_[0]) / 2; cr = (U[-1] + L_[-1]) / 2; U[0] = L_[0] = cl; U[-1] = L_[-1] = cr
    side = "-1" if c[:, 0].mean() < M.shape[1] / 2 else "1"
    out[side] = {"up": U.tolist(), "lo": L_.tolist()}
    print("глаз %s: ширина %.1f px фото, наибольшая высота %.1f px; уголки (%.1f, %.1f) и (%.1f, %.1f); толщина штриха %.1f px вырезки" % ("её правый" if side == "-1" else "её левый", cr[0] - cl[0], (L_[:, 1] - U[:, 1]).max(), *cl, *cr, 2 * half))
json.dump(out, open(S + "reom/eye_contour.json", "w")); json.dump({"s": s, "tx": tx, "ty": ty}, open(S + "reom/eye_marked_reg.json", "w"))
