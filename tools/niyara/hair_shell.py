"""Причёска Нияры «как лицо»: объёмная оболочка по силуэту изображения, на которую попиксельно переносятся волосы
с изображений — анфас (кадр 0) и сторона с открытым ухом (кадр 3). Прозрачность оболочки — маска волос изображения:
край волос у лица, пробор и контур совпадают с изображением в его ракурсе. Невидимые на кадрах участки (затылок) —
продолжение рисунка прядей тем же цветом. Оболочка выталкивается из головы (зазор проверяется).
python hair_shell.py -- src.blend dst.blend"""
import bpy, bmesh, sys, os, math, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for nm in ("hair", "hair_t", "hair_strands", "scalp_cap"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
o = bpy.data.objects["cm_reom"]
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
co = np.array([v.co[:] for v in ev.vertices]); tri = np.array([t.vertices[:] for t in ev.loop_triangles]); tmat = np.array([t.material_index for t in ev.loop_triangles])
skin_t = tri[tmat >= 3]; bvh = BVHTree.FromPolygons(co.tolist(), skin_t.tolist())
ZE = float(co[np.unique(tri[tmat <= 2])][:, 2].mean()); hd = co[np.unique(tri[tmat == 3])]; up = hd[hd[:, 2] > ZE + 0.03]; CY = float((up[:, 1].min() + up[:, 1].max()) / 2)
def sm(x, a_, b_): t = np.clip((x - a_) / (b_ - a_), 0, 1); return t * t * (3 - 2 * t)
TILT = math.radians(float(os.environ.get("TILT", 11.0))); TT = math.tan(TILT); ZREF = 0.02
# ---------------- камеры изображений: аффинная проекция «точка модели → пиксель изображения (×4)» по опорным точкам лица
Qc = np.load(S + "reom/Qc.npy"); qi = np.load(S + "reom/Qidx.npy"); P478 = np.load(S + "reom/P478.npy"); LM = json.load(open(S + "ref/landmarks.json")); GV = np.load(S + "nw/views_G.npy")
tb = lambda v: np.array([v[0], -v[2], v[1]])
# наклон головы на кадрах разный (анфас — вперёд, поворот — ровно): волосы свисают по отвесу, поэтому форма одна, а «свес» у каждого кадра свой
_p0 = math.asin(float(tb(GV[0][2])[2])); _p3 = math.asin(float(tb(GV[3][2])[2]))
if "TILT" not in os.environ: TILT = _p0 - _p3; TT = math.tan(TILT)
TT3 = 0.0; print("наклон головы: анфас %.1f°, поворот %.1f°; свес волос для анфаса %.1f°, для поворота 0°" % (math.degrees(_p0), math.degrees(_p3), math.degrees(TILT)))
def camera(vi):
    D = LM["face%d.png" % vi]; lm = np.array(D["lm"])[:, :2] * [D["w"] * 4, D["h"] * 4]; pp = lm[qi]; w = np.ones(len(qi))
    if vi == 3:
        left = P478[qi, 0] < P478[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0]).mean(); w = (left if wl > wr else ~left).astype(float)
    Aw = np.c_[Qc, np.ones(len(Qc))] * w[:, None]; A, *_ = np.linalg.lstsq(Aw, pp * w[:, None], rcond=None)
    if vi == 3:                                                # кадр в повороте: та же камера, которой он снимается (уточнённый поворот) + совмещение по ближней половине лица
        Xg, Yg = tb(GV[3][0]), tb(GV[3][1]); rp_ = np.c_[Qc @ Xg, -(Qc @ Yg)]; Mg, *_ = np.linalg.lstsq(np.c_[rp_, np.ones(len(rp_))] * w[:, None], pp * w[:, None], rcond=None)
        A = np.vstack([np.c_[Xg, -Yg] @ Mg[:2], Mg[2]])
    res = np.linalg.norm((np.c_[Qc, np.ones(len(Qc))] @ A - pp)[w > 0], axis=1)
    img = Image.open(S + "ref/face%d.png" % vi).convert("RGB"); img = np.asarray(img.resize((img.width * 4, img.height * 4), Image.LANCZOS)).astype(np.float32) / 255
    hm = np.load(S + "ref/seg%d_hair.npy" % vi); hm = ndi.binary_opening(hm, iterations=2); lab, n = ndi.label(hm); hm = lab == (1 + np.argmax(ndi.sum(hm, lab, range(1, n + 1))))
    mmpx = np.linalg.norm(Qc[list(qi).index(263)] - Qc[list(qi).index(33)]) / np.linalg.norm(lm[263] - lm[33])
    print("камера кадра %d: остаток привязки %.2f пикс. (×4) = %.2f мм" % (vi, res.mean(), res.mean() * mmpx * 1e3))
    pr = np.load(S + "ref/seg%d_prob.npy" % vi).astype(np.float32); bg = pr[0] > 0.5
    lumi = img @ np.array([0.3, 0.59, 0.11]); skn = np.load(S + "ref/seg%d_skin.npy" % vi)
    din = ndi.distance_transform_edt(hm); dout = ndi.distance_transform_edt(~hm); bandm = (din < 12) & (dout < 9)
    Lh = ndi.gaussian_filter(np.where(hm & (din > 14), lumi, 0), 12) / np.maximum(ndi.gaussian_filter((hm & (din > 14)).astype(np.float32), 12), 1e-3)
    Ls = ndi.gaussian_filter(np.where(skn & (dout > 14), lumi, 0), 12) / np.maximum(ndi.gaussian_filter((skn & (dout > 14)).astype(np.float32), 12), 1e-3)
    matte = np.clip((Ls - lumi) / np.maximum(Ls - Lh, 0.08), 0, 1); okb = bandm & (Ls > Lh + 0.1) & ndi.binary_dilation(skn, iterations=16)
    soft_hair = hm.astype(np.float32)                                         # край волос — по маске сегментации (без «матирования» по яркости: оно давало обрывки)
    labs, nl = ndi.label(soft_hair > 0.4); keep = np.unique(labs[hm]); soft_hair = np.where(np.isin(labs, keep[keep > 0]), soft_hair, 0.0)      # отдельные тёмные штрихи (ресницы, брови) — не волосы
    yy_, xx_ = np.ogrid[-10:11, -10:11]; soft_hair = ndi.binary_closing(soft_hair > 0.5, structure=(xx_ ** 2 + yy_ ** 2 <= 100)).astype(np.float32)      # тонкий вырез у пробора закрыт (≈2,5 мм)
    soft_hair = ndi.gaussian_filter(soft_hair, 5.0)                           # мягкий край (≈1,3 мм), как линия роста на изображении
    cut = (1 - soft_hair) * (1 - 0.0 * ndi.gaussian_filter(bg.astype(np.float32), 2.0))          # «не волосы и не фон»; у кожи край мягкий, по яркости прядей
    cloth = ndi.gaussian_filter(ndi.binary_dilation(pr.argmax(0) >= 4, iterations=6).astype(np.float32), 3.0)          # одежда на изображении: за ней волос не видно — «нет данных», а не «волос нет»
    return dict(A=A, img=img, hair=hm, cut=cut, cloth=cloth, dskin=(ndi.distance_transform_edt(~skn) * mmpx).astype(np.float32), soft=ndi.gaussian_filter(hm.astype(np.float32), 2.0), Z=tb(GV[vi][2]), X=tb(GV[vi][0]), Y=tb(GV[vi][1]), mmpx=mmpx)
C0, C3 = camera(0), camera(3)
def proj(C, P): uv = np.c_[P, np.ones(len(P))] @ C["A"]; return uv[:, 0], uv[:, 1]
def sample(img, u, v):
    H, W = img.shape[:2]; ok = (u >= 0) & (u < W - 1) & (v >= 0) & (v < H - 1); uu = np.clip(u, 0, W - 1.001); vv = np.clip(v, 0, H - 1.001)
    if img.ndim == 2: return ndi.map_coordinates(img, [vv, uu], order=1), ok
    return np.stack([ndi.map_coordinates(img[..., k], [vv, uu], order=1) for k in range(3)], -1), ok
# ---------------- огибающая по силуэту кадра 0 (ширина слева/справа по высоте) с учётом наклона головы на кадре
A0 = C0["A"]; hm0 = C0["hair"]; rows = np.nonzero(hm0.any(1))[0]; sil = []
M2 = A0[[0, 2], :].T                                       # (x, z) → (u, v) при фиксированной глубине y
for v in rows[::2]:
    cs = np.nonzero(hm0[v])[0]; ucen_ = float(np.array([0.0, CY, ZE, 1.0]) @ A0[:, 0])
    for u in ([cs.min()] if (cs < ucen_).sum() >= 48 else []) + ([cs.max()] if (cs >= ucen_).sum() >= 48 else []):
        yt = CY + 0.012
        for _ in range(4):
            xz = np.linalg.solve(M2, np.array([u, v]) - A0[1] * yt - A0[3]); yt = CY + 0.012 - TT * max(0.0, ZREF - (xz[1] - ZE))
        sil.append((xz[0], xz[1] - ZE))
sil = np.array(sil); zg = np.arange(-0.16, 0.17, 0.004)
def table(side):
    out = np.full(len(zg), np.nan)
    for k, z in enumerate(zg):
        m = np.abs(sil[:, 1] - z) < 0.004; xs = sil[m, 0] * side
        if m.sum() > 2: out[k] = np.percentile(xs, 90)
    ok = ~np.isnan(out); out = np.interp(zg, zg[ok], out[ok]); out[zg > zg[ok][-1]] = out[ok][-1]
    return ndi.uniform_filter1d(out, 3)
A_R, A_L = table(1.0), table(-1.0); ZTOPH = float(sil[:, 1].max()); zendR = float(sil[sil[:, 0] > 0.05, 1].min()); zendL = float(sil[sil[:, 0] < -0.05, 1].min())
print("силуэт с изображения: верх +%.0f мм, низ слева %.0f / справа %.0f мм от линии глаз; ширина слева %.0f / справа %.0f мм" % (ZTOPH * 1e3, zendL * 1e3, zendR * 1e3, A_L.max() * 1e3, A_R.max() * 1e3))
# ---- кадр в повороте: левый и правый край силуэта волос на нём дают глубину причёски назад и вынос пряди вперёд на дальней стороне
A3_ = C3["A"]; hm3 = C3["hair"]; gn3 = float(np.linalg.norm(A3_[:2, 0])); n3 = A3_[:2, 0] / gn3; q_ = 2.3 / 1.3; TH_N = math.atan2(n3[0], -n3[1])
B_back = np.full(len(zg), np.nan); H_R = np.full(len(zg), np.nan)
for k, z in enumerate(zg):
    ax_ = np.array([0.0, CY - TT3 * max(0.0, ZREF - z), ZE + z, 1.0]); u_ax = float(ax_ @ A3_[:, 0]); v_ax = int(round(float(ax_ @ A3_[:, 1])))
    if not (4 <= v_ax < hm3.shape[0] - 5): continue
    cs = np.nonzero(hm3[v_ax - 4:v_ax + 5].any(0))[0]
    if len(cs) < 10: continue
    if cs.min() > 6:                                         # левый край не обрезан рамкой кадра: глубина назад (сторона уха, назад)
        hl = (u_ax - cs.min()) / gn3; val = hl ** q_ - (np.interp(z, zg, A_L) * abs(n3[0])) ** q_
        if val > 0: B_back[k] = (val / abs(n3[1]) ** q_) ** (1 / q_)
    if cs.max() < hm3.shape[1] - 7: H_R[k] = (cs.max() - u_ax) / gn3   # правый край: вынос волос на дальней стороне вперёд-вбок
def _fill(t, lo, hi, fb):
    ok = ~np.isnan(t)
    if ok.sum() < 5: return fb
    t = np.interp(zg, zg[ok], t[ok]); t = ndi.gaussian_filter1d(t, 3.0); return np.clip(t, lo, hi)
Am_ = np.maximum(0.5 * (A_R + A_L), 2e-3); nb3 = int((~np.isnan(B_back)).sum()); B_back = _fill(B_back, 0.75 * Am_, 1.7 * Am_, 1.16 * Am_)
print("кадр в повороте: глубина причёски назад измерена на %d уровнях из %d; отношение к полуширине: средн. %.2f (было принято 1.16)" % (nb3, len(zg), float((B_back / Am_).mean())))
def renv(th, z):
    k = sm(np.sin(th), -0.3, 0.3); A = np.maximum(np.interp(z, zg, A_L) * (1 - k) + np.interp(z, zg, A_R) * k, 2e-3); Am = np.maximum(0.5 * (np.interp(z, zg, A_R) + np.interp(z, zg, A_L)), 2e-3)
    Bk = np.where(np.cos(th) > 0, np.interp(z, zg, B_front) if 'B_front' in globals() else A * 0.93, np.interp(z, zg, B_back)); p = 2.3; return 1.0 / ((np.abs(np.sin(th)) / A) ** p + (np.abs(np.cos(th)) / Bk) ** p) ** (1 / p)
# ---------------- сетка оболочки: азимут × высота (+ подворот низа внутрь)
NT, NZ, NL = 192, 96, 6; th = np.linspace(-math.pi, math.pi, NT, endpoint=False); tt = np.linspace(0, 1, NZ)
kside = sm(np.sin(th), -0.5, 0.5); wback = sm(-np.cos(th), 0.2, 0.8); zendB = min(zendL, zendR) + 0.004          # низ: боковые пряди (по анфасу) и задняя часть (по кадру в повороте) — отдельно
zend = (zendL * (1 - kside) + zendR * kside - 0.012 * sm(np.abs(np.sin(th)), 0.5, 0.9)) * (1 - wback) + zendB * wback
V = np.zeros((NZ + NL, NT, 3)); axis = np.array([0.0, CY, ZE])
def head_r(thk, z):                                        # расстояние от оси до наружной поверхности головы по азимуту
    d = Vector((math.sin(thk), -math.cos(thk), 0.0)); o_ = Vector((0.0, CY, ZE + z)) + d * 0.45; h = bvh.ray_cast(o_, -d, 0.45)
    return (0.45 - h[3]) if h[0] is not None else 0.0
OFF_R = np.full(len(zg), np.nan)
for k, z in enumerate(zg):
    if np.isnan(H_R[k]) or z > 0.075: continue
    sup = max(head_r(t_, z) * math.cos(t_ - TH_N) for t_ in np.radians(np.arange(5, 91, 8)))
    if sup > 0.02: OFF_R[k] = H_R[k] - sup
nofr = int((~np.isnan(OFF_R)).sum()); OFF_R = _fill(OFF_R, 0.004, 0.040, np.full(len(zg), 0.013))
print("кадр в повороте: вынос пряди дальней стороны от кожи измерен на %d уровнях: от %.0f до %.0f мм (было принято 13)" % (nofr, OFF_R[zg < 0.03].min() * 1e3, OFF_R[zg < 0.03].max() * 1e3))
_RH = {}; _DS = {}
def _rh(i, j, z_):
    k_ = (i, j, int(round(z_ * 2000)))
    if k_ not in _RH: _RH[k_] = head_r(th[j], z_)
    return _RH[k_]
def _ds(i, j, ph_):
    k_ = (i, j, int(round(ph_[2] * 2000)))
    if k_ not in _DS: uq, vq = proj(C0, ph_[None]); _DS[k_] = float(sample(C0["dskin"], uq, vq)[0][0])
    return _DS[k_]
ZTOP3 = ZTOPH; zendL3 = zendL; zendR3 = zendR; zend3 = zend.copy()
def build(TTv, report=False):
    V = np.zeros((NZ + NL, NT, 3)); neutral = (TTv != TT); ZT = ZTOP3 if neutral else ZTOPH; zend_ = zend3 if neutral else zend
    for i, t in enumerate(tt):
        z = ZT - (ZT - zend_) * t ** 1.4; r = renv(th, z) * (math.sin(0.5 * math.pi * min(1.0, t / 0.16)) ** 0.75 * 0.99 + 0.01)      # купол макушки: радиус плавно сходится к оси
        for j in range(NT):
            rh = _rh(i, j, z[j]); rr = r[j]
            if rh > 0 and abs(th[j]) < math.radians(98):          # у лица волосы лежат близко к коже, к бокам плавно выходят на объём
                kf = float(sm(abs(th[j]), math.radians(55), math.radians(98))); off = float(np.interp(z[j], zg, OFF_R)) if th[j] > 0 else 0.013; ds = 1.0; off_low = off
                if z[j] > 0.0:                                     # выше линии глаз: у самой линии роста — 3 мм от кожи, дальше от края — до 15 мм
                    ph_ = axis + [rh * math.sin(th[j]), -rh * math.cos(th[j]) - TT * max(0.0, ZREF - z[j]), z[j]]; ds = _ds(i, j, ph_)
                    k_ = float(sm(z[j], 0.0, 0.03)); off = (0.003 + min(max(0.012, off_low), (3.0 if th[j] > 0 else 0.6) * ds)) * k_ + off_low * (1 - k_)       # дальняя сторона: зачёсанная прядь набирает объём сразу от линии роста
                if z[j] < 0.065 or ds < 0.035: rr = min(rr, (rh + off) * (1 - kf) + rr * kf)
            if th[j] < 0 and rh > 0:                               # сторона с ухом: до уха — по коже, за ухом — плавный выход на объём причёски
                a0 = math.radians(92 if z[j] > -0.03 else 92 - 30 * min(1.0, (-0.03 - z[j]) / 0.03)); kk = float(sm(-th[j], a0, a0 + math.radians(20)))       # ниже мочки прядь выходит на объём уже перед ухом (лицевая сторона пряди у челюсти)
                rr = min(rr, (rh + 0.005) * (1 - kk) + rr * kk)
            rr = max(rr, rh + 0.004) if rh > 0 else rr
            V[i, j] = axis + [rr * math.sin(th[j]), -rr * math.cos(th[j]) - TTv * max(0.0, ZREF - z[j]), z[j]]
    i_ear = int(np.argmin(np.abs((ZT - (ZT - zend_.mean()) * tt ** 1.4) - 0.0)))
    for j in range(NT):
        if th[j] < -math.radians(86):                            # сторона с ухом, от уха назад
            r0 = math.hypot(V[i_ear, j, 0] - axis[0], V[i_ear, j, 1] - axis[1] + TTv * max(0.0, ZREF - (V[i_ear, j, 2] - ZE)))
            for i in range(i_ear + 1, NZ):
                zz_ = V[i, j, 2] - ZE; rc = math.hypot(V[i, j, 0] - axis[0], V[i, j, 1] - axis[1] + TTv * max(0.0, ZREF - zz_))
                if rc < r0: V[i, j] = axis + [r0 * math.sin(th[j]), -r0 * math.cos(th[j]) - TTv * max(0.0, ZREF - zz_), zz_]
    for k in range(NL):                                        # подворот среза внутрь и чуть вверх (толщина причёски)
        f = (k + 1) / NL; cen = np.array([0.0, CY - TTv * (ZREF - zend_.mean()), 0.0]); d = V[NZ - 1] - [cen[0], cen[1], 0]; d[:, 2] = 0
        V[NZ + k] = V[NZ - 1] - d * (0.10 * f) + [0, 0, 0.012 * f * f]
    # выталкивание из головы
    flat = V.reshape(-1, 3); nfix = 0
    for it in range(2):
        for i in range(len(flat)):
            l_, n_, _, d_ = bvh.find_nearest(Vector(flat[i])); sd = (Vector(flat[i]) - l_).dot(n_)
            if sd < 0.0035: flat[i] = np.array(l_ + n_ * 0.0035); nfix += it == 0
    V = flat.reshape(NZ + NL, NT, 3)
    for it in range(2):                                        # лёгкое сглаживание по сетке (кроме полюса)
        V[1:-1] = 0.5 * V[1:-1] + 0.125 * (V[:-2] + V[2:] + np.roll(V[1:-1], 1, 1) + np.roll(V[1:-1], -1, 1))
    for it in range(8):                                        # макушка: дополнительное сглаживание (без бугорка у полюса)
        V[1:14] = 0.4 * V[1:14] + 0.15 * (V[0:13] + V[2:15] + np.roll(V[1:14], 1, 1) + np.roll(V[1:14], -1, 1))
    flat = V.reshape(-1, 3); dmin = 1e9; nb = 0
    for i in range(len(flat)):
        l_, n_, _, d_ = bvh.find_nearest(Vector(flat[i])); sd = (Vector(flat[i]) - l_).dot(n_)
        if sd < 0.0025: flat[i] = np.array(l_ + n_ * 0.0025)
    for i in range(len(flat)):
        l_, n_, _, d_ = bvh.find_nearest(Vector(flat[i])); sd = (Vector(flat[i]) - l_).dot(n_); dmin = min(dmin, sd); nb += sd < 0
    V = flat.reshape(NZ + NL, NT, 3)
    if report: print("КОНТРОЛЬ оболочка волос–голова: вершин %d, поправлено %d, под поверхностью %d, минимальный зазор %.2f мм" % (len(flat), nfix, nb, dmin * 1e3))
    return V
# ---- подгонка формы по наложению: силуэт оболочки из камер кадров 0 и 3 против силуэта волос на изображениях
g0 = float(np.linalg.norm(A0[:2, 0])); B_front = 0.93 * A_R.copy(); zax0 = np.array([[0.0, CY - TT * max(0.0, ZREF - z_), ZE + z_, 1.0] for z_ in zg]); zax3 = np.array([[0.0, CY - TT3 * max(0.0, ZREF - z_), ZE + z_, 1.0] for z_ in zg])
def edges(C, V, zax):
    """По уровням zg: левый/правый край силуэта волос на изображении и у оболочки (пиксели ×4), NaN — нет данных или край обрезан рамкой."""
    A_ = C["A"]; hm = C["hair"]; P_ = V[:NZ].reshape(-1, 3); u = np.c_[P_, np.ones(len(P_))] @ A_[:, 0]; v = np.c_[P_, np.ones(len(P_))] @ A_[:, 1]; out = np.full((len(zg), 5), np.nan)
    for k in range(len(zg)):
        va = int(round(float(zax[k] @ A_[:, 1]))); ua = float(zax[k] @ A_[:, 0])
        if not (8 <= va < hm.shape[0] - 9): continue
        cs = np.nonzero(hm[va - 6:va + 7].any(0))[0]; m = np.abs(v - va) < 12
        if len(cs) < 10 or m.sum() < 4: continue
        um, ux = float(u[m].min()), float(u[m].max()); W_ = hm.shape[1]                    # волосы изображения уходят за рамку кадра: оболочка должна доходить хотя бы до рамки
        out[k] = (cs.min() if cs.min() > 6 else (0.0 if um > 0 else np.nan), cs.max() if cs.max() < W_ - 7 else (W_ - 1.0 if ux < W_ - 1 else np.nan), um, ux, ua)
    return out
NFIT = int(os.environ.get('NFIT', 8))
for it_fit in range(NFIT):
    V0 = build(TT, report=(it_fit == NFIT - 1)); V3 = build(TT3, report=(it_fit == NFIT - 1))
    e0, e3 = edges(C0, V0, zax0), edges(C3, V3, zax3)
    dL0 = (e0[:, 2] - e0[:, 0]) / g0; dR0 = (e0[:, 1] - e0[:, 3]) / g0; dL3 = (e3[:, 2] - e3[:, 0]) / gn3; dR3 = (e3[:, 1] - e3[:, 3]) / gn3          # плюс — оболочке не хватает ширины с этой стороны, м
    for d_ in (dL0, dR0, dR3): d_[np.abs(d_) > 0.03] = np.nan
    dL3[np.abs(dL3) > 0.06] = np.nan                  # грубые промахи (маска зацепила одежду/рамку) не учитываются
    if it_fit in (0, NFIT - 1): print("   уровень z, мм: анфас слева/справа; поворот слева/справа (плюс — оболочке не хватает), мм\n" + "\n".join("   %+4.0f: %5.1f %5.1f ; %5.1f %5.1f" % (zg[k] * 1e3, dL0[k] * 1e3, dR0[k] * 1e3, dL3[k] * 1e3, dR3[k] * 1e3) for k in range(0, len(zg), 5)))
    stat = lambda d: "%.1f/%.1f" % (np.nanmean(np.abs(d)) * 1e3, np.nanmax(np.abs(d)) * 1e3) if (~np.isnan(d)).any() else "—"
    print("подгонка силуэта, проход %d: расхождение края (средн./макс., мм) — анфас слева %s, справа %s; поворот слева %s, справа %s" % (it_fit, stat(dL0), stat(dR0), stat(dL3), stat(dR3)))
    if it_fit == NFIT - 1: break
    sm1 = lambda d: ndi.gaussian_filter1d(np.where(np.isnan(d), 0.0, np.clip(d, -0.02, 0.02)), 2.0)
    A_L = np.maximum(A_L + 0.8 * sm1(dL0), 2e-3); A_R = np.maximum(A_R + 0.8 * sm1(dR0), 2e-3); Am_ = np.maximum(0.5 * (A_R + A_L), 2e-3)
    hl_m = np.maximum((e3[:, 4] - e3[:, 2]) / gn3, 0.02); B_back = np.clip(B_back * (1 + 1.2 * sm1(dL3) / np.where(np.isnan(hl_m), 0.1, hl_m)), 0.4 * Am_, 1.9 * Am_)
    hr_m = np.maximum((e3[:, 3] - e3[:, 4]) / gn3, 0.02); up = sm(zg, 0.05, 0.07); B_front = np.clip(B_front * (1 + 1.2 * sm1(dR3) / np.where(np.isnan(hr_m), 0.1, hr_m)), 0.6 * A_R, 1.6 * A_R)
    OFF_R = np.clip(ndi.gaussian_filter1d(OFF_R + 0.8 * (1 - up) * sm1(dR3), 1.5), 0.004, 0.055)
    _t = sm(zg, 0.07, 0.10)
    for _nm in ('A_L', 'A_R', 'B_back', 'B_front'): globals()[_nm] = globals()[_nm] * (1 - _t) + ndi.gaussian_filter1d(globals()[_nm], float(os.environ.get('TOPSM', 2.0)) if _nm in ('A_L', 'A_R') else 5.0) * _t          # макушка: сглаживание слабее — форма купола следует силуэту изображения
    # верх и низ причёски — по анфасу: верхняя строка силуэта и нижние строки прядей слева/справа
    P_ = V0[:NZ].reshape(-1, 3); u_ = np.c_[P_, np.ones(len(P_))] @ A0[:, 0]; v_ = np.c_[P_, np.ones(len(P_))] @ A0[:, 1]; thv_ = np.tile(th, NZ); sL_ = (thv_ < -math.radians(60)) & (thv_ > -math.radians(110)); sR_ = (thv_ > math.radians(60)) & (thv_ < math.radians(110)); ucen_ = float(np.array([0.0, CY, ZE, 1.0]) @ A0[:, 0]); gz = float(A0[2, 1])
    cntL = (hm0[:, :int(ucen_)]).sum(1); cntR = (hm0[:, int(ucen_):]).sum(1); rows_all = np.nonzero(hm0.sum(1) >= 30)[0]
    dtop = float(np.clip((rows_all.min() - v_.min()) / gz, -0.01, 0.01)); dbl = float(np.clip((np.nonzero(cntL >= 48)[0].max() - v_[sL_].max()) / gz, -0.015, 0.015)); dbr = float(np.clip((np.nonzero(cntR >= 48)[0].max() - v_[sR_].max()) / gz, -0.015, 0.015))
    print("   верх причёски: поправка %+.1f мм; низ слева %+.1f мм, справа %+.1f мм" % (dtop * 1e3, dbl * 1e3, dbr * 1e3))
    Pb_ = V3[:NZ][:, np.abs(th) > math.radians(115)].reshape(-1, 3); vb_ = np.c_[Pb_, np.ones(len(Pb_))] @ A3_[:, 1]; ucen3_ = float(np.array([0.0, CY, ZE, 1.0]) @ A3_[:, 0]); rb_ = np.nonzero(hm3[:, :max(1, int(ucen3_))].sum(1) >= 48)[0]
    dbb = float(np.clip((rb_.max() - vb_.max()) / float(A3_[2, 1]), -0.015, 0.015)) if len(rb_) else 0.0
    if len(rb_) and rb_.max() >= hm3.shape[0] - 8: dbb = min(dbb, 0.0)       # волосы уходят за нижнюю рамку кадра: только удлинять
    print("   низ сзади (по кадру в повороте): поправка %+.1f мм" % (dbb * 1e3))
    P3a = V3[:NZ].reshape(-1, 3); v3a = np.c_[P3a, np.ones(len(P3a))] @ A3_[:, 1]; rows3 = np.nonzero(hm3.sum(1) >= 30)[0]; dtop3 = float(np.clip((rows3.min() - v3a.min()) / float(A3_[2, 1]), -0.01, 0.01)) if rows3.min() > 6 else 0.0
    Ps_ = V3[:NZ][:, (th < -math.radians(60)) & (th > -math.radians(140))].reshape(-1, 3); vs_ = np.c_[Ps_, np.ones(len(Ps_))] @ A3_[:, 1]; dbl3 = float(np.clip((rb_.max() - vs_.max()) / float(A3_[2, 1]), -0.015, 0.015)) if len(rb_) else 0.0
    if len(rb_) and rb_.max() >= hm3.shape[0] - 8: dbl3 = min(dbl3, 0.0)
    print("   ровная причёска (кадр 3): верх %+.1f мм, низ со стороны уха %+.1f мм" % (dtop3 * 1e3, dbl3 * 1e3))
    rbr_ = np.nonzero(hm3[:, max(1, int(ucen3_)):].sum(1) >= 24)[0]; Pr_ = V3[:NZ][:, (th > math.radians(20)) & (th < math.radians(110))].reshape(-1, 3); vr_ = np.c_[Pr_, np.ones(len(Pr_))] @ A3_[:, 1]
    dbr3 = float(np.clip((rbr_.max() - vr_.max()) / float(A3_[2, 1]), -0.015, 0.015)) if len(rbr_) else 0.0
    if len(rbr_) and rbr_.max() >= hm3.shape[0] - 8: dbr3 = min(dbr3, 0.0)
    print("   ровная причёска (кадр 3): низ дальней пряди %+.1f мм" % (dbr3 * 1e3))
    ZTOP3 += 0.8 * dtop3; zendL3 += 0.8 * dbl3; zendR3 += 0.8 * dbr3; zend3 = (zendL3 * (1 - kside) + zendR3 * kside - 0.012 * sm(np.abs(np.sin(th)), 0.5, 0.9)) * (1 - wback) + zendB * wback
    ZTOPH += 0.8 * dtop; zendL += 0.8 * dbl; zendR += 0.8 * dbr; zendB += 0.8 * dbb
    zend = (zendL * (1 - kside) + zendR * kside - 0.012 * sm(np.abs(np.sin(th)), 0.5, 0.9)) * (1 - wback) + zendB * wback
# ---------------- текстура: развёртка (азимут, высота); цвет и прозрачность с изображений
TW, TH = 2048, 1024; NR = NZ + NL
gu = (np.arange(TW) + 0.5) / TW * NT; gv = (np.arange(TH) + 0.5) / TH * (NR - 1)
j0 = np.floor(gu).astype(int) % NT; j1 = (j0 + 1) % NT; fu = gu - np.floor(gu); i0 = np.clip(np.floor(gv).astype(int), 0, NR - 2); fv = gv - i0
def geom(Vx):
    Pt = (Vx[i0][:, j0] * (1 - fu)[None, :, None] + Vx[i0][:, j1] * fu[None, :, None]) * (1 - fv)[:, None, None] + (Vx[i0 + 1][:, j0] * (1 - fu)[None, :, None] + Vx[i0 + 1][:, j1] * fu[None, :, None]) * fv[:, None, None]
    du = np.roll(Pt, -1, 1) - np.roll(Pt, 1, 1); dv = np.gradient(Pt, axis=0); Nn = np.cross(du, dv); Nn /= np.maximum(np.linalg.norm(Nn, axis=2, keepdims=True), 1e-12)
    if (Nn[TH // 2, :, :2] * (Pt[TH // 2, :, :2] - axis[:2])).sum() < 0: Nn = -Nn
    return Pt.reshape(-1, 3), Nn.reshape(-1, 3)
Pf0, Nf0 = geom(V0); Pf, Nf = geom(V3); V = V3            # Pf0 — оболочка со свесом (кадр 0), Pf — ровная (кадр 3 и итоговая форма)
u0, v0 = proj(C0, Pf0); c0, ok0 = sample(C0["img"], u0, v0); m0, _ = sample(C0["soft"], u0, v0); zf_ = Pf[:, 2] - ZE; topk = sm(zf_, 0.06, 0.10); nz0 = Nf0 @ C0["Z"]
w0 = (sm(nz0, 0.05, 0.6) * (1 - topk) + sm(nz0, 0.0, 0.15) * topk) * ok0          # верх головы целиком берётся с анфаса
u3, v3 = proj(C3, Pf); c3, ok3 = sample(C3["img"], u3, v3); m3, _ = sample(C3["soft"], u3, v3)
short = sm(-(Pf[:, 0]), -0.005, 0.03)                       # кадр в повороте — только сторона с открытым ухом
w3 = sm(Nf @ C3["Z"], 0.05, 0.6) * ok3 * short
g3 = (c0[(m0 > 0.9) & (w0 > 0.5)].mean(0) + 1e-4) / (c3[(m3 > 0.9) & (w3 > 0.5)].mean(0) + 1e-4); c3 = np.clip(c3 * g3, 0, 1); print("тон волос кадра 3 приведён к кадру 0: ×", g3.round(2))
hairc = c0[(m0 > 0.9) & (w0 > 0.5)]; mean_c = hairc.mean(0); lum = hairc @ np.array([0.3, 0.59, 0.11]); print("цвет волос с изображения (sRGB): средний", (mean_c * 255).round(), "; тёмные", (np.percentile(hairc, 15, axis=0) * 255).round(), "; светлые пряди", (np.percentile(hairc, 90, axis=0) * 255).round())
# продолжение рисунка для невидимых участков: вертикальные пряди того же цвета и разброса яркости
rng = np.random.default_rng(3); st = rng.normal(0, 1, TW * 3); st = ndi.gaussian_filter1d(st, 1.2, mode="wrap") * 0.6 + ndi.gaussian_filter1d(rng.normal(0, 1, TW * 3), 8, mode="wrap") * 1.6
strand = st[(np.arange(TW) * 3) % (TW * 3)]; band = np.zeros(TH)      # полоса блика на уровне макушки–висков
syn = 0.80 * mean_c[None, None, :] * (1 + 0.8 * lum.std() / max(lum.mean(), 1e-3) * (0.55 * strand[None, :, None] + 0.0) + band[:, None, None] * (0.6 + 0.4 * np.tanh(strand)[None, :, None]))
syn = np.clip(syn, 0, 1).reshape(-1, 3)
k0, _ = sample(C0["cut"], u0, v0); k3, _ = sample(C3["cut"], u3, v3); kc0, _ = sample(C0["cloth"], u0, v0)
q0 = w0 * sm(m0, 0.88, 0.99); q3 = w3 * sm(m3, 0.88, 0.99) * (1 - sm(w0, 0.3, 0.6) * sm(m0, 0.88, 0.99))      # цвет берётся только там, где на кадре действительно волосы
ws = np.clip(1 - q0 - q3, 0.02, 1); col = (c0 * q0[:, None] + c3 * q3[:, None] + syn * ws[:, None]) / (q0 + q3 + ws)[:, None]
thf = np.arctan2(Pf[:, 0], -(Pf[:, 1] - CY)); auth3 = sm(Nf @ C3["Z"], 0.25, 0.6) * ok3 * sm(-Pf[:, 0], 0.035, 0.06) * sm(-(Pf[:, 2] - ZE), 0.0, 0.02)       # сторона с ухом ниже линии глаз, не ближе 35–60 мм от середины лица: край волос решает кадр в повороте
hair3 = sm(m3, 0.5, 0.9) * auth3
thf = np.arctan2(Pf[:, 0], -(Pf[:, 1] - CY)); frontsec = sm(np.radians(62) - np.abs(thf), 0.0, np.radians(8)) * (Pf[:, 2] - ZE < ZTOPH - 0.03) * ok0
W0_ = np.maximum(sm(w0, 0.04, 0.25) ** 2, 0.45 * frontsec) * (1 - auth3); W3_ = (np.maximum(sm(w3, 0.04, 0.25), auth3) * sm(-Pf[:, 0], 0.012, 0.04)) ** 2; cov_ = sm(W0_ + W3_, 0.05, 0.4)
cutavg = (k0 * W0_ + k3 * W3_) / (W0_ + W3_ + 1e-4)                        # край волос решает кадр, который видит участок оболочки лучше (не «минимум из двух»)
alpha = 1 - sm(cutavg, 0.25, 0.75) * cov_
thf = np.arctan2(Pf[:, 0], -(Pf[:, 1] - CY)); zf = Pf[:, 2] - ZE
front_neck = (np.abs(thf) < np.radians(55)) & (zf < -0.105)                                   # перед шеей волос нет
a0f = np.radians(86.0) * np.ones(len(zf))
ear_side = (thf > -a0f) & (thf < -np.radians(12)) & (zf < 0.0)                                 # сторона с ухом: перед ухом и под ним волос нет (они за ухом)
np.save(S + 'reom/_dbg_alpha0.npy', alpha.reshape(TH, TW).astype(np.float32)); np.save(S + 'reom/_dbg_cov.npy', np.stack([W0_, W3_, cutavg, k0, k3]).reshape(5, TH, TW).astype(np.float16))
alpha = np.where(front_neck, alpha * np.maximum(hair3, cov_), alpha)       # перед шеей без данных кадров волос нет
in_ear = (thf > -a0f) & (thf < -np.radians(12)); hair0_ = sm(m0, 0.6, 0.9) * ok0; alpha = np.where(in_ear, alpha * np.maximum(np.maximum(np.maximum(sm(zf, -0.035, -0.015), hair3), cov_), hair0_), alpha)          # на анфасе там видны волосы — не вырезать       # перед ухом ниже мочки волос нет; выше — решают маски изображений
alpha = np.where(zf > ZTOPH - 0.035, np.maximum(alpha, 1 - cov_), alpha)          # макушка: где кадры её не видят — сплошные волосы
alpha_pre_ear = alpha.copy(); earf = np.ones(len(alpha))
# ---- ухо: оболочка не проходит сквозь ушную раковину — рядом с ней (ближе 1–3,5 мм: только само пересечение) волос нет (заправленные за ухо пряди скрыты самим ухом)
sys.path.insert(0, S + "work"); import reomlib as _RL
_bm = o.data; _bco = np.array([v.co[:] for v in _bm.vertices]); _ew = np.zeros(len(_bco))
for _n, (_i, _w) in _RL.weights().items():
    if _n.startswith("DEF-ear"): _ew[_i] += _w
_ef = [list(p_.vertices) for p_ in _bm.polygons if min(_ew[v_] for v_ in p_.vertices) > 0.25]
if _ef:
    _eb = BVHTree.FromPolygons(_bco.tolist(), _ef); _ev = _bco[np.unique(np.concatenate(_ef))]; lo_, hi_ = _ev.min(0) - 0.012, _ev.max(0) + 0.012; nclr = 0
    for PP in (Pf, Pf0):
        for sgn_ in (1.0, -1.0):                              # оба уха (второе — зеркально)
            Q_ = PP * [sgn_, 1, 1]; idx_ = np.nonzero(((Q_ > lo_) & (Q_ < hi_)).all(1))[0]
            for i_ in idx_:
                r_ = _eb.find_nearest(Vector(Q_[i_]), 0.012)
                if r_[0] is not None and abs(Q_[i_][0]) > abs(r_[0].x) - 0.0005: f_ = float(sm(r_[3], 0.0012, 0.0035)); nclr += f_ < 0.5; earf[i_] *= f_
    print("ухо: участков текстуры волос, убранных из-за близости к ушной раковине: %d" % nclr)
# ---- изнанка оболочки: там, где из камеры кадра видна внутренняя сторона пряди, она получает пиксели этого кадра,
#      а форма пряди (нижний край) — маску волос кадра
CZ0v, CZ3v = Vector(C0["Z"]), Vector(C3["Z"])
def visible(idx, zv):
    out = np.zeros(len(idx), bool)
    for k_, i_ in enumerate(idx):
        out[k_] = bvh.ray_cast(Vector(Pf0[i_]) + zv * 0.004, zv)[0] is None
    return out
sub = np.zeros((TH, TW), bool); sub[::2, ::2] = True; sub = sub.reshape(-1)
col_in = col * 0.7; nvis_in = 0
for C_, zv, m_, k_, c_, sect in ((C0, CZ0v, m0, k0, c0, ((thf < -np.radians(40)) & (thf > -np.radians(100))) | ((thf > 0) & (thf < np.radians(100)) & (zf < -0.08))),):          # зад причёски по анфасу «на просвет» не обрезается          # только сторона с ухом: там спереди видна изнанка пряди
    cand = np.nonzero(sect & (-(Nf0 @ C_["Z"]) > 0.05) & sub)[0]; vis = visible(cand, zv); vmap = np.zeros(len(Pf), np.float32); vmap[cand[vis]] = 1.0
    vmap = ndi.maximum_filter(vmap.reshape(TH, TW), 3).reshape(-1) * (sect & (-(Nf0 @ C_["Z"]) > 0.05))                 # заполнение пропущенных через один
    vmap = ndi.gaussian_filter(vmap.reshape(TH, TW), 2.0).reshape(-1)
    hairpix = sm(m_, 0.88, 0.99) * vmap; col_in = col_in * (1 - hairpix[:, None]) + c_ * hairpix[:, None]
    alpha = alpha * (1 - float(os.environ.get('INNERCUT', 1)) * vmap * sm(k_ * (1 - np.clip(kc0 * 1.5, 0, 1)), 0.35, 0.65) * ((thf < 0) | (zf < -0.08))); nvis_in += int((vmap > 0.5).sum())          # форма нижнего края по маске — только на стороне с ухом
cand3_ = np.nonzero((-(Nf @ C3["Z"]) > 0.05) & (thf > 0) & ok3 & sub)[0]; vm3_ = np.zeros(len(Pf), np.float32)
for i_ in cand3_: vm3_[i_] = float(bvh.ray_cast(Vector(Pf[i_]) + CZ3v * 0.004, CZ3v)[0] is None)
vm3_ = ndi.gaussian_filter(ndi.maximum_filter(vm3_.reshape(TH, TW), 3), 2.0).reshape(-1) * ((-(Nf @ C3["Z"]) > 0.05) & (thf > 0))
hp3_ = sm(m3, 0.88, 0.99) * vm3_; col_in = col_in * (1 - hp3_[:, None]) + c3 * hp3_[:, None]; nvis_in += int((hp3_ > 0.5).sum())
print("изнанка прядей, видимая из камер кадров: %d точек текстуры получили пиксели изображений (из них с кадра 3: %d)" % (nvis_in, int((hp3_ > 0.5).sum())))
np.save(S + 'reom/_dbg_alpha1.npy', alpha.reshape(TH, TW).astype(np.float32)); np.save(S + 'reom/_dbg_geo.npy', np.stack([thf, zf]).reshape(2, TH, TW).astype(np.float32))
tin = np.concatenate([col_in, np.clip(alpha, 0, 1)[:, None]], 1).reshape(TH, TW, 4)
Image.fromarray((np.clip(tin, 0, 1) * 255).astype(np.uint8), "RGBA").save(S + "reom/hair_tex_in.png")
def declip(col_, a_=None):
    C = col_.reshape(TH, TW, 3).copy(); Lm = C @ np.array([0.3, 0.59, 0.11]); hh = np.arange(TH)[:, None] / TH
    bad = ndi.binary_dilation((Lm > 0.40) & (hh > 0.3) & ((a_.reshape(TH, TW) > 0.95) if a_ is not None else True), iterations=2); good = (~bad).astype(np.float32)          # только в сплошных волосах (край пряди у кожи светлый, как на изображении)
    num = np.stack([ndi.gaussian_filter(C[..., k] * good, 6, mode=('nearest', 'wrap')) for k in range(3)], -1); den = ndi.gaussian_filter(good, 6, mode=('nearest', 'wrap'))[..., None]
    C = np.where(bad[..., None], num / np.maximum(den, 1e-3), C); return C.reshape(-1, 3), int(bad.sum())
col, _nb = declip(col, alpha); col_in, _nbi = declip(col_in); print("выбросы яркости в нижней части причёски (воротник/фон на кадрах): заменено текселей %d (изнанка %d)" % (_nb, _nbi))
tin = np.concatenate([col_in, np.clip(alpha, 0, 1)[:, None]], 1).reshape(TH, TW, 4); Image.fromarray((np.clip(tin, 0, 1) * 255).astype(np.uint8), "RGBA").save(S + "reom/hair_tex_in.png")
def finish(col_, alpha_, path_):
    tex = np.concatenate([col_, np.clip(alpha_, 0, 1)[:, None]], 1).reshape(TH, TW, 4)
    # нижний срез: прозрачность выравнивается вдоль среза (без зубцов)
    r0 = int(TH * (NZ - 1) / (NR - 1) * 0.95); al = tex[r0:, :, 3]; al = ndi.gaussian_filter1d(al, 9, axis=1, mode="wrap"); tex[r0:, :, 3] = sm(al, 0.35, 0.65)
    lipv = int(TH * (NZ - 1) / (NR - 1)); tex[lipv:, :, :3] = tex[lipv - 1:lipv, :, :3] * np.linspace(0.8, 0.45, TH - lipv)[:, None, None]; tex[lipv:, :, 3] = tex[lipv - 1:lipv, :, 3] * np.linspace(1.0, 0.0, TH - lipv)[:, None] ** 0.5
    # заполнение цвета под прозрачными участками (чтобы край не давал светлой каймы)
    Image.fromarray((np.clip(tex, 0, 1) * 255).astype(np.uint8), "RGBA").save(path_)
alphaT = np.where((np.abs(thf) > np.radians(105)) & (zf < 0.0), np.maximum(alpha, sm(m0, 0.6, 0.9) * ok0), alpha)          # причёска для анфаса: задние пряди, видимые в просвете у шеи, — по маске анфаса (непрозрачны, где на изображении волосы)
finish(col, alphaT, S + "reom/hair_tex_t.png")          # причёска «с наклоном» (сверка с анфасом): край волос по анфасу
# ---- ровная причёска: там, где оболочку видит кадр в повороте (голова ровно), край и цвет волос берутся с него
f3 = (Nf @ C3["Z"] > 0.05) & ok3; cand3 = np.nonzero(f3 & (Pf[:, 0] > -0.02) & sub)[0]; v3m = np.zeros(len(Pf), np.float32)
for i_ in cand3: v3m[i_] = float(bvh.ray_cast(Vector(Pf[i_]) + CZ3v * 0.004, CZ3v)[0] is None)
v3m = ndi.gaussian_filter(ndi.maximum_filter(v3m.reshape(TH, TW), 3), 1.5).reshape(-1); A3n = sm(Nf @ C3["Z"], 0.10, 0.40) * ok3 * np.where(Pf[:, 0] > -0.02, v3m, 1.0)
clr_ = earf
alphaN = alpha * (1 - A3n) + (1 - sm(k3, 0.25, 0.75)) * clr_ * A3n; hp3 = sm(m3, 0.88, 0.99) * A3n; colN = col * (1 - hp3[:, None]) + c3 * hp3[:, None]; colN, _nbn = declip(colN, alphaN)
print("ровная причёска: доля текстуры, где край волос решает кадр в повороте: %.1f %%" % (100 * float((A3n > 0.5).mean())))
# ---- «что видит камера кадра 3»: участок оболочки, который камера видит первым непрозрачным (лицевая сторона или изнанка, в том числе
#      скользящие углы у края пряди), получает пиксель изображения кадра 3 — дальняя прядь и край причёски повторяют изображение
fl_ = []
for i in range(NR - 1):
    for j in range(NT):
        j2 = (j + 1) % NT; a_, b_, c_, d_ = i * NT + j, i * NT + j2, (i + 1) * NT + j2, (i + 1) * NT + j; fl_.append((a_, b_, c_)); fl_.append((a_, c_, d_))
bv3 = BVHTree.FromPolygons(V3.reshape(-1, 3).tolist(), fl_); aN2 = np.clip(alphaN, 0, 1).reshape(TH, TW)
def _alpha_at(r_):
    fi = r_[2]; q = fi // 2; i, j = q // NT, q % NT; t3 = fl_[fi]; A_, B_, C_ = V3.reshape(-1, 3)[list(t3)]; p = np.array(r_[0])
    v0, v1, v2 = B_ - A_, C_ - A_, p - A_; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01 + 1e-18; bb = (d11 * d20 - d01 * d21) / den; cc = (d00 * d21 - d01 * d20) / den
    gu, gv = (j + bb + cc, i + cc) if fi % 2 == 0 else (j + bb, i + bb + cc)
    return aN2[min(TH - 1, int(gv / (NR - 1) * TH)), int(gu / NT * TW) % TW]
cand_ = np.nonzero((m3 > 0.5) & ok3 & sub)[0]; visF = np.zeros(len(Pf), np.float32); visB = np.zeros(len(Pf), np.float32); dirc = -CZ3v
for t_ in cand_:
    P_ = Vector(Pf[t_])
    if bvh.ray_cast(P_ + CZ3v * 0.002, CZ3v, 0.6)[0] is not None: continue          # заслонено кожей
    org = P_ + CZ3v * 0.6; tt_ = 0.0
    for _k in range(6):
        r_ = bv3.ray_cast(org, dirc, 1.2)
        if r_[0] is None: break
        if (r_[0] - P_).length < 0.0025:                                            # первая непрозрачная поверхность на луче — этот участок
            if r_[1].dot(CZ3v) < 0: visF[t_] = 1.0          # нормали fl_ направлены внутрь: лицевая (наружная) сторона видна, когда нормаль fl_ смотрит от камеры
            else: visB[t_] = 1.0
            break
        if _alpha_at(r_) > 0.5: break                                               # раньше попалась непрозрачная прядь — участок не виден
        org = r_[0] + dirc * 1e-4
visF = ndi.gaussian_filter(ndi.maximum_filter(visF.reshape(TH, TW), 3), 1.0).reshape(-1); visB = ndi.gaussian_filter(ndi.maximum_filter(visB.reshape(TH, TW), 3), 1.0).reshape(-1)
hpF = np.clip(visF, 0, 1); hpB = np.clip(visB, 0, 1) * sm(m3, 0.3, 0.6)          # лицевая сторона: прозрачность решает маска, цвет — всегда пиксель изображения
vB_ = np.clip(visB, 0, 1)[:, None]; col_in = col_in * (1 - vB_) + colN * vB_          # видимая изнанка у края пряди — цвет лицевой стороны (без затемнения), иначе по краю волос тёмный контур
colN = colN * (1 - hpF[:, None]) + c3 * hpF[:, None]; col_in = col_in * (1 - hpB[:, None]) + c3 * hpB[:, None]; col_in, _ = declip(col_in); colN, _ = declip(colN, alphaN)
tin = np.concatenate([col_in, np.clip(alpha, 0, 1)[:, None]], 1).reshape(TH, TW, 4); Image.fromarray((np.clip(tin, 0, 1) * 255).astype(np.uint8), "RGBA").save(S + "reom/hair_tex_in.png")
print("камера кадра 3 видит: лицевую сторону оболочки — %d, изнанку — %d точек текстуры (получили пиксели изображения)" % (int((hpF > 0.5).sum()), int((hpB > 0.5).sum())))
# ---- то же для причёски «с наклоном» (сверка с анфасом) и камеры анфаса: видимые из неё участки — цвет и край волос с изображения анфаса
bv0 = BVHTree.FromPolygons(V0.reshape(-1, 3).tolist(), fl_); aT2 = np.clip(alphaT, 0, 1).reshape(TH, TW)
def _alpha_at0(r_):
    fi = r_[2]; q = fi // 2; i, j = q // NT, q % NT; t3 = fl_[fi]; A_, B_, C_ = V0.reshape(-1, 3)[list(t3)]; p = np.array(r_[0])
    v0, v1, v2 = B_ - A_, C_ - A_, p - A_; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01 + 1e-18; bb = (d11 * d20 - d01 * d21) / den; cc = (d00 * d21 - d01 * d20) / den
    gu, gv = (j + bb + cc, i + cc) if fi % 2 == 0 else (j + bb, i + bb + cc)
    return aT2[min(TH - 1, int(gv / (NR - 1) * TH)), int(gu / NT * TW) % TW]
cand0 = np.nonzero((m0 > 0.5) & ok0 & sub)[0]; v0F = np.zeros(len(Pf0), np.float32); v0B = np.zeros(len(Pf0), np.float32); dir0 = -CZ0v
for t_ in cand0:
    P_ = Vector(Pf0[t_])
    if bvh.ray_cast(P_ + CZ0v * 0.002, CZ0v, 0.6)[0] is not None: continue
    org = P_ + CZ0v * 0.6
    for _k in range(6):
        r_ = bv0.ray_cast(org, dir0, 1.2)
        if r_[0] is None: break
        if (r_[0] - P_).length < 0.0025:
            if r_[1].dot(CZ0v) < 0: v0F[t_] = 1.0
            else: v0B[t_] = 1.0
            break
        if _alpha_at0(r_) > 0.5: break
        org = r_[0] + dir0 * 1e-4
v0F = ndi.gaussian_filter(ndi.maximum_filter(v0F.reshape(TH, TW), 3), 1.0).reshape(-1); v0B = ndi.gaussian_filter(ndi.maximum_filter(v0B.reshape(TH, TW), 3), 1.0).reshape(-1)
a0F = np.clip(v0F, 0, 1); alphaT2 = alphaT * (1 - a0F) + (1 - sm(k0, 0.25, 0.75)) * a0F          # видимые с анфаса участки: край волос — по маске анфаса
colT = col * (1 - a0F[:, None]) + c0 * a0F[:, None]; colT, _ = declip(colT, alphaT2)
col_inT = col * 0.7; vB0 = np.clip(v0B, 0, 1)[:, None]; col_inT = col_inT * (1 - vB0) + colT * vB0; hB0 = np.clip(v0B, 0, 1) * sm(m0, 0.3, 0.6); col_inT = col_inT * (1 - hB0[:, None]) + c0 * hB0[:, None]
tinT = np.concatenate([col_inT, np.clip(alphaT2, 0, 1)[:, None]], 1).reshape(TH, TW, 4); Image.fromarray((np.clip(tinT, 0, 1) * 255).astype(np.uint8), "RGBA").save(S + "reom/hair_tex_in_t.png")
finish(colT, alphaT2, S + "reom/hair_tex_t.png")
print("камера анфаса видит у причёски «с наклоном»: лицевую сторону — %d, изнанку — %d точек текстуры" % (int((a0F > 0.5).sum()), int((v0B > 0.5).sum())))
finish(colN, alphaN, S + "reom/hair_tex.png")
# ---------------- сетка и материал
def make_obj(name, Vx):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); bv = [[bm.verts.new(Vx[i, j]) for j in range(NT)] for i in range(NR)]
    for i in range(NR - 1):
        for j in range(NT):
            j2 = (j + 1) % NT; f = bm.faces.new((bv[i][j], bv[i + 1][j], bv[i + 1][j2], bv[i][j2])); f.smooth = True          # обход против часовой снаружи: нормаль наружу
            uvs = ((j / NT, 1 - i / (NR - 1)), (j / NT, 1 - (i + 1) / (NR - 1)), ((j + 1) / NT, 1 - (i + 1) / (NR - 1)), ((j + 1) / NT, 1 - i / (NR - 1)))
            for lp, uv_ in zip(f.loops, uvs): lp[uvl].uv = uv_
    bmesh.ops.remove_doubles(bm, verts=bv[0], dist=1e-5)
    me_ = bpy.data.meshes.new(name); bm.to_mesh(me_); bm.free(); ob_ = bpy.data.objects.new(name, me_); bpy.context.scene.collection.objects.link(ob_); return ob_, me_
ho, me = make_obj("hair", V3); ht, me_t = make_obj("hair_t", V0)          # hair — ровная (основная); hair_t — со свесом, только для сверки с анфасом
m = bpy.data.materials.new("ny_hair"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(S + "reom/hair_tex.png"); tx.extension = 'REPEAT'
EMI = float(os.environ.get("EMI", 0.5)); mu = nt.nodes.new("ShaderNodeMixRGB"); mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.0; mu.inputs[2].default_value = (0.3, 0.3, 0.3, 1); nt.links.new(tx.outputs[0], mu.inputs[1])
ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(S + "reom/hair_tex_in.png"); gm = nt.nodes.new("ShaderNodeNewGeometry"); sel = nt.nodes.new("ShaderNodeMixRGB")
nt.links.new(gm.outputs["Backfacing"], sel.inputs[0]); nt.links.new(tx.outputs[0], sel.inputs[1]); nt.links.new(ti.outputs[0], sel.inputs[2]); nt.links.new(sel.outputs[0], mu.inputs[1])
nt.links.new(mu.outputs[0], b.inputs["Base Color"]); nt.links.new(sel.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = float(os.environ.get("HAIRGAIN", 0.8)); nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"]); b.inputs["Roughness"].default_value = 0.55; b.inputs["Specular IOR Level"].default_value = 0.15
mt_ = m.copy(); mt_.name = "ny_hair_t"
for nd_ in mt_.node_tree.nodes:
    if nd_.type == 'TEX_IMAGE' and nd_.image and nd_.image.name.startswith('hair_tex.png'): nd_.image = bpy.data.images.load(S + "reom/hair_tex_t.png")
    elif nd_.type == 'TEX_IMAGE' and nd_.image and nd_.image.name.startswith('hair_tex_in.png'): nd_.image = bpy.data.images.load(S + "reom/hair_tex_in_t.png")
me.materials.append(m); ho.visible_shadow = False; me_t.materials.append(mt_); ht.visible_shadow = False; ht.hide_render = True; ht.hide_viewport = True             # оболочка не отбрасывает тень на лоб (тень волос уже есть в пикселях изображения)
np.savez(S + "reom/hair_grid.npz", V3=V3, V0=V0, NT=NT, NZ=NZ, NL=NL, TH=TH, TW=TW, CY=CY, ZE=ZE)          # сетка оболочки — для причёски из прядей (hair_strands.py)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
