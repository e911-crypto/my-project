"""Совместная подгонка по кадру в повороте (кадр 3): одна форма нижней части лица (плавное поле смещений по глубине Y: симметричная часть
и малая несимметричная) и камера кадра (рыскание, тангаж, крен, масштаб, сдвиг) — сразу под опорные точки ближней половины лица,
видимый дальний контур кожи (ниже дальнего глаза до подбородка, точная маска) и силуэт кончика носа. Вид спереди не меняется
(смещения только по глубине), глаза и лоб не трогаются. python v3_fit2.py -- src.blend dst.blend"""
import bpy, sys, os, json, numpy as np
from scipy.optimize import least_squares
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
DMAX = float(os.environ.get("DMAX", 0.009)); NOSE_U = float(os.environ.get("NOSE_U", 405.2)); SIG_T = float(os.environ.get("SIG_T", 0.004)); SIG_S = float(os.environ.get("SIG_S", 0.0025)); SIG_A = float(os.environ.get("SIG_A", 0.0012))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data
Qc0 = np.load(S + "reom/Qc_fitG.npy"); qi = list(np.load(S + "reom/Qidx.npy")); P478 = np.load(S + "reom/P478.npy"); LM = json.load(open(S + "ref/landmarks.json"))
D = LM["face3.png"]; lm = np.array(D["lm"])[:, :2] * [D["w"], D["h"]]; pp = lm[qi]
left = P478[qi, 0] < P478[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0]).mean(); near = left if wl > wr else ~left
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
def axes(yaw, pit, rol):
    cy, sy = np.cos(yaw), np.sin(yaw); cp, sp = np.cos(pit), np.sin(pit); cr, sr = np.cos(rol), np.sin(rol)
    Z = np.array([sy * cp, -cy * cp, sp]); X0 = np.array([cy, sy, 0.0]); Y0 = np.cross(Z, X0); return X0 * cr + Y0 * sr, -X0 * sr + Y0 * cr, Z
def proj(P, c):
    X, Y, Z = axes(c[5], c[0], c[1]); return np.c_[P @ X * c[2] + c[3], -(P @ Y) * c[2] + c[4]]
sk4 = np.load(S + "ref/seg3_skin.npy"); f = sk4.shape[0] // D["h"]; lab, n = ndi.label(sk4); nose = (lm[1] * f).astype(int); sk4 = lab == lab[nose[1], nose[0]]
ROW_VIS = int(max(lm[145, 1], lm[374, 1])) + 10; rows = np.arange(ROW_VIS, int(lm[152, 1]) - 5, 2)
ph = np.array([(np.nonzero(sk4[v * f:v * f + f].any(0))[0].max() + 0.5) / f for v in rows], float)
ze = Qc0[[qi.index(33), qi.index(263)], 2].mean(); co0 = np.array([v.co[:] for v in me.vertices])
CX = np.array([0.0, 0.018, 0.036, 0.054, 0.072]); CZ = ze + np.array([-0.022, -0.036, -0.050, -0.064, -0.078, -0.092, -0.106, -0.120]); SX, SZ = 0.013, 0.010
cen = np.array([(x, z) for z in CZ for x in CX]); K = len(cen)
def basis(P):
    ax = np.abs(P[:, 0])[:, None]; B = np.exp(-((ax - cen[None, :, 0]) / SX) ** 2 - ((P[:, 2][:, None] - cen[None, :, 1]) / SZ) ** 2)
    msk = (1 - sm(P[:, 2], ze - 0.024, ze - 0.012)) * sm(P[:, 2], ze - 0.150, ze - 0.126) * (1 - sm(np.abs(P[:, 0]), 0.078, 0.096)) * (1 - sm(P[:, 1], 0.015, 0.050))
    Bs = B * msk[:, None]; return np.c_[Bs, Bs * np.tanh(P[:, 0] / 0.010)[:, None]]             # симметричная и несимметричная части
Lr = []
for iz in range(len(CZ)):
    for ix in range(len(CX)):
        k = iz * len(CX) + ix
        if ix + 1 < len(CX): r = np.zeros(K); r[k] = 1; r[k + 1] = -1; Lr.append(r * (3.0 if ix == 0 else 1.0))          # у средней линии поле почти не меняется поперёк: подбородок и нос сохраняют свою форму
        if iz + 1 < len(CZ): r = np.zeros(K); r[k] = 1; r[k + len(CX)] = -1; Lr.append(r)
Lr = np.array(Lr); Z0 = np.zeros_like(Lr)
REG = np.vstack([np.c_[Lr / SIG_S, Z0], np.c_[np.eye(K) / SIG_T, np.zeros((K, K))], np.c_[np.zeros((K, K)), np.eye(K) / SIG_A], np.c_[Z0, Lr / (0.8 * SIG_A)]])
soft = lambda x: DMAX * np.tanh(x / DMAX)
B_co = basis(co0); B_q = basis(Qc0); coef = np.zeros(2 * K)
c0 = least_squares(lambda c: (proj(Qc0[near], c) - pp[near]).ravel(), [0.0, 0.07, 880, lm[1, 0], lm[1, 1], np.radians(-47.0)]).x; cam = c0.copy()
print("исходная камера (только опорные точки ближней половины): рыскание %.1f°, тангаж %.1f°, крен %.1f°" % (np.degrees(c0[5]), np.degrees(c0[0]), np.degrees(c0[1])))
def contour(cam):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg).to_mesh(); E = np.array([v.co[:] for v in ev.vertices]); em = np.zeros(len(E), int)
    for pl in ev.polygons:
        for v in pl.vertices: em[v] = max(em[v], pl.material_index)
    o.evaluated_get(dg).to_mesh_clear()
    F = E[(em == 3) & (E[:, 2] > ze - 0.135) & (E[:, 2] < ze + 0.03) & (E[:, 1] < 0.06)]; uv = proj(F, cam); pts = []; tg = []
    for k, v in enumerate(rows):
        m = np.abs(uv[:, 1] - v) < 1.5
        if m.sum() < 5: continue
        j = np.argmax(uv[m, 0]); pts.append(F[m][j]); tg.append(ph[k])
    nm = (np.abs(F[:, 0]) < 0.016) & (uv[:, 1] > lm[4, 1] - 6) & (uv[:, 1] < lm[4, 1] + 8); jn = np.argmax(np.where(nm, uv[:, 0], -1e9))
    return np.array(pts), np.array(tg), F[jn]
def report(tag, pts, tg, pn):
    d = (proj(pts, cam)[:, 0] - tg) * 1e3 / cam[2]; v = proj(pts, cam)[:, 1]; seg = lambda a_, b_: d[(v >= a_) & (v < b_)].mean(); Q = Qc0.copy(); Q[:, 1] += soft(B_q @ coef); rl = np.linalg.norm(proj(Q[near], cam) - pp[near], axis=1).mean()
    fl = soft(B_co @ coef); print("%s: видимый контур: среднее |%.2f| мм, макс %.2f мм; под глазом %+.1f, у носа %+.1f, у рта %+.1f, подбородок %+.1f; силуэт носа %+.1f мм; опорные точки ближней половины %.2f пикс; рыскание %.1f°; поле от %+.1f до %+.1f мм" % (
        tag, np.abs(d).mean(), np.abs(d).max(), seg(ROW_VIS, 162), seg(162, 180), seg(180, 212), seg(212, 240), (proj(pn[None], cam)[0, 0] - NOSE_U) * 1e3 / cam[2], rl, np.degrees(cam[5]), fl.min() * 1e3, fl.max() * 1e3)); return d, v
for it in range(7):
    pts, tg, pn = contour(cam)
    if it == 0: report("до подгонки", pts, tg, pn)
    Bp = basis(pts); Bn = basis(pn[None]); base_p = soft(Bp @ coef); base_n = soft(Bn @ coef)       # точки контура уже содержат текущее поле: меняется только приращение
    def fun(x):
        cf, c = x[:2 * K], x[2 * K:]; Q = Qc0.copy(); Q[:, 1] += soft(B_q @ cf); P = pts.copy(); P[:, 1] += soft(Bp @ cf) - base_p; Pn = pn.copy(); Pn[1] += float(soft(Bn @ cf)[0] - base_n[0])
        return np.r_[((proj(Q[near], c) - pp[near]) / 1.5).ravel(), (proj(P, c)[:, 0] - tg) / 0.6, (proj(Pn[None], c)[0, 0] - NOSE_U) / 0.5, REG @ cf]
    r = least_squares(fun, np.r_[coef, cam], x_scale=np.r_[np.full(2 * K, 0.003), 0.02, 0.02, 10, 2, 2, 0.02]); coef, cam = r.x[:2 * K], r.x[2 * K:]
    co = co0.copy(); co[:, 1] += soft(B_co @ coef)
    for v, c in zip(me.vertices, co): v.co = c
    me.update()
pts, tg, pn = contour(cam); d, v = report("после подгонки", pts, tg, pn)
print("камера: рыскание %.1f°, тангаж %.1f°, крен %.1f°, масштаб %.1f" % (np.degrees(cam[5]), np.degrees(cam[0]), np.degrees(cam[1]), cam[2]))
for nm_, off in (("симметричная часть", 0), ("несимметричная часть (дальняя сторона +, ближняя −)", K)):
    print("поле по глубине, мм (плюс — назад), %s; столбцы |x| = 0/18/36/54/72 мм, строки — от −22 до −120 мм от линии глаз:" % nm_)
    for iz, z in enumerate(CZ):
        P_ = np.array([[x if x > 0 else 1e-4, -0.03, z] for x in CX]); Bb = basis(P_); cf = np.zeros(2 * K); cf[off:off + K] = coef[off:off + K]; print("   z %+4.0f: " % ((z - ze) * 1e3) + "  ".join("%+5.1f" % (x * 1e3) for x in Bb @ cf))
print("   по строкам, мм: " + "; ".join("%d: %+.1f" % (v[k], d[k]) for k in range(len(d))))
if not os.environ.get("DRY"):
    X, Y, Z = axes(cam[5], cam[0], cam[1]); tbi = lambda b_: np.array([b_[0], b_[2], -b_[1]]); G = np.load(S + "nw/views_G.npy"); G[3] = np.stack([tbi(X), tbi(Y), tbi(Z)]); np.save(S + "nw/views_G.npy", G)
    Q = Qc0.copy(); Q[:, 1] += soft(B_q @ coef); np.save(S + "reom/Qc.npy", Q); bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("сохранено: форма, Qc, камера кадра 3")
