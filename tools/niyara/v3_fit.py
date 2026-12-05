"""Форма нижней части лица по кадру в повороте (кадр 3), точная маска кожи: видимый дальний контур кожи (ниже дальнего глаза до подбородка)
и силуэт кончика носа подгоняются плавным полем смещений ПО ГЛУБИНЕ (ось Y модели): вид спереди (ширина, высота, контур) не меняется,
область глаз и лоб не трогаются. Опорные точки Qc смещаются тем же полем, камера кадра 3 пересчитывается и записывается в views_G.
python v3_fit.py -- src.blend dst.blend [рыскание=-47] [проходов=10]"""
import bpy, sys, os, json, numpy as np
from scipy.optimize import least_squares
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; YAW = np.radians(float(a[2]) if len(a) > 2 else -47.0); NIT = int(a[3]) if len(a) > 3 else 10
DMAX = float(os.environ.get("DMAX", 0.010)); NOSE_U = float(os.environ.get("NOSE_U", 405.2))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data
Qc0 = np.load(S + "reom/Qc_fitG.npy") if os.path.exists(S + "reom/Qc_fitG.npy") else np.load(S + "reom/Qc.npy")
if not os.path.exists(S + "reom/Qc_fitG.npy"): np.save(S + "reom/Qc_fitG.npy", Qc0)
qi = list(np.load(S + "reom/Qidx.npy")); P478 = np.load(S + "reom/P478.npy"); LM = json.load(open(S + "ref/landmarks.json"))
D = LM["face3.png"]; lm = np.array(D["lm"])[:, :2] * [D["w"], D["h"]]; pp = lm[qi]
left = P478[qi, 0] < P478[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0]).mean(); near = left if wl > wr else ~left
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
def axes(yaw, pit, rol):
    cy, sy = np.cos(yaw), np.sin(yaw); cp, sp = np.cos(pit), np.sin(pit); cr, sr = np.cos(rol), np.sin(rol)
    Z = np.array([sy * cp, -cy * cp, sp]); X0 = np.array([cy, sy, 0.0]); Y0 = np.cross(Z, X0); return X0 * cr + Y0 * sr, -X0 * sr + Y0 * cr, Z
def camera(Q, yaw=None):
    free = yaw is None
    def fun(p):
        X, Y, Z = axes(p[5] if free else yaw, p[0], p[1]); return (np.c_[Q[near] @ X * p[2] + p[3], -(Q[near] @ Y) * p[2] + p[4]] - pp[near]).ravel()
    r = least_squares(fun, [0.0, 0.07, 880, lm[1, 0], lm[1, 1]] + ([np.radians(-47.0)] if free else [])); p = r.x; X, Y, Z = axes(p[5] if free else yaw, p[0], p[1])
    return p, X, Y, Z, float(np.linalg.norm(r.fun.reshape(-1, 2), axis=1).mean())
sk4 = np.load(S + "ref/seg3_skin.npy"); f = sk4.shape[0] // D["h"]; lab, n = ndi.label(sk4); nose = (lm[1] * f).astype(int); sk4 = lab == lab[nose[1], nose[0]]
ROW_VIS = int(max(lm[145, 1], lm[374, 1])) + 10; rows = np.arange(ROW_VIS, int(lm[152, 1]) - 5, 2)
ph = np.array([(np.nonzero(sk4[v * f:v * f + f].any(0))[0].max() + 0.5) / f for v in rows], float)      # правый край кожи по строкам, пикс. исходного кадра (с точностью 1/4)
ze = Qc0[[qi.index(33), qi.index(263)], 2].mean(); co0 = np.array([v.co[:] for v in me.vertices]); co = co0.copy()
# поле смещений по глубине: гауссовы функции на сетке (|x|, z)
CX = np.array([0.0, 0.018, 0.036, 0.054, 0.072]); CZ = ze + np.array([-0.022, -0.036, -0.050, -0.064, -0.078, -0.092, -0.106, -0.120]); SX, SZ = 0.013, 0.010
cen = np.array([(x, z) for z in CZ for x in CX]); K = len(cen)
def basis(P):
    ax = np.abs(P[:, 0])[:, None]; B = np.exp(-((ax - cen[None, :, 0]) / SX) ** 2 - ((P[:, 2][:, None] - cen[None, :, 1]) / SZ) ** 2)
    msk = (1 - sm(P[:, 2], ze - 0.024, ze - 0.012)) * sm(P[:, 2], ze - 0.150, ze - 0.126) * (1 - sm(np.abs(P[:, 0]), 0.078, 0.096)) * (1 - sm(P[:, 1], 0.015, 0.050))
    return B * msk[:, None]
B_co = basis(co0); B_q = basis(Qc0); coef = np.zeros(K)
# сглаживающая регуляризация: соседние коэффициенты близки
L = []
for iz in range(len(CZ)):
    for ix in range(len(CX)):
        k = iz * len(CX) + ix
        if ix + 1 < len(CX): r = np.zeros(K); r[k] = 1; r[k + 1] = -1; L.append(r)
        if iz + 1 < len(CZ): r = np.zeros(K); r[k] = 1; r[k + len(CX)] = -1; L.append(r)
L = np.array(L); LAM_S = float(os.environ.get("LAM_S", 0.5)); LAM_T = float(os.environ.get("LAM_T", 0.35))
def field(Bm): return np.clip(Bm @ coef, -DMAX, DMAX)
def measure(X, Y, p):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg).to_mesh(); E = np.array([v.co[:] for v in ev.vertices]); em = np.zeros(len(E), int)
    for pl in ev.polygons:
        for v in pl.vertices: em[v] = max(em[v], pl.material_index)
    o.evaluated_get(dg).to_mesh_clear()
    F = E[(em == 3) & (E[:, 2] > ze - 0.135) & (E[:, 2] < ze + 0.03) & (E[:, 1] < 0.06)]; uv = np.c_[F @ X * p[2] + p[3], -(F @ Y) * p[2] + p[4]]; d = np.full(len(rows), np.nan); pts = np.zeros((len(rows), 3))
    for k, v in enumerate(rows):
        m = np.abs(uv[:, 1] - v) < 1.5
        if m.sum() < 5: continue
        j = np.argmax(uv[m, 0]); d[k] = uv[m, 0][j] - ph[k]; pts[k] = F[m][j]
    nm = (np.abs(F[:, 0]) < 0.016) & (uv[:, 1] > lm[4, 1] - 6) & (uv[:, 1] < lm[4, 1] + 8); jn = np.argmax(np.where(nm, uv[:, 0], -1e9))
    return d, pts, uv[jn, 0] - NOSE_U, F[jn]
for it in range(NIT + 1):
    Q = Qc0.copy(); Q[:, 1] += field(B_q); p, X, Y, Z, res = camera(Q, YAW); mm = 1e3 / p[2]; g = X[1] * p[2]          # пикс. на метр сдвига по Y
    d, pts, dn, pn = measure(X, Y, p); ok = ~np.isnan(d); seg = lambda a_, b_: np.nanmean(d[(rows >= a_) & (rows < b_)]) * mm; fl = field(B_co)
    print("проход %d: видимый контур (модель − изображение): среднее |%.2f| мм, макс %.2f мм; под глазом %+.1f, у носа %+.1f, у рта %+.1f, подбородок %+.1f; силуэт носа %+.1f мм; поле: от %+.1f до %+.1f мм; камера: остаток %.2f пикс" % (
        it, np.abs(d[ok]).mean() * mm, np.abs(d[ok]).max() * mm, seg(ROW_VIS, 162), seg(162, 180), seg(180, 212), seg(212, 240), dn * mm, fl.min() * 1e3, fl.max() * 1e3, res))
    if it == NIT: break
    Pr = np.vstack([pts[ok], pn[None]]); r = np.r_[d[ok], dn]; w = np.r_[np.ones(ok.sum()), 3.0]; J = g * basis(Pr)
    A = np.vstack([J * w[:, None], LAM_S * abs(g) * 0.012 * L, LAM_T * abs(g) * 0.012 * np.eye(K)]); b = np.r_[-r * w, -LAM_S * abs(g) * 0.012 * (L @ coef), -LAM_T * abs(g) * 0.012 * coef]
    dc, *_ = np.linalg.lstsq(A, b, rcond=None); coef += 0.7 * dc
    co = co0.copy(); co[:, 1] += field(B_co)
    for v, c in zip(me.vertices, co): v.co = c
    me.update()
fl = field(B_co); print("поле смещений по глубине (плюс — назад), мм, по сетке |x| = 0/18/36/54/72 мм (строки сверху вниз: от −22 до −120 мм от линии глаз):")
for iz, z in enumerate(CZ):
    P_ = np.array([[x, -0.03, z] for x in CX]); print("   z %+4.0f: " % ((z - ze) * 1e3) + "  ".join("%+5.1f" % (v * 1e3) for v in np.clip(basis(P_) @ coef, -DMAX, DMAX)))
print("   строка: d мм | " + "; ".join("%d: %+.1f" % (rows[k], d[k] * mm) for k in range(len(rows)) if not np.isnan(d[k])))
pf, *_r = camera(Q, None); print("проверка: свободное рыскание по опорным точкам ближней половины с новой формой: %.1f°" % np.degrees(pf[5]))
tbi = lambda b_: np.array([b_[0], b_[2], -b_[1]]); G = np.load(S + "nw/views_G.npy"); G[3] = np.stack([tbi(X), tbi(Y), tbi(Z)])
if not os.environ.get("DRY"):
    np.save(S + "nw/views_G.npy", G); np.save(S + "reom/Qc.npy", Q); bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("сохранено: форма, Qc, камера кадра 3 (рыскание %.1f°, тангаж %.1f°, крен %.1f°)" % (np.degrees(YAW), np.degrees(p[0]), np.degrees(p[1])))
