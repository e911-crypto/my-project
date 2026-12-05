"""Проверка камеры кадра 3: для каждого рыскания — подгонка (тангаж, крен, масштаб, сдвиг) по видимым опорным точкам (ближняя половина + средняя линия),
остатки и расхождение видимого дальнего контура кожи (ниже глаза до подбородка) по точной маске. python yaw_scan2.py -- model.blend"""
import bpy, sys, json, numpy as np
from scipy.optimize import least_squares
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); P478 = np.load(S + "reom/P478.npy"); LM = json.load(open(S + "ref/landmarks.json"))
D = LM["face3.png"]; lm = np.array(D["lm"])[:, :2] * [D["w"], D["h"]]; pp = lm[qi]
left = P478[qi, 0] < P478[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0]).mean(); near = left if wl > wr else ~left
sgn = -1.0 if Qc[near, 0].mean() < 0 else 1.0; mid = np.abs(Qc[:, 0]) < 0.006; vis = near | mid
def axes(yaw, pit, rol):
    cy, sy = np.cos(yaw), np.sin(yaw); cp, sp = np.cos(pit), np.sin(pit); cr, sr = np.cos(rol), np.sin(rol)
    Z = np.array([sy * cp, -cy * cp, sp]); X0 = np.array([cy, sy, 0.0]); Y0 = np.cross(Z, X0); return X0 * cr + Y0 * sr, -X0 * sr + Y0 * cr, Z
sk = np.load(S + "ref/seg3_skin.npy"); f = sk.shape[0] // D["h"]; lab, n = ndi.label(sk); nose = (lm[1] * f).astype(int); sk = (lab == lab[nose[1], nose[0]])[::f, ::f]
ROW_VIS = int(max(lm[145, 1], lm[374, 1])) + 10; rows = np.arange(ROW_VIS, int(lm[152, 1]) - 10, 2); ph = np.array([np.nonzero(sk[v])[0].max() for v in rows], float)
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); E = np.array([v.co[:] for v in ev.vertices]); em = np.zeros(len(E), int)
for pl in ev.polygons:
    for v in pl.vertices: em[v] = max(em[v], pl.material_index)
ze = Qc[[qi.index(33), qi.index(263)], 2].mean(); Fc = E[(em == 3) & (E[:, 2] > ze - 0.125) & (E[:, 2] < ze + 0.075) & (E[:, 1] < 0.06)]
def run(yaw, sel, free_yaw=False):
    def fun(p):
        X, Y, Z = axes(p[5] if free_yaw else yaw, p[0], p[1]); return (np.c_[Qc[sel] @ X * p[2] + p[3], -(Qc[sel] @ Y) * p[2] + p[4]] - pp[sel]).ravel()
    r = least_squares(fun, [0.0, 0.07, 880, lm[1, 0], lm[1, 1]] + ([yaw] if free_yaw else [])); p = r.x; y_ = p[5] if free_yaw else yaw
    X, Y, Z = axes(y_, p[0], p[1]); mm = 1e3 / p[2]; pr = np.c_[Qc @ X * p[2] + p[3], -(Qc @ Y) * p[2] + p[4]]; res = np.linalg.norm(pr - pp, axis=1) * mm
    uv = np.c_[Fc @ X * p[2] + p[3], -(Fc @ Y) * p[2] + p[4]]; d = []; nose_rows = 0
    for k, v in enumerate(rows):
        m = np.abs(uv[:, 1] - v) < 1.5
        if m.sum() < 5: continue
        j = np.argmax(uv[m, 0]); d.append((uv[m, 0][j] - ph[k]) * mm); nose_rows += abs(Fc[m][j, 0]) < 0.022
    d = np.array(d)
    print("рыскание %.1f°: тангаж %+.1f°, крен %+.1f°, масштаб %.1f пикс/м; остаток точек: ближние %.2f мм, средняя линия %.2f мм; видимый контур: среднее %+.2f, |%.2f|, макс %.1f мм; строк, где контур даёт нос: %d из %d" % (
        np.degrees(y_), np.degrees(p[0]), np.degrees(p[1]), p[2], res[near].mean(), res[mid].mean(), d.mean(), np.abs(d).mean(), np.abs(d).max(), nose_rows, len(d)))
print("— подгонка по ближней половине (как сейчас):")
for yw in (-45, -47, -49, -51, -53): run(np.radians(yw), near)
print("— подгонка по ближней половине + средняя линия:")
for yw in (-45, -47, -49, -51, -53): run(np.radians(yw), vis)
print("— свободное рыскание:"); run(np.radians(-49), near, True); run(np.radians(-49), vis, True)
