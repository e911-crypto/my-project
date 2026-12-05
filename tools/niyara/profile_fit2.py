"""Профиль лица по кадру в повороте: камера кадра 3 уточняется (рыскание по дальнему контуру), затем дальний край кожи лица
модели подгоняется к изображению по строкам: нос — вперёд/назад по средней линии, скулы и щёки — в глубину симметрично
(на анфасе это не видно, ширина лица в анфас не меняется). Опорные точки текстуры (Qc) не трогаются.
python profile_fit.py -- src.blend dst.blend [рыскание=-51] [проходов=4]"""
import bpy, sys, json, numpy as np
from scipy.optimize import least_squares
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; YAW = np.radians(float(a[2]) if len(a) > 2 else -51.0); NIT = int(a[3]) if len(a) > 3 else 4
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); P478 = np.load(S + "reom/P478.npy"); LM = json.load(open(S + "ref/landmarks.json"))
D = LM["face3.png"]; lm = np.array(D["lm"])[:, :2] * [D["w"], D["h"]]; pp = lm[qi]
left = P478[qi, 0] < P478[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0]).mean(); near = left if wl > wr else ~left
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
def axes(yaw, pit, rol):
    cy, sy = np.cos(yaw), np.sin(yaw); cp, sp = np.cos(pit), np.sin(pit); cr, sr = np.cos(rol), np.sin(rol)
    Z = np.array([sy * cp, -cy * cp, sp]); X0 = np.array([cy, sy, 0.0]); Y0 = np.cross(Z, X0); return X0 * cr + Y0 * sr, -X0 * sr + Y0 * cr, Z
r = least_squares(lambda p: (np.c_[Qc[near] @ axes(YAW, p[0], p[1])[0] * p[2] + p[3], -(Qc[near] @ axes(YAW, p[0], p[1])[1]) * p[2] + p[4]] - pp[near]).ravel(), [0.0, 0.07, 880, lm[1, 0], lm[1, 1]]); p = r.x
X, Y, Z = axes(YAW, p[0], p[1]); mm = 1e3 / p[2]; proj = lambda Q: np.c_[Q @ X * p[2] + p[3], -(Q @ Y) * p[2] + p[4]]
print("камера кадра 3: рыскание %.1f°, тангаж %.1f°, крен %.1f°; остаток по ближней половине %.2f пикс" % (np.degrees(YAW), np.degrees(p[0]), np.degrees(p[1]), np.abs(r.fun).reshape(-1, 2).__pow__(2).sum(1).__pow__(.5).mean()))
tbi = lambda b: np.array([b[0], b[2], -b[1]]); G = np.load(S + "nw/views_G.npy"); G[3] = np.stack([tbi(X), tbi(Y), tbi(Z)]); pass
sk = np.load(S + "ref/seg3_skin.npy"); f = sk.shape[0] // D["h"]; lab, n = ndi.label(sk); nose = (lm[1] * f).astype(int); sk = (lab == lab[nose[1], nose[0]])[::f, ::f]
ROW_BROW = int(lm[105, 1]) - 6; ROW_VIS = int(max(lm[145, 1], lm[374, 1])) + 10; rows = np.arange(int(lm[10, 1]) + 4, int(lm[152, 1]) - 6, 2); ph = np.array([np.nonzero(sk[v])[0].max() if sk[v].sum() > 10 else np.nan for v in rows], float)
ze = Qc[[qi.index(33), qi.index(263)], 2].mean(); co = np.array([v.co[:] for v in me.vertices]); mi = np.zeros(len(co), int)
for pl in me.polygons:
    for v in pl.vertices: mi[v] = max(mi[v], pl.material_index)
def measure():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg).to_mesh(); E = np.array([v.co[:] for v in ev.vertices]); em = np.zeros(len(E), int)
    for pl in ev.polygons:
        for v in pl.vertices: em[v] = max(em[v], pl.material_index)
    F = E[(em == 3) & (E[:, 2] > ze - 0.125) & (E[:, 2] < ze + 0.075) & (E[:, 1] < 0.06)]; uv = proj(F); d = np.full(len(rows), np.nan); xs = np.full(len(rows), np.nan); zs = np.full(len(rows), np.nan)
    for k, v in enumerate(rows):
        m = np.abs(uv[:, 1] - v) < 1.5
        if m.sum() < 5 or np.isnan(ph[k]): continue
        j = np.argmax(uv[m, 0]); d[k] = (uv[m, 0][j] - ph[k]) * mm
        if v < ROW_VIS: d[k] = 0.0               # лоб: на изображении его край закрыт волосами — модель не должна выступать за этот край (односторонне)
        d[k] = d[k]; xs[k] = F[m][j, 0]; zs[k] = F[m][j, 2]          # точка модели, дающая контур в этой строке
    o.evaluated_get(dg).to_mesh_clear(); return d, xs, zs
for it in range(NIT):
    d, xs, zs = measure(); ok = ~np.isnan(d) & (np.abs(d) < 12); seg = lambda a_, b_: np.nanmean(d[(rows >= a_) & (rows < b_) & ok])
    dd_ = d[(rows >= ROW_VIS) & ok]; print("   видимый контур кожи (ниже глаза до подбородка): среднее |%.2f| мм, макс %.2f мм, строк %d" % (np.abs(dd_).mean(), np.abs(dd_).max(), len(dd_)))
    print("проход %d: дальний контур лица, модель − изображение, мм: среднее |%.2f|, макс %.1f; лоб %+.1f, у бровей %+.1f, у глаз %+.1f, нос %+.1f, рот %+.1f, подбородок %+.1f" % (it, np.nanmean(np.abs(d[ok])), np.nanmax(np.abs(d[ok])), seg(rows[0], ROW_BROW), seg(ROW_BROW, lm[159, 1] - 8), seg(lm[159, 1] - 8, lm[145, 1] + 8), seg(lm[195, 1], lm[2, 1]), seg(lm[13, 1] - 6, lm[14, 1] + 8), seg(lm[17, 1] + 10, rows[-1])))
    if __import__("os").environ.get("PRINTROWS"): print("   строка: d мм (x контура модели, мм) | " + "; ".join("%d: %+.1f (%+.0f)" % (rows[k], d[k], xs[k] * 1e3) for k in range(len(rows)) if rows[k] >= ROW_VIS - 12 and not np.isnan(d[k])))
    if it == NIT - 1: break
    idx = np.nonzero(ok)[0]; dz = ndi.gaussian_filter1d(np.interp(np.arange(len(rows)), idx, d[idx]), 3.0); xz = np.interp(np.arange(len(rows)), idx, xs[idx]); zz = np.interp(np.arange(len(rows)), idx, zs[idx])
    order = np.argsort(zz); dv = np.interp(co[:, 2], zz[order], dz[order], left=0, right=0); xv = np.interp(co[:, 2], zz[order], xz[order])        # по высоте вершины: нужный сдвиг контура и где контур (по x)
    vert = sm(co[:, 2], zz.min() - 0.004, zz.min() + 0.012) * (1 - sm(co[:, 2], zz.max() - 0.012, zz.max() + 0.004)) * (mi == 3) * (co[:, 1] < 0.03)
    mid = np.abs(xv) < 0.022                                  # контур даёт средняя линия (нос, губы, подбородок) — правка вперёд/назад по −Y у средней линии
    wmid = np.exp(-(co[:, 0] / 0.016) ** 2) * sm(-co[:, 1], 0.03, 0.06); wside = sm(np.abs(co[:, 0]), 0.022, 0.040) * (1 - sm(np.abs(co[:, 0]), 0.062, 0.085))       # скулы/щёки: полоса |x| 22–85 мм
    wside = wside * (1 - sm(co[:, 2], ze - 0.024, ze - 0.012)); wmid = wmid * (1 - sm(co[:, 2], ze - 0.024, ze - 0.012))
    if False: wside = wside * np.clip(sm(co[:, 2], ze + 0.024, ze + 0.042) + (1 - sm(co[:, 2], ze - 0.100, ze - 0.086)), 0, 1);       # бока — только лоб выше бровей и низ челюсти; щёки и область глаз не трогаются
    if False: pass; wmid = wmid * (1 - np.exp(-((co[:, 2] - ze) / 0.014) ** 2) * (np.abs(co[:, 0]) > 0.012))          # только средняя линия; область глаз не трогается
    shift_y = np.where(mid, dv / max(abs(X[1]), 0.3) * 1e-3 * wmid, dv / max(abs(X[1]), 0.3) * 1e-3 * wside) * vert * 0.7          # u растёт при движении вперёд (−Y): лишний контур → назад (+Y)
    co[:, 1] += shift_y
    for v, c in zip(me.vertices, co): v.co = c
    me.update()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
