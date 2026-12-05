"""Какой угол поворота головы на кадре 3 согласует дальний контур лица модели с изображением: для каждого угла камера
подгоняется по ближней половине разметки, затем правый (дальний) край кожи лица модели сравнивается с краем кожи на изображении."""
import bpy, sys, json, numpy as np
from scipy.optimize import least_squares
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "reom/fitH.blend"); o = bpy.data.objects["cm_reom"]
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); co = np.array([v.co[:] for v in ev.vertices]); mi = np.zeros(len(co), int)
for p in ev.polygons:
    for v in p.vertices: mi[v] = max(mi[v], p.material_index)
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); P478 = np.load(S + "reom/P478.npy"); LM = json.load(open(S + "ref/landmarks.json"))
D = LM["face3.png"]; lm = np.array(D["lm"])[:, :2] * [D["w"], D["h"]]; pp = lm[qi]
left = P478[qi, 0] < P478[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0]).mean(); near = left if wl > wr else ~left
ze = Qc[[qi.index(33), qi.index(263)], 2].mean(); face = co[(mi == 3) & (co[:, 2] > ze - 0.125) & (co[:, 2] < ze + 0.075) & (co[:, 1] < 0.06)]
sk = np.load(S + "ref/seg3_skin.npy"); f = sk.shape[0] // D["h"]; lab, n = ndi.label(sk); nose = (lm[1] * f).astype(int); sk = (lab == lab[nose[1], nose[0]])[::f, ::f]
def axes(yaw, pit, rol):
    cy, sy = np.cos(yaw), np.sin(yaw); cp, sp = np.cos(pit), np.sin(pit); cr, sr = np.cos(rol), np.sin(rol)
    Z = np.array([sy * cp, -cy * cp, sp]); X0 = np.array([cy, sy, 0.0]); Y0 = np.cross(Z, X0); return X0 * cr + Y0 * sr, -X0 * sr + Y0 * cr, Z
def proj(yaw, p, Q): X, Y, Z = axes(yaw, p[0], p[1]); return np.c_[Q @ X * p[2] + p[3], -(Q @ Y) * p[2] + p[4]]
rows = np.arange(int(lm[105, 1]) - 8, int(lm[152, 1]) - 4, 3)          # от бровей до подбородка
print("рыскание | остаток по ближней половине, пикс | дальний край кожи: модель − изображение, мм (среднее по строкам; у глаз; у носа; у рта) | тангаж, крен")
for yd in (-44, -47.8, -51, -54, -57, -60, -63, -66):
    yaw = np.radians(yd); r = least_squares(lambda p: (proj(yaw, p, Qc[near]) - pp[near]).ravel(), [0.03, 0.06, 880, lm[1, 0], lm[1, 1]]); p = r.x
    uv = proj(yaw, p, face); mm = 1e3 / p[2]; d = []
    for v in rows:
        m = np.abs(uv[:, 1] - v) < 2.0; cs = np.nonzero(sk[v])[0]
        if m.sum() < 5 or len(cs) < 10: d.append(np.nan); continue
        d.append((uv[m, 0].max() - cs.max()) * mm)
    d = np.array(d); seg = lambda a, b: np.nanmean(d[(rows >= a) & (rows < b)])
    print("%6.1f° | %.2f | %+5.1f ; %+5.1f ; %+5.1f ; %+5.1f | %.1f°, %.1f°" % (yd, np.abs(r.fun).reshape(-1, 2).__pow__(2).sum(1).__pow__(.5).mean(), np.nanmean(d), seg(lm[159, 1] - 8, lm[145, 1] + 8), seg(lm[195, 1], lm[2, 1]), seg(lm[13, 1] - 6, lm[14, 1] + 8), np.degrees(p[0]), np.degrees(p[1])))
