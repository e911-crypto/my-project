"""Форма черепа по изображениям ИИ без волос: для каждого кадра с разметкой лица подбирается камера (поворот, масштаб, сдвиг) по опорным
точкам лица, силуэт головы модели сравнивается с силуэтом на изображении выше линии бровей (макушка, затылок, бока черепа).
Подгонка (проходов > 0): вершины черепа (лицо ниже линии роста волос не трогается) сдвигаются по нормали плавным полем.
python skull_fit.py -- src.blend dst.blend [проходов=0]"""
import bpy, sys, os, json, numpy as np, cv2
from scipy.optimize import least_squares
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; NIT = int(a[2]) if len(a) > 2 else 0
VIEWS = os.environ.get("VIEWS", "bprofR,b4panelA_3,bprofL,b4panelA_0,b4panelB_2,b34L,b3panel_0").split(",")
LM = json.load(open(S + "ref3/landmarks.json")); Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy"))
OVAL = {10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109}
use = np.array([k not in OVAL for k in qi])
def axes(yaw, pit, rol):
    cy, sy = np.cos(yaw), np.sin(yaw); cp, sp = np.cos(pit), np.sin(pit); cr, sr = np.cos(rol), np.sin(rol)
    Z = np.array([sy * cp, -cy * cp, sp]); X0 = np.array([cy, sy, 0.0]); Y0 = np.cross(Z, X0); return X0 * cr + Y0 * sr, -X0 * sr + Y0 * cr, Z
def proj(P, c): X, Y, Z = axes(c[0], c[1], c[2]); return np.c_[P @ X * c[3] + c[4], -(P @ Y) * c[3] + c[5]]
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data
def evaluated():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
    E = np.array([v.co[:] for v in ev.vertices]); T = np.array([t.vertices[:] for t in ev.loop_triangles]); tm = np.array([t.material_index for t in ev.loop_triangles]); o.evaluated_get(dg).to_mesh_clear(); return E, T, tm
cams = {}; masks = {}
for n in VIEWS:
    D = LM[n + ".png"]; W_, H_ = D["w"], D["h"]; lm = np.array(D["lm"])[:, :2] * [W_, H_]; pp = lm[qi]
    best = None
    for y0 in np.radians(np.arange(-80, 81, 20)):
        r = least_squares(lambda c: (proj(Qc[use], c) - pp[use]).ravel(), [y0, 0.0, 0.0, W_ * 4.0, lm[1, 0], lm[1, 1]], loss="soft_l1", f_scale=3.0)
        if best is None or r.cost < best.cost: best = r
    c = best.x; res = np.linalg.norm(proj(Qc[use], c) - pp[use], axis=1); cams[n] = c
    masks[n] = np.load(S + "ref3/mask_%s.npy" % n)          # маска человека: сеть сегментации + уточнение края (seg.py + GrabCut)
    print("%s: камера — рыскание %+.1f°, тангаж %+.1f°, крен %+.1f°, %.2f мм/пикс; остаток опорных точек %.2f мм (медиана %.2f)" % (n, (np.degrees(c[0]) + 180) % 360 - 180, (np.degrees(c[1]) + 180) % 360 - 180, (np.degrees(c[2]) + 180) % 360 - 180, 1e3 / c[3], res.mean() * 1e3 / c[3], np.median(res) * 1e3 / c[3]))
ze = Qc[[qi.index(33), qi.index(263)], 2].mean(); zbrow = Qc[[qi.index(105), qi.index(334)], 2].mean()
def measure(E, T, tm, n, verbose=True, dbg=None):
    c = cams[n]; D = LM[n + ".png"]; W_, H_ = D["w"], D["h"]; uv = proj(E, c); mmpx = 1e3 / c[3]
    hm = Image.new("L", (W_, H_), 0); dr = ImageDraw.Draw(hm)
    for t in T[tm >= 3]: dr.polygon([tuple(uv[i]) for i in t], fill=255)
    mm_ = np.asarray(hm) > 0; im_ = masks[n]
    # зона сравнения: всё, что выше уровня бровей (по высоте головы модели), в пределах головы
    hv = E[:, 2] > zbrow + 0.005; uh = uv[hv]; roi = np.zeros((H_, W_), bool); x0, x1 = int(uh[:, 0].min()) - 80, int(uh[:, 0].max()) + 80; y0 = max(0, int(uh[:, 1].min()) - 120)
    # по каждому столбцу/строке: строка уровня бровей модели в этом кадре — прямая через проекции точек бровей
    pb = proj(Qc[[qi.index(105), qi.index(334)]], c); yb = np.interp(np.arange(W_), sorted(pb[:, 0]), pb[np.argsort(pb[:, 0]), 1])
    yy = np.arange(H_)[:, None]; roi = (yy < yb[None, :] - 0.010 * c[3]) & (yy >= y0); roi[:, :max(0, x0)] = False; roi[:, min(W_, x1):] = False
    em = mm_ ^ ndi.binary_erosion(mm_); ei = im_ ^ ndi.binary_erosion(im_); sd_i = ndi.distance_transform_edt(~im_) - ndi.distance_transform_edt(im_)
    pts = np.argwhere(em & roi); d = sd_i[pts[:, 0], pts[:, 1]] * mmpx
    if verbose and len(d): print("   %s: контур черепа модели относительно изображения (плюс — модель шире/выше), мм: среднее %+.2f, |%.2f|, p95 %.1f; точек %d" % (n, d.mean(), np.abs(d).mean(), np.percentile(np.abs(d), 95), len(d)))
    if dbg:
        img = np.asarray(Image.open(S + "ref3/%s.png" % n).convert("RGB")).copy(); img[ei & roi] = (0, 255, 255); img[em & roi] = (255, 0, 0); Image.fromarray(img).save(dbg)
    return pts, d
E, T, tm = evaluated()
for n in VIEWS: measure(E, T, tm, n, dbg=S + "ref3/skull_%s.png" % n if os.environ.get("DBG") else None)
# ---------------- подгонка: поле сдвигов по нормали на черепе (сферические функции до 3-го порядка по направлению от центра головы)
if NIT > 0:
    sys.path.insert(0, S + "work"); import reomlib as RL
    co0 = np.array([v.co[:] for v in me.vertices]); n = len(co0); mi = np.zeros(n, int)
    for p in me.polygons:
        for v in p.vertices: mi[v] = max(mi[v], p.material_index)
    ew = np.zeros(n)
    for nm_, (i_, w_) in RL.weights().items():
        if nm_.startswith("DEF-ear"): ew[i_] += w_
    hv = co0[(mi == 3) & (co0[:, 2] > zbrow)]; C0 = np.array([0.0, float(np.median(hv[:, 1])), zbrow - 0.01])          # центр головы
    def sm_(x, a_, b_): t = np.clip((x - a_) / (b_ - a_), 0, 1); return t * t * (3 - 2 * t)
    def crwt(P):                                             # 1 — череп (выше бровей, сзади — до затылка), 0 — лицо, уши, шея
        d = P - C0; front = sm_(-d[:, 1] / (np.linalg.norm(d[:, :2], axis=1) + 1e-9), 0.55, 0.85)          # передняя часть (лоб, лицо)
        up = sm_(P[:, 2], zbrow + 0.005, zbrow + 0.030); back = sm_(P[:, 2], zbrow - 0.080, zbrow - 0.040) * (1 - front)
        return np.clip(np.maximum(up, back), 0, 1) * (1 - 0.0 * front)
    def basis(P):
        d = P - C0; u = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9); x, y, z = u[:, 0], u[:, 1], u[:, 2]
        return np.stack([np.ones_like(x), x, y, z, x * y, y * z, x * z, x * x - y * y, 3 * z * z - 1, x * (x * x - 3 * y * y), y * (3 * x * x - y * y), z * (x * x - y * y), x * y * z, x * (5 * z * z - 1), y * (5 * z * z - 1), z * (5 * z * z - 3)], 1)
    wv = crwt(co0) * (mi >= 3) * (1 - np.clip(ew * 3, 0, 1)); B0 = basis(co0) * wv[:, None]; coef = np.zeros(B0.shape[1])
    me.update(); nrm0 = np.array([v.normal[:] for v in me.vertices])
    VFIT = os.environ.get("VFIT", "bprofR,b4panelA_3,bprofL,b4panelA_0,b4panelB_2").split(",")
    for it in range(NIT):
        E, T, tm = evaluated(); rows = []; rhs = []
        from scipy.spatial import cKDTree
        cs = co0 + nrm0 * (B0 @ coef)[:, None]
        for n_ in VFIT:
            c = cams[n_]; pts, d = measure(E, T, tm, n_, verbose=True); uvv = proj(cs, c); sel = np.nonzero(wv > 0.05)[0]
            if not len(pts): continue
            tr = cKDTree(uvv[sel]); dd, j = tr.query(pts[:, ::-1].astype(float)); ok = dd < 6; vi = sel[j[ok]]
            X, Y, Z = axes(c[0], c[1], c[2]); n2 = np.c_[nrm0[vi] @ X, -(nrm0[vi] @ Y)]; g = np.linalg.norm(n2, axis=1); okk = g > 0.3
            rows.append(B0[vi[okk]] * (1e3 * g[okk])[:, None]); rhs.append(-d[ok][okk])          # сдвиг силуэта, мм, на 1 м сдвига по нормали
        A = np.vstack(rows); b = np.concatenate(rhs); lam = float(os.environ.get("LAM", 3.0)); wsc = np.sqrt(len(b) / 2000.0)
        reg = np.diag([0.2] + [1.0] * 3 + [2.0] * 5 + [4.0] * 7) * lam * 1e3 * wsc
        dc = np.linalg.lstsq(np.vstack([A, reg]), np.r_[b, -reg @ coef], rcond=None)[0]; coef = coef + 0.8 * dc
        disp = B0 @ coef; co = co0 + nrm0 * disp[:, None]
        for v, c_ in zip(me.vertices, co): v.co = c_
        me.update(); print("проход %d: сдвиг черепа по нормали от %+.1f до %+.1f мм (среднее по черепу %+.1f)" % (it, disp.min() * 1e3, disp.max() * 1e3, disp[wv > 0.5].mean() * 1e3))
    E, T, tm = evaluated(); print("итог:")
    for n_ in VIEWS: measure(E, T, tm, n_, dbg=S + "ref3/skullfit_%s.png" % n_ if os.environ.get("DBG") else None)
    bpy.ops.wm.save_as_mainfile(filepath=a[1])
