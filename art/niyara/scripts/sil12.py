"""Подгонка формы головы по силуэтам снимков ref11 (голова + волосы + шея, без одежды).
Модель — облако точек (поверхность кожи + волосы), проекция под позой (поворот YAW, наклон PITCH как в portrait_photo, затем подобие
в кадре снимка). Поза каждого снимка — максимум IoU силуэтов (Нелдер—Мид от номинала). Затем проходы: по контуру модели —
расхождение с контуром снимка вдоль нормали → 3D-сдвиг в плоскости вида → поле по вершинам (гаусс SIG мм); видимые на фото анфас
вершины — только вдоль луча фото; у контура анфаса — без бокового сдвига; уши, пучок, глаза, рот — без сдвига. Волосы — вслед.
python sil11.py -- in.blend out.blend   env: PASSES, K, SIG, CLIP, REFS, POSE (1 — заново подобрать позы), DRY"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from scipy.optimize import minimize
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); rng = np.random.default_rng(1)
PW, PH = Image.open(S + "nw/photo.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); up = -dn; fwd = np.cross(up, rgt); fwd /= np.linalg.norm(fwd)
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"])
# номинал (поворот, наклон) и допуск (±поворот, ±наклон)
NOM = {"g1687": (88, 0), "g1688": (88, 0), "g1689": (-88, 0), "g1690": (-88, 0), "g1691": (180, 0), "g1692": (180, 0), "g1693": (130, 0), "g1695": (-130, 0),
       "g1694": (-33, 6), "g1697": (0, -45), "g1698": (0, -45), "g1699": (-1, 20), "g1700": (0, 31), "g1701": (-7, 27),
       "g1702": (45, -10), "g1703": (40, -8), "g1704": (-40, -5), "g1705": (-60, -3), "g1706": (140, 0), "g1707": (110, 0), "g1708": (-105, 0),
       "g1709": (180, 0), "g1711": (0, -55), "g1712": (0, -35), "g1714": (80, 0), "g1715": (60, -8), "g1716": (-70, -3),
       "g1717": (0, -45), "g1719": (0, -55), "g1720": (55, 5), "g1721": (75, 20), "g1722": (-70, 25), "g1723": (-85, 20), "g1724": (-60, -5),
       "g1725": (-80, 0), "g1727": (-60, -10), "g1729": (-145, 0), "g1732": (0, -45), "g1733": (0, -78)}
TOL = {"g1687": (7, 10), "g1688": (7, 10), "g1689": (7, 10), "g1690": (7, 10), "g1691": (10, 12), "g1692": (10, 12), "g1693": (15, 12), "g1695": (15, 12),
       "g1694": (5, 5), "g1697": (5, 20), "g1698": (5, 20), "g1699": (5, 8), "g1700": (5, 8), "g1701": (5, 8),
       "g1702": (20, 20), "g1703": (20, 20), "g1704": (20, 20), "g1705": (20, 20), "g1706": (15, 12), "g1707": (12, 12), "g1708": (12, 12),
       "g1709": (10, 12), "g1711": (6, 20), "g1712": (6, 15), "g1714": (10, 10), "g1715": (20, 20), "g1716": (20, 20),
       "g1717": (8, 20), "g1719": (8, 20), "g1720": (15, 15), "g1721": (15, 15), "g1722": (15, 15), "g1723": (12, 15), "g1724": (15, 15),
       "g1725": (12, 12), "g1727": (15, 15), "g1729": (15, 12), "g1732": (8, 20), "g1733": (10, 14)}
EXCL = os.environ.get("EXCL", "g1697 g1711 g1719 g1732 g1733").split()                                              # снимки, противоречащие остальным (голова на 20% шире)
refs = os.environ.get("REFS", " ".join(k_ for k_ in NOM if k_ not in EXCL)).split(); DS = 4
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data; sub = bo.modifiers["sub"]; guv = bo.modifiers["photo_uv"]
mats = [m.name.split(".")[0] if m else "" for m in me.materials]
def eval_mesh():
    lv = sub.levels; sub.levels = sub.render_levels; guv.show_viewport = False; dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh()
    V = np.array([x.co[:] for x in em.vertices]); T = []; Tm = []
    for p in em.polygons:
        vs = p.vertices[:]
        for k in range(1, len(vs) - 1): T.append((vs[0], vs[k], vs[k + 1])); Tm.append(mats[p.material_index])
    bo.evaluated_get(dg).to_mesh_clear(); sub.levels = lv; guv.show_viewport = True; return V, np.array(T), np.array(Tm)
C0 = np.array([v.co[:] for v in me.vertices]); skinv = np.zeros(len(C0), bool); otherv = np.zeros(len(C0), bool)
for p in me.polygons:
    if mats[p.material_index] in ("ny_face", "hunter_skin"): skinv[list(p.vertices)] = True
    else: otherv[list(p.vertices)] = True
hc = bpy.data.objects["hair3d"].data; HP0 = np.zeros(len(hc.points) * 3, np.float32); hc.attributes["position"].data.foreach_get("vector", HP0); HP0 = HP0.reshape(-1, 3).astype(float)
hsel = rng.choice(len(HP0), min(len(HP0), int(E("NHAIR", 1200000))), replace=False)
Z = np.load(S + "reom/hair_roots.npz"); Bg = Z["Bg"]
# уши
from scipy.spatial import ConvexHull
from matplotlib.path import Path as _Path
def ear_points(V):
    uV = PW / 2 + ((V - Xc) @ rgt) * s; vV = PH / 2 + ((V - Xc) @ dn) * s; fV = -((V - Xc) @ fwd) * s; out = []
    for side_, sg in (("L", 1), ("R", -1)):
        Zm = np.load(S + "reom/ear_mask_%s.npz" % side_); fs, vs, rim, bgD = Zm["fs"], Zm["vs"], Zm["ear"], Zm["bg"]
        ry, rx = np.where(rim); pts = np.c_[rx, ry].astype(float); hull = ConvexHull(pts); gy, gx = np.mgrid[0:rim.shape[0], 0:rim.shape[1]]
        foot = _Path(pts[hull.vertices]).contains_points(np.c_[gx.ravel(), gy.ravel()]).reshape(rim.shape) | rim
        fi = np.clip(np.interp(fV, fs, np.arange(len(fs))), 0, len(fs) - 1); vi = np.clip(np.interp(vV, vs, np.arange(len(vs))), 0, len(vs) - 1)
        ing = (fV >= fs[0]) & (fV <= fs[-1]) & (vV >= vs[0]) & (vV <= vs[-1]); ft = ndi.map_coordinates(foot.astype(float), [vi, fi], order=0); bgv = ndi.map_coordinates(bgD, [vi, fi], order=1)
        ev = ing & (ft > 0.5) & (sg * (uV - PW / 2) - bgv > -8) & (sg * (uV - PW / 2) > 0); out.append(V[ev])
    return np.concatenate(out)
def cam(yaw, pitch):
    Ry = Matrix.Rotation(np.radians(yaw), 3, Vector(up.tolist())); r2 = np.array(Ry @ Vector(rgt.tolist())); f2 = np.array(Ry @ Vector(fwd.tolist()))
    Rp = Matrix.Rotation(np.radians(pitch), 3, Vector(r2.tolist())); f2 = np.array(Rp @ Vector(f2.tolist())); u2 = np.array(Rp @ Vector(up.tolist())); return r2, u2, f2
# снимки
R = {}
for nm in refs:
    z = np.load(S + "reom/seg11_%s.npz" % nm); head = z["head"]; cloth = z["cloth"]; H, W = head.shape; h2, w2 = H // DS, W // DS
    hd = np.asarray(Image.fromarray((head * 255).astype(np.uint8)).resize((w2, h2), Image.BILINEAR)) > 127
    cl = np.asarray(Image.fromarray((cloth * 255).astype(np.uint8)).resize((w2, h2), Image.BILINEAR)) > 127
    valid = ~ndi.binary_dilation(cl, iterations=3); valid[:2] = valid[-2:] = False; valid[:, :2] = valid[:, -2:] = False
    cc = np.where(cl[:, int(w2 * 0.2):int(w2 * 0.8)].any(1))[0]; rcut = cc.min() - 2 if (len(cc) and NOM[nm][1] > -30) else h2
    valid[rcut:] = False
    if NOM[nm][1] <= -30 and os.path.exists(S + "reom/lmref11.npz"):                                    # сверху: только выше подбородка (ниже — плечи)
        _L = np.load(S + "reom/lmref11.npz")
        if nm in _L.files: rcut = int(_L[nm][152][1] / DS) - 2; valid[rcut:] = False
    R[nm] = dict(hd=hd, valid=valid, h=h2, w=w2, rcut=rcut)
    jf = S + "reom/jaw11_%s.npz" % nm
    if os.path.exists(jf) and NOM[nm][1] > -30:                                                          # линия челюсти: кожа лица против кожи шеи
        zj = np.load(jf); rs = lambda M: np.asarray(Image.fromarray((M * 255).astype(np.uint8)).resize((w2, h2), Image.BILINEAR)) > 127
        Fd, Bd = rs(zj["F"]), rs(zj["B"]); EFB = Fd & ndi.binary_dilation(Bd, iterations=2)
        if EFB.sum() > 20:
            dJ = ndi.distance_transform_edt(~EFB); R[nm].update(sdJ=np.where(Fd, dJ, -dJ), EFB=EFB, FB=ndi.binary_dilation(Fd | Bd, iterations=2))
def model_points():
    V, T, Tm = eval_mesh(); keep = np.isin(Tm, ("ny_face", "hunter_skin", "ny_sclera", "ny_corner", "ny_iris", "ny_pupil")); T = T[keep]
    P0, P1, P2 = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; cen = (P0 + P1 + P2) / 3; ok = cen[:, 2] > E("ZCUT", 1.40); P0, P1, P2 = P0[ok], P1[ok], P2[ok]
    ar = 0.5 * np.linalg.norm(np.cross(P1 - P0, P2 - P0), axis=1); n = int(E("NSURF", 1500000)); ti = rng.choice(len(ar), n, p=ar / ar.sum()); r1 = np.sqrt(rng.random(n)); r2_ = rng.random(n)
    Q = (1 - r1)[:, None] * P0[ti] + (r1 * (1 - r2_))[:, None] * P1[ti] + (r1 * r2_)[:, None] * P2[ti]
    global QN; nr_ = np.cross(P1 - P0, P2 - P0); QN = (nr_ / (np.linalg.norm(nr_, axis=1, keepdims=True) + 1e-15))[ti]
    return V, Q
DCAM = E("DCAM", 2.0); HC = np.zeros(3)                                                               # перспектива: камера в DCAM м от центра головы HC
def proj(P, r2, u2):
    f2 = np.cross(u2, r2); Pc = P - HC; fac = DCAM / (DCAM + Pc @ f2) if DCAM > 0 else 1.0                       # ближе к камере — крупнее
    return (Pc @ r2) * fac + HC @ r2, -((Pc @ u2) * fac + HC @ u2)
def pfac(P, r2, u2):
    return DCAM / (DCAM + (P - HC) @ np.cross(u2, r2)) if DCAM > 0 else 1.0
def splat(P, r2, u2, pose, h, w):
    k, phi, tx, ty = pose; X, Y = proj(P, r2, u2); c, s_ = np.cos(phi), np.sin(phi); u = k * (c * X - s_ * Y) + tx; v = k * (s_ * X + c * Y) + ty
    ui = np.round(u).astype(int); vi = np.round(v).astype(int); ok = (ui >= 0) & (ui < w) & (vi >= 0) & (vi < h); return ui, vi, ok
def mask_of(Pall, r2, u2, pose, h, w):
    ui, vi, ok = splat(Pall, r2, u2, pose, h, w); m = np.zeros((h, w), bool); m[vi[ok], ui[ok]] = True
    m = ndi.binary_closing(m, iterations=2); return ndi.binary_fill_holes(m)
ZCM = E("ZCM", 1.50)
def view_masks(Pall, r2, u2, pose, r):
    hi = Pall[:, 2] >= ZCM; m = mask_of(Pall[hi], r2, u2, pose, r["h"], r["w"])
    lo = np.zeros((r["h"], r["w"]), bool); ui, vi, ok = splat(Pall[~hi], r2, u2, pose, r["h"], r["w"]); lo[vi[ok], ui[ok]] = True
    lo = ndi.binary_dilation(ndi.binary_closing(lo, iterations=2), iterations=int(E("LOD", 5)))
    va = r["valid"] & ~lo
    if (Bg - HC) @ np.cross(u2, r2) < E("BUNVIS", 0.02):                                               # пучок виден (не за головой) — его силуэт не сравниваем
        ub, vb, okb = splat(Bg[None], r2, u2, pose, r["h"], r["w"]); yy, xx = np.mgrid[0:r["h"], 0:r["w"]]
        rb = pose[0] * E("BUNR", 0.030); va &= ~((xx - ub[0]) ** 2 + (yy - vb[0]) ** 2 < rb * rb)
    return m, va
def iou(m, r, va=None):
    va = r["valid"] if va is None else va; A = m & va; B = r["hd"] & va; return (A & B).sum() / max((A | B).sum(), 1)
POSEF = S + os.environ.get("POSEF", "reom/poses11.json"); poses = json.load(open(POSEF)) if os.path.exists(POSEF) else {}
if E("POSE", 0): poses = {k_: v_ for k_, v_ in poses.items() if k_ not in refs}                                 # заново — только для REFS
# точки лица: на модели — луч фото анфас через точки лица на фото (lm3d_47 L) до поверхности; на снимках — reom/lmref11.npz
LMR = dict(np.load(S + "reom/lmref11.npz")); LPH = np.load(S + "reom/lm3d_47.npz")["L"]; LMW = E("LMW", 1.5)
LM_MID = [1, 2, 4, 6, 168, 0, 17, 152]; LM_L = [263, 362, 291, 386, 374]; LM_R = [33, 133, 61, 159, 145]
def model_lm():
    Vv, T, Tm = eval_mesh(); bvh = BVHTree.FromPolygons(Vv.tolist(), T.tolist()); W = np.full((len(LPH), 3), np.nan)
    for i, (u_, v_) in enumerate(LPH):
        o = Xc + rgt * (u_ - PW / 2) / s + dn * (v_ - PH / 2) / s - fwd * 0.3; h = bvh.ray_cast(Vector(o.tolist()), Vector(fwd.tolist()))
        if h[0] is not None: W[i] = h[0]
    return W
def lm_ids(nm):
    y0, p0 = NOM[nm]
    if nm not in LMR or abs(y0) > 75: return []
    if y0 > 25: return LM_MID + LM_L + [133]
    if y0 < -25: return LM_MID + LM_R + [362]
    return LM_MID + LM_L + LM_R
def lm_err(nm, r2, u2, pose):
    ids = lm_ids(nm)
    if not ids: return 0.0, 0.0
    P = WLM[ids]; ok = np.isfinite(P[:, 0]); k, phi, tx, ty = pose; X, Y = proj(P[ok], r2, u2); c, s_ = np.cos(phi), np.sin(phi)
    u = k * (c * X - s_ * Y) + tx; v = k * (s_ * X + c * Y) + ty; L = LMR[nm][ids][ok] / DS
    # только расположение точек (поворот/наклон головы): снять лучшее 2D-подобие (масштаб, крен, сдвиг) — размер и место задаёт силуэт
    zU = (u - u.mean()) + 1j * (v - v.mean()); zL = (L[:, 0] - L[:, 0].mean()) + 1j * (L[:, 1] - L[:, 1].mean())
    a_ = (np.conj(zU) @ zL) / (np.conj(zU) @ zU); d = np.abs(a_ * zU - zL); sp = np.sqrt((np.abs(zL) ** 2).mean())
    return float(np.median(d) / sp), float(np.median(d) * DS)
def fit_pose(nm, Pall):
    """Поза: старты по повороту (dy) и масштабу (KMULTI) короткими прогонами (MAXIT1), затем доводка лучшего (MAXIT)."""
    r = R[nm]; y0, p0 = NOM[nm]; hd = r["hd"]; ty_, tp_ = TOL[nm]
    KM = [float(x) for x in os.environ.get("KMULTI", "1.0").split(",")]
    SIMP = np.array([[0, 0, 1, 0, 0, 0], [6, 0, 1, 0, 0, 0], [0, 6, 1, 0, 0, 0], [0, 0, 1.06, 0, 0, 0], [0, 0, 1, 4, 0, 0], [0, 0, 1, 0, 12, 0], [0, 0, 1, 0, 0, 12.0]])
    def make(dy, k, tx, ty):
        def unpack(q):
            yy = float(np.clip(y0 + dy + q[0], y0 - ty_, y0 + ty_)); pp = float(np.clip(p0 + q[1], p0 - tp_, p0 + tp_))
            pen = (abs(y0 + dy + q[0] - yy) + abs(p0 + q[1] - pp)) * 0.01; return yy, pp, (k * q[2], np.radians(q[3]), tx + q[4], ty + q[5]), pen
        def obj(q):
            yy, pp, pose_, pen = unpack(q); r2_, u2_, _ = cam(yy, pp); m_, va_ = view_masks(Pall, r2_, u2_, pose_, r)
            return 1 - iou(m_, r, va_) + pen + LMW * lm_err(nm, r2_, u2_, pose_)[0]
        return obj, unpack
    starts = []
    for dy in ((-ty_ / 2, 0, ty_ / 2) if (ty_ > 6 and not lm_ids(nm)) else (0,)):                      # с точками лица поворот задают они
        r2, u2, f2 = cam(y0 + dy, p0); X, Y = proj(Pall, r2, u2)
        k0 = 1.0 / 0.0012; m0 = mask_of(Pall[Pall[:, 2] >= ZCM], r2, u2, (k0, 0, 1000 - k0 * X.mean(), 1000 - k0 * Y.mean()), 2000, 2000)
        kb = np.sqrt(hd.sum() / max(m0.sum(), 1)) / 0.0012 * E("K0", 1.0)
        ys2, xs2 = np.where(hd); top = ys2.min(); xc_ = xs2[ys2 < top + 0.25 * (ys2.max() - top)].mean()
        for km_ in KM:
            k = kb * km_; tx = xc_ - k * X[Y < Y.min() + 0.25 * (Y.max() - Y.min())].mean(); ty = top - k * Y.min()      # верх головы к верху головы
            obj, _ = make(dy, k, tx, ty)
            res = minimize(obj, SIMP[0], method="Nelder-Mead", options=dict(maxiter=int(E("MAXIT1", 70)), xatol=0.05, fatol=1e-4, initial_simplex=SIMP))
            starts.append((float(res.fun), dy, k, tx, ty, res.x))
    starts.sort(key=lambda t: t[0]); f0, dy, k, tx, ty, x0 = starts[0]; obj, unpack = make(dy, k, tx, ty)
    res = minimize(obj, x0, method="Nelder-Mead", options=dict(maxiter=int(E("MAXIT", 220)), xatol=0.05, fatol=1e-4, initial_simplex=x0 + (SIMP - SIMP[0]) * 0.5))
    yy, pp, pose_, pen = unpack(res.x); r2_, u2_, _ = cam(yy, pp); m_, va_ = view_masks(Pall, r2_, u2_, pose_, r)
    return dict(yaw=yy, pitch=pp, k=float(pose_[0]), phi=float(pose_[1]), tx=float(pose_[2]), ty=float(pose_[3]), iou=float(iou(m_, r, va_)), lm=lm_err(nm, r2_, u2_, pose_)[1], obj=float(res.fun))
def fit_pose_warm(nm, Pall, pv):
    r = R[nm]; y0, p0 = NOM[nm]; ty_, tp_ = TOL[nm]
    def unpack(q):
        yy = float(np.clip(pv["yaw"] + q[0], y0 - ty_, y0 + ty_)); pp = float(np.clip(pv["pitch"] + q[1], p0 - tp_, p0 + tp_))
        pen = (abs(pv["yaw"] + q[0] - yy) + abs(pv["pitch"] + q[1] - pp)) * 0.01
        return yy, pp, (pv["k"] * q[2], pv["phi"] + np.radians(q[3]), pv["tx"] + q[4], pv["ty"] + q[5]), pen
    def obj(q):
        yy, pp, pose_, pen = unpack(q); r2_, u2_, _ = cam(yy, pp); m_, va_ = view_masks(Pall, r2_, u2_, pose_, r)
        return 1 - iou(m_, r, va_) + pen + LMW * lm_err(nm, r2_, u2_, pose_)[0]
    S0 = np.array([[0, 0, 1, 0, 0, 0], [3, 0, 1, 0, 0, 0], [0, 3, 1, 0, 0, 0], [0, 0, 1.03, 0, 0, 0], [0, 0, 1, 2, 0, 0], [0, 0, 1, 0, 5, 0], [0, 0, 1, 0, 0, 5.0]])
    res = minimize(obj, S0[0], method="Nelder-Mead", options=dict(maxiter=int(E("MAXITW", 150)), xatol=0.05, fatol=1e-4, initial_simplex=S0))
    yy, pp, pose_, pen = unpack(res.x); r2_, u2_, _ = cam(yy, pp); m_, va_ = view_masks(Pall, r2_, u2_, pose_, r)
    return dict(yaw=yy, pitch=pp, k=float(pose_[0]), phi=float(pose_[1]), tx=float(pose_[2]), ty=float(pose_[3]), iou=float(iou(m_, r, va_)), lm=lm_err(nm, r2_, u2_, pose_)[1], obj=float(res.fun))
def zbuffer(P, r2, u2, pose, h, w):
    ui, vi, ok = splat(P, r2, u2, pose, h, w); dep = (P - HC) @ np.cross(u2, r2); sel = np.where(ok)[0]; lin = vi[sel] * w + ui[sel]
    o = np.lexsort((dep[sel], lin)); li = lin[o]; first = np.r_[True, li[1:] != li[:-1]]; ids = sel[o][first]; pix = li[first]
    zb = np.full(h * w, np.inf); zb[pix] = dep[ids]; idm = np.full(h * w, -1); idm[pix] = ids; return zb.reshape(h, w), idm.reshape(h, w)
def jaw_constraints(nm, pz, Q, kde_):
    """Контур челюсти модели: видимые точки, где поверхность ребром к камере (|n·v| мал), а за ними по нормали — шея (дальше);
    снимок: граница кожа лица / кожа шеи. Сдвиг — вдоль нормали контура на знаковое расстояние до границы снимка."""
    r = R[nm]
    if "sdJ" not in r or abs(((pz["yaw"] + 180) % 360) - 180) > E("JYAW", 95): return [], np.zeros((r["h"], r["w"]), bool)   # сзади линии челюсти нет
    r2, u2, f2 = cam(pz["yaw"], pz["pitch"]); f2 = np.cross(u2, r2); pose = (pz["k"], pz["phi"], pz["tx"], pz["ty"]); h, w = r["h"], r["w"]
    zb, idm = zbuffer(Q, r2, u2, pose, h, w); fin = np.isfinite(zb)
    zb2 = np.where(fin, zb, ndi.minimum_filter(np.where(fin, zb, 1e9), 3))
    ys, xs = np.where(idm >= 0); ids = idm[ys, xs]; P = Q[ids]; Nn = QN[ids]; zm = WLM[17, 2] + 0.005
    keep = (np.abs(Nn @ f2) < E("JNV", 0.15)) & (P[:, 2] > 1.50) & (P[:, 2] < zm)
    ys, xs, P, Nn = ys[keep], xs[keep], P[keep], Nn[keep]; keep = kde_.query(P)[0] > 0.015; ys, xs, P, Nn = ys[keep], xs[keep], P[keep], Nn[keep]
    nc = np.c_[Nn @ r2, -(Nn @ u2)]; nc /= np.linalg.norm(nc, axis=1, keepdims=True) + 1e-12                       # нормаль в осях кадра (X, Y вниз)
    c, s_ = np.cos(pz["phi"]), np.sin(pz["phi"]); ni = np.c_[c * nc[:, 0] - s_ * nc[:, 1], s_ * nc[:, 0] + c * nc[:, 1]]
    out = []; cm = np.zeros((h, w), bool); st = E("JSTEP", 3)
    for y_, x_, P_, n_c, n_i in zip(ys, xs, P, nc, ni):
        qx, qy = int(round(x_ + st * n_i[0])), int(round(y_ + st * n_i[1]))
        if not (0 <= qx < w and 0 <= qy < h) or not (zb2[qy, qx] < 1e8) or zb2[qy, qx] - zb[y_, x_] < E("DJ", 0.005): continue   # за контуром — шея, не фон
        if not r["FB"][y_, x_]: continue
        d = r["sdJ"][y_, x_]
        if abs(d) * DS > E("DMAXJ", 60): continue
        A2 = n_c * d / pz["k"]; out.append((P_, (A2[0] * r2 - A2[1] * u2) / pfac(P_, r2, u2), False)); cm[y_, x_] = True
    return out, cm
def contour_constraints(nm, pz, V, Q, HPs, earP):
    r = R[nm]; r2, u2, f2 = cam(pz["yaw"], pz["pitch"]); pose = (pz["k"], pz["phi"], pz["tx"], pz["ty"])
    Pall = np.r_[Q, HPs]; m, va = view_masks(Pall, r2, u2, pose, r)
    ins = ndi.distance_transform_edt(r["hd"]); outs = ndi.distance_transform_edt(~r["hd"]); sd = ins - outs           # + внутри снимка
    sm = ndi.gaussian_filter(m.astype(float), 2.0); gy, gx = np.gradient(sm)
    edge = m & ~ndi.binary_erosion(m) & ndi.binary_erosion(va, iterations=3)
    ev, eu = np.where(edge)
    ui, vi, ok = splat(Q, r2, u2, pose, r["h"], r["w"]); lin = np.where(ok, vi * r["w"] + ui, -1); order = np.argsort(lin); ls = lin[order]
    uh, vh, okh = splat(HPs, r2, u2, pose, r["h"], r["w"]); linh = np.where(okh, vh * r["w"] + uh, -1); oh = np.argsort(linh); lsh = linh[oh]
    c, s_ = np.cos(pz["phi"]), np.sin(pz["phi"]); out = []
    for y_, x_ in zip(ev, eu):
        nx, ny = -gx[y_, x_], -gy[y_, x_]; nn = np.hypot(nx, ny)
        if nn < 1e-6: continue
        nx, ny = nx / nn, ny / nn; d = sd[y_, x_]
        if abs(d) * DS > E("DMAXPX", 120): continue
        l0 = y_ * r["w"] + x_; a0, b0 = np.searchsorted(ls, l0), np.searchsorted(ls, l0 + 1)
        if b0 > a0: P = np.median(Q[order[a0:b0]], 0); hairp = False
        else:
            a1_, b1_ = np.searchsorted(lsh, l0), np.searchsorted(lsh, l0 + 1)
            if b1_ <= a1_: continue
            P = np.median(HPs[oh[a1_:b1_]], 0); hairp = True
        A2 = np.array([c * nx + s_ * ny, -s_ * nx + c * ny]) * d / pz["k"]                          # (ΔX, ΔY) в метрах
        dv = (A2[0] * r2 - A2[1] * u2) / pfac(P, r2, u2)
        out.append((P, dv, hairp))
    return out, m, sd, va
V, Q = model_points(); earP = ear_points(V); kde = cKDTree(earP); WLM = model_lm(); HC = Q[Q[:, 2] > 1.55].mean(0)
print("точки лица модели: найдено %d из %d; x(263 л. глаз нар.) %+.3f, x(33 пр. глаз нар.) %+.3f" % (np.isfinite(WLM[:, 0]).sum(), len(WLM), WLM[263, 0], WLM[33, 0]), flush=True)
HP = HP0.copy()
for nm in refs:
    if nm not in poses:
        Pall_ = np.r_[Q, HP[hsel]]; Pall_ = Pall_[rng.choice(len(Pall_), min(len(Pall_), int(E("NPOSE", 700000))), replace=False)]
        poses[nm] = fit_pose(nm, Pall_); json.dump(poses, open(os.environ.get("POSEOUT", POSEF), "w"), indent=1)
    p = poses[nm]; print("%s: поза поворот %+.1f°, наклон %+.1f°, крен %+.1f°, совпадение силуэтов (IoU) %.3f, точки лица %.0f px" % (nm, p["yaw"], p["pitch"], np.degrees(p["phi"]), p["iou"], p.get("lm", -1)), flush=True)
if os.environ.get("DIAG"):                                                                             # наложение: контур + точки лица
    for nm in refs:
        pz = poses[nm]; r = R[nm]; r2, u2, f2 = cam(pz["yaw"], pz["pitch"]); pose = (pz["k"], pz["phi"], pz["tx"], pz["ty"]); m, va = view_masks(np.r_[Q, HP[hsel]], r2, u2, pose, r)
        SC = 2; ph_ = Image.open(S + "ref11/%s.jpg" % nm).convert("RGB").resize((r["w"] * SC, r["h"] * SC), Image.LANCZOS); A_ = np.asarray(ph_).astype(float)
        up_ = lambda M: np.asarray(Image.fromarray(M.astype(np.uint8) * 255).resize((r["w"] * SC, r["h"] * SC), Image.NEAREST)) > 127
        eR = up_(r["hd"] & ~ndi.binary_erosion(r["hd"])); eM = up_(m & ~ndi.binary_erosion(m)); A_[eR] = [40, 230, 40]; A_[eM] = [255, 40, 40]
        jc_, jm_ = jaw_constraints(nm, pz, Q, kde)
        if "EFB" in r: A_[up_(r["EFB"])] = [40, 220, 255]
        A_[up_(jm_)] = [255, 40, 255]
        if jc_: print(nm, "челюсть: точек %d, |Δ| медиана %.1f мм" % (len(jc_), np.median([np.linalg.norm(c_[1]) for c_ in jc_]) * 1e3), flush=True)
        from PIL import ImageDraw
        im = Image.fromarray(A_.astype(np.uint8)); dr = ImageDraw.Draw(im); ids = lm_ids(nm) or (LM_MID + LM_L + LM_R if nm in LMR else [])
        for i in ids:
            P = WLM[i]
            if not np.isfinite(P[0]): continue
            X, Y = proj(P[None], r2, u2); X, Y = X[0], Y[0]; c, s_ = np.cos(pose[1]), np.sin(pose[1]); u = (pose[0] * (c * X - s_ * Y) + pose[2]) * SC; v = (pose[0] * (s_ * X + c * Y) + pose[3]) * SC
            dr.ellipse((u - 4, v - 4, u + 4, v + 4), outline=(255, 40, 40), width=2)
            if nm in LMR: L = LMR[nm][i] / DS * SC; dr.ellipse((L[0] - 4, L[1] - 4, L[0] + 4, L[1] + 4), outline=(40, 230, 40), width=2); dr.line((u, v, L[0], L[1]), fill=(255, 255, 0))
        im.save(S + "chk/_diag_%s%s.png" % (nm, os.environ.get("TAG", "")))
    sys.exit(0)
if os.environ.get("POSEONLY"): sys.exit(0)
# видимость анфас и контур анфас (для политики сдвигов)
lv = sub.levels
def frontal_policy(C):
    Vv, T, Tm = eval_mesh(); bvh = BVHTree.FromPolygons(Vv.tolist(), T.tolist()); vis = np.zeros(len(C), bool)
    for i in range(len(C)):
        h = bvh.ray_cast(Vector((C[i] - fwd * 0.3).tolist()), Vector(fwd.tolist())); vis[i] = h[0] is not None and np.linalg.norm(np.array(h[0]) - C[i]) < 1.5e-3
    u = PW / 2 + ((Vv - Xc) @ rgt) * s; v = PH / 2 + ((Vv - Xc) @ dn) * s; K_ = 2; Mf = np.zeros((PH * K_, PW * K_), bool)
    ok = (u > 0) & (u < PW) & (v > 0) & (v < PH); Mf[(v[ok] * K_).astype(int), (u[ok] * K_).astype(int)] = True; Mf = ndi.binary_fill_holes(ndi.binary_closing(Mf, iterations=3))
    dB = ndi.distance_transform_edt(Mf) / K_; uc = PW / 2 + ((C - Xc) @ rgt) * s; vc = PH / 2 + ((C - Xc) @ dn) * s
    nearB = ndi.map_coordinates(dB, [np.clip(vc * K_, 0, PH * K_ - 1), np.clip(uc * K_, 0, PW * K_ - 1)], order=1) < E("BND", 4)
    dBv = ndi.map_coordinates(dB, [np.clip(vc * K_, 0, PH * K_ - 1), np.clip(uc * K_, 0, PW * K_ - 1)], order=1); dBv[vc <= 15] = 99
    return vis, dBv
C = C0.copy(); nbr = None
mats_skip = otherv | ~skinv
# зона черт лица (брови–глаза–нос–рот) на фото анфас: на 3/4 снимках силуэт здесь — не черты (нос ≠ дальняя щека) → только профили
FZI = [70, 63, 105, 66, 107, 336, 296, 334, 293, 300, 33, 133, 362, 263, 159, 145, 386, 374, 1, 2, 98, 327, 168, 6, 4, 5, 195, 197, 61, 291, 0, 17, 13, 14, 78, 308]
_hp = LPH[FZI]; _hull = ConvexHull(_hp); POLY = _hp[_hull.vertices]; _PP = _Path(POLY)
def fzone(P):
    u_ = PW / 2 + ((P - Xc) @ rgt) * s; v_ = PH / 2 + ((P - Xc) @ dn) * s; q = np.c_[u_, v_]; dmin = np.full(len(P), np.inf)
    for i in range(len(POLY)):
        a_, b_ = POLY[i], POLY[(i + 1) % len(POLY)]; ab = b_ - a_; t = np.clip(((q - a_) @ ab) / (ab @ ab), 0, 1); dmin = np.minimum(dmin, np.linalg.norm(q - (a_ + t[:, None] * ab), axis=1))
    sd = np.where(_PP.contains_points(q), dmin, -dmin); t = np.clip((sd + E("FZM", 8)) / E("FZW", 20), 0, 1); front = ((P - HC) @ fwd) < -0.03
    return t * t * (3 - 2 * t) * front
# глаза: кожа у глазных яблок не двигается (веки не расходятся с глазом)
eyev = np.zeros(len(C0), bool)
for p_ in me.polygons:
    if mats[p_.material_index] in ("ny_sclera", "ny_iris", "ny_pupil", "ny_corner"): eyev[list(p_.vertices)] = True
kdeye = cKDTree(C0[eyev]) if eyev.any() else None
# сглаживание полей по сетке (соседи по рёбрам, только кожа)
from scipy import sparse as _sp
_ed = np.array([e.vertices[:] for e in me.edges]); _ok = ~mats_skip[_ed[:, 0]] & ~mats_skip[_ed[:, 1]]; _ed = _ed[_ok]
_Adj = _sp.coo_matrix((np.ones(2 * len(_ed)), (np.r_[_ed[:, 0], _ed[:, 1]], np.r_[_ed[:, 1], _ed[:, 0]])), shape=(len(C0), len(C0))).tocsr()
_deg = np.asarray(_Adj.sum(1)).ravel(); _Wn = _sp.diags(1 / np.maximum(_deg, 1)) @ _Adj
def lsmooth(X, it=None, lam=0.6):
    for _ in range(int(E("NSM", 8)) if it is None else it):
        Y = _Wn @ X; X = np.where((_deg > 0)[:, None] if X.ndim > 1 else (_deg > 0), (1 - lam) * X + lam * Y, X)
    return X
NP_ = int(E("PASSES", 3)); NR_ = 1 if os.environ.get("DRY") else int(E("ROUNDS", 1)); gp = 0
for rd in range(NR_):
    if rd > 0:                                                                                           # позы заново под новую форму (тёплый старт)
        me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update(); V, Q = model_points(); WLM = model_lm()
        Pall_ = np.r_[Q, HP[hsel]]; Pall_ = Pall_[rng.choice(len(Pall_), min(len(Pall_), int(E("NPOSE", 700000))), replace=False)]
        for nm in refs:
            poses[nm] = fit_pose_warm(nm, Pall_, poses[nm]); p = poses[nm]
            print("  раунд %d %s: поворот %+.1f°, наклон %+.1f°, IoU %.3f, точки лица %.0f px" % (rd + 1, nm, p["yaw"], p["pitch"], p["iou"], p["lm"]), flush=True)
        json.dump(poses, open(S + "reom/poses11_fit.json", "w"), indent=1)
    for it in range(NP_):
        me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update()
        V, Q = model_points(); HPs = HP[hsel]; earP = ear_points(V); kde = cKDTree(earP)
        cons = []; rep = []; c_prof = []; c_view = []
        for nm in refs:
            cs, m, sd, va = contour_constraints(nm, poses[nm], V, Q, HPs, earP)
            cs = [c_ for c_ in cs if kde.query(c_[0])[0] > E("EARX", 0.010) and np.linalg.norm(c_[0] - Bg) > E("BUNX", 0.040) and c_[0][2] > E("ZC2", 1.48)]
            prof = abs(abs(((poses[nm]["yaw"] + 180) % 360) - 180) - 90) < E("PROFTOL", 15)
            if cs:
                zw_ = fzone(np.array([c_[0] for c_ in cs])); cs = [c_ for c_, z_ in zip(cs, zw_) if z_ < 0.5 or prof]
            for c_ in cs: c_prof.append(prof); c_view.append(nm)
            jc, jm = jaw_constraints(nm, poses[nm], Q, kde) if E("JAW", 1) else ([], None); cs += jc; c_prof += [False] * len(jc); c_view += [nm] * len(jc)
            dd = np.array([np.linalg.norm(c_[1]) * np.sign(1) for c_ in cs]) * 1e3
            dj = np.array([np.linalg.norm(c_[1]) for c_ in jc]) * 1e3
            rep.append((nm, len(cs), np.median(dd) if len(dd) else 0, np.percentile(dd, 90) if len(dd) else 0, len(jc), np.median(dj) if len(dj) else 0)); cons += cs
            if gp == 0 or gp == NP_ * NR_ - 1:
                o = np.zeros((R[nm]["h"], R[nm]["w"], 3), np.uint8); o[R[nm]["hd"]] = [90, 90, 90]; o[m & ~R[nm]["hd"]] = [220, 60, 60]; o[R[nm]["hd"] & ~m] = [60, 200, 60]; o[~va] //= 3
                Image.fromarray(o).save(S + "chk/_sil11_%s_%d.png" % (nm, gp))
                ph_ = np.asarray(Image.open(S + "ref11/%s.jpg" % nm).convert("RGB").resize((R[nm]["w"], R[nm]["h"]), Image.LANCZOS)).astype(float)
                ph_[~va] *= 0.45; eR = R[nm]["hd"] & ~ndi.binary_erosion(R[nm]["hd"]); eM = m & ~ndi.binary_erosion(m)
                ph_[eR] = [40, 230, 40]; ph_[eM] = [255, 40, 40]
                if "EFB" in R[nm]: ph_[R[nm]["EFB"]] = [40, 220, 255]
                if jm is not None: ph_[jm] = [255, 40, 255]
                Image.fromarray(ph_.astype(np.uint8)).save(S + "chk/_sil11p_%s_%d.png" % (nm, gp))
        print("проход %d: " % (gp + 1) + "; ".join("%s %d т., |Δ| медиана %.1f мм, 90%% %.1f, челюсть %d т. %.1f мм" % r_ for r_ in rep), flush=True)
        if os.environ.get("DRY"): break
        Pc = np.array([c_[0] for c_ in cons]); Dc = np.array([c_[1] for c_ in cons]); c_prof = np.array(c_prof, bool); c_view = np.array(c_view)
        # --- общий решатель (наименьшие квадраты): гладкое поле сдвигов D по вершинам области, ограничения по контурам всех снимков ---
        from scipy.sparse.linalg import spsolve
        reg = ~mats_skip & (C[:, 2] > E("ZREG", 1.44)); ridx = np.where(reg)[0]; NR = len(ridx); pos = -np.ones(len(C), int); pos[ridx] = np.arange(NR)
        if kdeye is not None:
            dy_, _ = kdeye.query(C); eyew = np.clip((dy_ - E("EYE0", 0.005)) / E("EYEW", 0.010), 0, 1)
        else: eyew = np.ones(len(C))
        de_, _ = kde.query(C)
        rows, cols, vals, rhs = [], [], [], []; nrow = [0]
        def add_row(idx, coef, b):
            r_ = nrow[0]; rows.extend([r_] * len(idx)); cols.extend(idx); vals.extend(coef); rhs.append(b); nrow[0] += 1
        # гладкость: λs · (L D) по каждой координате; у ушей — жёстче (ухо смещается целиком)
        Lw = _Wn[ridx][:, :]; LS = E("LS", 1.0)
        for ii, vi in enumerate(ridx):
            nb = _Adj.indices[_Adj.indptr[vi]:_Adj.indptr[vi + 1]]; k_ = len(nb)
            if k_ == 0: continue
            wgt = LS * (E("LSEAR", 8.0) if de_[vi] < 0.012 else 1.0)
            for ax in range(3):
                idx = [3 * ii + ax]; coef = [-wgt]
                for nj in nb:
                    if pos[nj] >= 0: idx.append(3 * pos[nj] + ax); coef.append(wgt / k_)
                add_row(idx, coef, 0.0)
        # ограничения контуров: n·D(P) = t, D(P) — по 4 ближайшим вершинам области; вес — поровну на снимок
        kdr = cKDTree(C[ridx]); dd_, jj_ = kdr.query(Pc, k=4); ww_ = 1 / np.maximum(dd_, 1e-4); ww_ /= ww_.sum(1, keepdims=True)
        nview = {v_: (c_view == v_).sum() for v_ in set(c_view)}; LC = E("LC", 1.0); TMAX = E("TMAX", 0.008)
        zwP = fzone(Pc)
        for ci in range(len(Pc)):
            t = np.linalg.norm(Dc[ci])
            if t < 1e-6: continue
            n_ = Dc[ci] / t; t = min(t, TMAX); wc = LC * np.sqrt(400.0 / nview[c_view[ci]]) * (1.0 if (zwP[ci] < 0.5 or c_prof[ci]) else 0.0)
            if wc == 0: continue
            idx = []; coef = []
            for j_, w_ in zip(jj_[ci], ww_[ci]):
                for ax in range(3): idx.append(3 * j_ + ax); coef.append(wc * w_ * n_[ax])
            add_row(idx, coef, wc * t)
        # анфас: видимые вершины не сдвигаются в плоскости фото (кроме шеи ниже подбородка); у контура анфаса — без бокового
        vis, dBv = frontal_policy(C); zc_ = WLM[152, 2]; tn = np.clip((zc_ - E("NECKZ0", 0.008) - C[:, 2]) / E("NECKZW", 0.012), 0, 1); wn = tn * tn * (3 - 2 * tn)
        tl = np.clip((dBv - 2) / E("BNDW", 8), 0, 1); wl = tl * tl * (3 - 2 * tl); LF = E("LF", 30.0)
        for ii, vi in enumerate(ridx):
            if vis[vi]:
                w_ = LF * (1 - wn[vi])
                if w_ > 0:
                    add_row([3 * ii, 3 * ii + 1, 3 * ii + 2], list(w_ * rgt), 0.0); add_row([3 * ii, 3 * ii + 1, 3 * ii + 2], list(w_ * dn), 0.0)
            elif wl[vi] < 1:
                w_ = LF * (1 - wl[vi]) * (1 - wn[vi])
                if w_ > 0: add_row([3 * ii, 3 * ii + 1, 3 * ii + 2], list(w_ * rgt), 0.0)
            if eyew[vi] < 1:                                                                               # у глаз — на месте
                w_ = LF * (1 - eyew[vi])
                for ax in range(3): add_row([3 * ii + ax], [w_], 0.0)
        Am = _sp.csr_matrix((vals, (rows, cols)), shape=(nrow[0], 3 * NR)); bv = np.array(rhs)
        Mt = (Am.T @ Am + _sp.identity(3 * NR) * E("RIDGE", 1e-6)).tocsc(); x = spsolve(Mt, Am.T @ bv); Dsol = x.reshape(NR, 3)
        res_ = Am @ x - bv; print("   решатель: неизвестных %d, уравнений %d (контуров %d), невязка контуров медиана %.2f мм" % (3 * NR, nrow[0], len(Pc), np.median(np.abs(res_[-len(Pc):])) * 1e3 if len(Pc) else 0), flush=True)
        Dv = np.zeros_like(C); Dv[ridx] = Dsol * E("K", 0.8)
        n = np.linalg.norm(Dv, axis=1); cl = np.minimum(1, E("CLIP", 6) * 1e-3 / np.maximum(n, 1e-12)); Dv *= cl[:, None]
        # волосы — вслед за кожей
        kdc = cKDTree(C); dh, kh = kdc.query(HP, k=4); wh = 1 / np.maximum(dh, 1e-5); wh /= wh.sum(1, keepdims=True); HP += (Dv[kh] * wh[..., None]).sum(1)
        C = C + Dv
        print("   сдвиг: вершин %d, макс %.1f мм, сред %.2f мм (видимых анфас с ненулевым сдвигом %d)" % (int((n > 1e-5).sum()), (n * cl).max() * 1e3, (n * cl)[n > 1e-5].mean() * 1e3, int((vis & (n > 1e-5)).sum())), flush=True)
        gp += 1
if not os.environ.get("DRY"):
    me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update()
    hc.attributes["position"].data.foreach_set("vector", HP.astype(np.float32).ravel()); hc.update_tag()
    bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
