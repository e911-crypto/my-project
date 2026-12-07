"""Глазное яблоко — как у человека: в кадре оно доходит до наружного уголка разреза (сдвиг к виску на D px так, чтобы силуэт белка
перекрывал наружный уголок на MARG px), а радужка остаётся точно на месте (яблоко доворачивается вокруг нового центра — глаза чуть
сведены, как при взгляде в камеру). Печать: сдвиг, поворот, смещение центра радужки и её формы в кадре. python globe_shift.py -- in out"""
import bpy, sys, os, json, numpy as np
from mathutils import Matrix, Vector
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
mats = {i: m.name.split(".")[0] for i, m in enumerate(me.materials) if m}
ev = np.zeros(len(C), bool); sv = np.zeros(len(C), bool); iv = np.zeros(len(C), bool)
for p in me.polygons:
    nm = mats.get(p.material_index, "")
    if nm in ("ny_sclera", "ny_iris", "ny_pupil"): ev[list(p.vertices)] = True
    if nm == "ny_sclera": sv[list(p.vertices)] = True
    if nm in ("ny_iris",): iv[list(p.vertices)] = True
DPX = {"-1": E("DR", 8.8) + E("MARG", 1.2), "1": E("DL", 7.3) + E("MARG", 1.2)}
for key in ("-1", "1"):
    sg = int(key); side = sg * C[:, 0] > 0; Sc = C[sv & side]; Am = np.c_[2 * Sc, np.ones(len(Sc))]; x_, *_ = np.linalg.lstsq(Am, (Sc ** 2).sum(1), rcond=None); c = x_[:3]
    pv = ev & ~sv & side; Pi0 = proj(C[iv & side]); P0c = proj(C[pv]).mean(0); I = C[pv].mean(0); C0s = C.copy()
    T = rgt * (sg * DPX[key]) / s; c2 = c + T                              # к виску: её правый — влево в кадре (−x), левый — вправо
    tgt = I.copy()
    for it in range(8):                                                    # доворот: центр радужки+зрачка в кадре — на прежнем месте
        d0 = (I - c) / np.linalg.norm(I - c); d1 = (tgt - c2) / np.linalg.norm(tgt - c2)
        ax = np.cross(d0, d1); ang = np.arcsin(np.clip(np.linalg.norm(ax), -1, 1)); Q = np.array(Matrix.Rotation(ang, 3, Vector(ax / (np.linalg.norm(ax) + 1e-12))))
        Cm = c2 + (C0s[ev & side] - c) @ Q.T; Ctmp = C0s.copy(); Ctmp[ev & side] = Cm; err = proj(Ctmp[pv]).mean(0) - P0c
        if np.linalg.norm(err) < 0.01: break
        tgt = tgt - (err[0] * rgt + err[1] * dn) / s
    C[ev & side] = Cm
    n = Q @ d0; h = rgt - n * (n @ rgt); h /= np.linalg.norm(h); Ic = C[pv].mean(0)  # радужка в своей плоскости — ширина как была
    def width(P): return np.ptp((P - Ic) @ rgt) * s
    k = width(C0s[pv]) / width(C[pv]); d_ = (C[pv] - Ic) @ h; C[pv] = C[pv] + np.outer(d_ * (k - 1), h); prof_err = np.zeros(1)
    Pi1 = proj(C[iv & side]); I_err = proj(C[pv]).mean(0) - P0c; print("   край радужки: отклонение по направлениям сред %.2f px, макс %.2f px" % (np.abs(prof_err).mean(), np.abs(prof_err).max()))
    def axes(P): P = P - P.mean(0); w, _ = np.linalg.eigh(P.T @ P / len(P)); return np.sqrt(w) * 2
    print("глаз %s: сдвиг к виску %.1f px (%.2f мм), доворот %.1f°, ширина радужки ×%.3f; центр радужки сместился на %.3f px; оси радужки было %s, стало %s px" % (
        "её правый" if sg < 0 else "её левый", DPX[key], DPX[key] / s * 1e3, np.degrees(ang), k, np.linalg.norm(I_err), np.round(axes(Pi0), 2), np.round(axes(Pi1), 2)))
me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
