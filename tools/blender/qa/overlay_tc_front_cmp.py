# Сверка силуэта модели с видом спереди 9JB03517: радиальные отклонения лепестков и расстояние (chamfer) от контура модели до
# осевой линии штриха рисунка. python3 overlay_tc_front_cmp.py <папка>
import cv2, numpy as np, math, sys
S = sys.argv[1]; PX = 966.0   # папка: man/front_w.png (кроп вида), ovl/front_mask.png (маска модели); вывод — ovl/front_overlay.png, ovl/front_dev.png
d = cv2.imread(S + "/man/front_w.png", 0); m = cv2.imread(S + "/ovl/front_mask.png", -1)[:, :, 3] > 128
dark = d < 110
H, W = d.shape
# наложение: рисунок серым, контур модели красным, заливка модели светло-голубым
out = cv2.cvtColor(d, cv2.COLOR_GRAY2BGR)
out = np.where(m[..., None], (0.75 * out + 0.25 * np.array([255, 200, 120])).astype(np.uint8), out)
ed = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
out[ed] = (0, 0, 230)
cv2.imwrite(S + "/ovl/front_overlay.png", out)
C0 = (455.8, 552.4)
LOBES = {"лепесток 3 (108 з.)": (232.6, 334.2), "лепесток 4 (108 з.)": (677.7, 327.7), "лепесток 5 (91 з.)": (229.9, 727.7)}
ANG = {"лепесток 3 (108 з.)": range(120, 241, 15), "лепесток 4 (108 з.)": list(range(-60, 61, 15)), "лепесток 5 (91 з.)": range(165, 271, 15)}
def ray(img, c, a, r0, r1, outer=True):
    hits = []
    for r in np.arange(r0, r1, 0.5):
        x, y = c[0] + r * math.cos(a), c[1] - r * math.sin(a)
        xi, yi = int(round(x)), int(round(y))
        if 0 <= xi < W and 0 <= yi < H and img[yi, xi]: hits.append(r)
    return max(hits) if hits else None
rows = []
for k, c in LOBES.items():
    for deg in ANG[k]:
        a = math.radians(deg)
        rd = ray(dark, c, a, 120, 230); rm = ray(m, c, a, 120, 230)
        if rd and rm: rows.append((k, deg, rd, rm, (rm - rd) / PX * 1000))
for r in rows: print("%-22s %5d°  рис %6.1f  мод %6.1f пкс  откл %+5.1f мм" % r)
dv = np.array([r[4] for r in rows])
print("N %d  сред %+.1f  ср.абс %.1f  макс.абс %.1f мм" % (len(dv), dv.mean(), np.abs(dv).mean(), np.abs(dv).max()))
# габарит
ys, xs = np.where(m)
print("модель габарит x %d…%d y %d…%d" % (xs.min(), xs.max(), ys.min(), ys.max()))
# --- chamfer: контур модели → ближайшая линия рисунка (центр линии: скелет тёмных пикселей)
sk = cv2.ximgproc.thinning((dark * 255).astype(np.uint8)) > 0 if hasattr(cv2, "ximgproc") else dark
dt = cv2.distanceTransform((~sk).astype(np.uint8), cv2.DIST_L2, 5)
cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
cnt = max(cs, key=len)[:, 0, :]
dd = dt[cnt[:, 1], cnt[:, 0]] / PX * 1000
print("контур %d точек: медиана %.1f, p90 %.1f, p95 %.1f, макс %.1f мм; ≤2 мм %.0f %%, ≤3 %% габ (≈25 мм) %.0f %%" % (
    len(dd), np.median(dd), np.percentile(dd, 90), np.percentile(dd, 95), dd.max(), (dd <= 2).mean() * 100, (dd <= 25).mean() * 100))
# участки > 4 мм длиной ≥ 15 пкс
bad = dd > 4.0; segs = []; i = 0; n = len(dd)
while i < n:
    if bad[i]:
        j = i
        while j < n and bad[j]: j += 1
        if j - i >= 15: segs.append((i, j))
        i = j
    else: i += 1
for (i, j) in segs:
    p = cnt[(i + j) // 2]
    print("  участок пкс (%d,%d) длина %d пкс (%.0f мм), откл до %.1f мм" % (p[0], p[1], j - i, (j - i) / PX * 1000, dd[i:j].max()))
heat = out.copy()
for (x, y), v in zip(cnt, dd):
    col = (0, 170, 0) if v <= 2 else ((0, 200, 255) if v <= 4 else (0, 0, 255))
    cv2.circle(heat, (int(x), int(y)), 2, col, -1)
cv2.imwrite(S + "/ovl/front_dev.png", heat)
