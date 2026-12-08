"""Кожа головы и шеи модели → на поверхность подогнанной головы MakeHuman (reom/mh_B.npz): нежёсткий ICP (точка–плоскость к MH +
лапласиан сетки, жёсткость убывает по итерациям — сначала форма в целом, затем черты MH), тело ниже ZB0 не меняется, плавный переход
до ZB1; уши — жёстко вслед за кожей вокруг; глазные яблоки — по глубине в глазницы MH (положение в кадре анфас как на фото);
внутренняя сторона век — вслед за веками, затем зазор с глазом не меньше GAP; рот, зубы и прочее — вслед за ближайшей кожей;
брови, ресницы, волосы — тоже.  python mh_morph.py -- in.blend out.blend   env: MHF, LSS, WD, ZB0, ZB1, GAP"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from scipy import sparse as sp
from scipy.sparse.linalg import spsolve
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
Z = np.load(S + os.environ.get("MHF", "reom/mh_B.npz")); MW = Z["W"]; eyeMH = {1: Z["eyeL"], -1: Z["eyeR"]}
sys.path.insert(0, S + "work"); import mh_lib as MH
_V0, _F = MH.load_base(); _TR = MH.tris(_F, ("body",)); MT = _TR[np.all(_V0[_TR, 1] > E("MHY", 4.9), axis=1)]               # голова и шея MH до плеч (не обрезанная у 1.53 м)
bvm = BVHTree.FromPolygons(MW.tolist(), MT.tolist()); print("поверхность MH: треугольников %d, низ z = %.3f м" % (len(MT), MW[np.unique(MT)][:, 2].min()))
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); a1, a2 = A_[:3, 0], A_[:3, 1]; rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
mats = [m.name.split(".")[0] if m else "" for m in me.materials]; C = np.array([v.co[:] for v in me.vertices]); nV = len(C)
vm = {}
for p in me.polygons:
    for v in p.vertices: vm.setdefault(v, set()).add(mats[p.material_index])
has = lambda i, sset: bool(vm.get(i)) and bool(vm[i] & sset)
skin = np.array([bool(vm.get(i)) and vm[i] <= {"ny_face", "hunter_skin"} for i in range(nV)])
eyev = np.array([has(i, {"ny_sclera", "ny_iris", "ny_pupil", "ny_corner"}) for i in range(nV)]); scl = np.array([has(i, {"ny_sclera"}) for i in range(nV)])
def sph(P):
    Am_ = np.c_[2 * P, np.ones(len(P))]; s_ = np.linalg.lstsq(Am_, (P ** 2).sum(1), rcond=None)[0]; c_ = s_[:3]; return c_, np.sqrt(s_[3] + c_ @ c_)
EC = {sg: sph(C[scl & (C[:, 0] * sg > 0)]) for sg in (1, -1)}
exec(open(S + "work/_earpts.py").read()); earP = ear_points(C); de, _ = cKDTree(earP).query(C)
ZB0, ZB1 = E("ZB0", 1.44), E("ZB1", 1.50); tz = np.clip((C[:, 2] - ZB0) / (ZB1 - ZB0), 0, 1); wbody = tz * tz * (3 - 2 * tz)
# шея — по радиусу от её оси (плечи и трапеция — тело, не трогаем); выше ZH — вся голова
_m = skin & (np.abs(C[:, 0]) < 0.01) & (np.abs(C[:, 2] - 1.52) < 0.006); cy = 0.5 * (C[_m, 1].min() + C[_m, 1].max()); cx = 0.0
_r = np.hypot(C[:, 0] - cx, (C[:, 1] - cy) * E("YK", 1.15)); tr = np.clip((E("RN1", 0.085) - _r) / (E("RN1", 0.085) - E("RN0", 0.068)), 0, 1)
th = np.clip((C[:, 2] - E("ZH0", 1.56)) / 0.04, 0, 1); wrad = np.maximum(tr * tr * (3 - 2 * tr), th * th * (3 - 2 * th)); wbody = wbody * wrad
print("ось шеи y = %.3f; вершин головы и шеи (вес > 0.5): %d" % (cy, ((wbody > 0.5) & skin).sum()))
reg = skin & (C[:, 2] > ZB0); ridx = np.where(reg)[0]; NR = len(ridx)
# внутренняя сторона век и кожа у самого глаза: без притяжения к MH (идёт вслед за веками)
nearEye = np.zeros(nV, bool)
for sg in (1, -1):
    c_, r_ = EC[sg]; nearEye |= (np.linalg.norm(C - c_, axis=1) < r_ + E("EYEX", 0.0025))
ed = np.array([e.vertices[:] for e in me.edges]); ed = ed[skin[ed[:, 0]] & skin[ed[:, 1]]]
Adj = sp.coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(nV, nV)).tocsr()
rows, cols, vals = [], [], []
for ii, vi in enumerate(ridx):
    nb = Adj.indices[Adj.indptr[vi]:Adj.indptr[vi + 1]]
    if not len(nb): continue
    rows.append(ii); cols.append(vi); vals.append(1.0)
    for nj in nb: rows.append(ii); cols.append(nj); vals.append(-1.0 / len(nb))
Lfull = sp.csr_matrix((vals, (rows, cols)), shape=(NR, nV)); Lr = Lfull[:, ridx]; delta = Lfull @ C; Lb = sp.kron(Lr, sp.identity(3)).tocsr()
Xfix = np.where(reg[:, None], 0.0, C); bL = (delta - (Lfull @ Xfix)).ravel()
# анфас 1 в 1: вершины, видимые на фото анфас, двигаются только вдоль луча камеры (по глубине)
_T = []
for p_ in me.polygons:
    vs_ = p_.vertices[:]
    for k_ in range(1, len(vs_) - 1): _T.append((vs_[0], vs_[k_], vs_[k_ + 1]))
_bvh = BVHTree.FromPolygons(C.tolist(), _T); me.calc_normals_split() if hasattr(me, "calc_normals_split") else None
Nv = np.array([v.normal[:] for v in me.vertices]); fac_ = Nv @ -fwd; vis = np.zeros(nV, bool)
for i in np.where((fac_ > 0.05) & (C[:, 2] > ZB0 - 0.05))[0]:
    o = C[i] - fwd * 0.4; h = _bvh.ray_cast(Vector(o.tolist()), Vector(fwd.tolist()))
    vis[i] = h[0] is not None and np.linalg.norm(np.array(h[0]) - C[i]) < 4e-4
tf = np.clip((fac_ - E("F0", 0.05)) / E("FW", 0.20), 0, 1); wfr = np.where(vis, tf * tf * (3 - 2 * tf), 0.0); print("видимых анфас вершин: %d (полная фиксация %d)" % (vis.sum(), (wfr > 0.99).sum()))
LS2 = E("LF2", 200.0); wf_r = wfr[ridx]; rr_ = np.repeat(np.arange(NR), 3); cc_ = np.arange(3 * NR)
Fx = sp.vstack([sp.csr_matrix((np.repeat(LS2 * wf_r, 3) * np.tile(ax_, NR), (rr_, cc_)), shape=(NR, 3 * NR)) for ax_ in (rgt, dn)]); bF = np.r_[LS2 * wf_r * (C[ridx] @ rgt), LS2 * wf_r * (C[ridx] @ dn)]
LSS = [float(x) for x in os.environ.get("LSS", "3,3,1.5,1,0.6,0.4,0.3,0.3").split(",")]; WD = E("WD", 1.0); LF = E("LF", 30.0); WT = E("WT", 0.05); X = C.copy()
wB = np.repeat(LF * (1 - wbody[ridx]), 3); Wb = sp.diags(wB); bB = wB * C[ridx].ravel()
for it, LS in enumerate(LSS):
    q = np.zeros((NR, 3)); nq = np.zeros((NR, 3)); dd = np.zeros(NR)
    for ii, vi in enumerate(ridx):
        h = bvm.find_nearest(Vector(X[vi].tolist())); q[ii] = h[0]; nq[ii] = h[1]; dd[ii] = h[3]
    wdat = WD * wbody[ridx] * (de[ridx] > E("EARX", 0.010)) * (dd < E("DMAX", 0.03)) * ~nearEye[ridx]
    Nb = sp.csr_matrix((np.repeat(wdat, 3) * nq.ravel(), (np.repeat(np.arange(NR), 3), np.arange(3 * NR))), shape=(NR, 3 * NR)); bN = wdat * (q * nq).sum(1)
    tw = np.repeat(WT * wdat, 3); Tg = sp.diags(tw); bT = tw * q.ravel()
    Am = sp.vstack([LS * Lb, Nb, Tg, Wb, Fx]).tocsr(); bv = np.r_[LS * bL, bN, bT, bB, bF]
    x = spsolve((Am.T @ Am + sp.identity(3 * NR) * 1e-10).tocsc(), Am.T @ bv); X[ridx] = x.reshape(NR, 3)
    k_ = wdat > 0.5
    print("итерация %d (жёсткость %.1f): до поверхности MH медиана %.2f мм, 90%% %.2f мм, макс %.1f мм" % (it + 1, LS, np.median(dd[k_]) * 1e3, np.percentile(dd[k_], 90) * 1e3, dd[k_].max() * 1e3), flush=True)
dd = np.array([bvm.find_nearest(Vector(X[vi].tolist()))[3] for vi in ridx]); k_ = (wbody[ridx] > 0.99) & (de[ridx] > 0.010) & ~nearEye[ridx]
print("итог: до поверхности MH медиана %.2f мм, 90%% %.2f мм, 99%% %.2f мм" % (np.median(dd[k_]) * 1e3, np.percentile(dd[k_], 90) * 1e3, np.percentile(dd[k_], 99) * 1e3))
D = X - C
# уши — жёстко вслед за кольцом кожи вокруг (20–30 мм)
for sg in (1, -1):
    side = (C[:, 0] * sg > 0.03); ear = side & (de < 0.012); ring = side & reg & (de > 0.020) & (de < 0.030) & (np.abs(C[:, 2] - earP[earP[:, 0] * sg > 0][:, 2].mean()) < 0.04)
    if ring.sum() > 10:
        w_ = np.clip((0.012 - de[ear]) / 0.006, 0, 1)[:, None]; D[ear] = D[ear] * (1 - w_) + D[ring].mean(0) * w_
        print("ухо %s: сдвиг %s мм (кольцо %d вершин)" % ("левое" if sg > 0 else "правое", np.round(D[ring].mean(0) * 1e3, 1), ring.sum()))
# глаза: по глубине (вдоль луча фото) — в глазницу MH; в кадре анфас — вслед за коррекцией фото (радужка на своём месте на фото)
from scipy import ndimage as ndi
s_ = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); LPH = np.load(S + "reom/lm3d_47.npz")["L"]; IRIS = {1: 473, -1: 468}
Dc = np.load(S + os.environ["WARP"])["Dc"] if os.environ.get("WARP") else None
def dfield(p):
    return np.array([ndi.map_coordinates(Dc[..., k], [[p[1] / 4], [p[0] / 4]], order=1, mode="nearest")[0] for k in (0, 1)])
for sg in (1, -1):
    ce, rr = EC[sg]; dlt = eyeMH[sg] - ce; dlt_d = (dlt @ fwd) * fwd; sel = eyev & (C[:, 0] * sg > 0)
    if Dc is not None:
        po_ = LPH[IRIS[sg]].astype(float); pn_ = po_.copy()
        for _ in range(20): pn_ = po_ - dfield(pn_)                                                               # новое место радужки: pn + d(pn) = po
        d2 = pn_ - po_; dlt_d = dlt_d + (d2[0] * rgt + d2[1] * dn) / s_; print("радужка %s: сдвиг в кадре %.2f px (%.2f мм)" % ("левая" if sg > 0 else "правая", np.linalg.norm(d2), np.linalg.norm(d2) / s_ * 1e3))
    D[sel] = dlt_d
    print("глаз %s: до центра MH %s мм (в кадре %.1f мм), сдвиг по глубине %.1f мм" % ("левый" if sg > 0 else "правый", np.round(dlt * 1e3, 1), np.linalg.norm(dlt - dlt_d) * 1e3, dlt @ fwd * 1e3))
# прочее (рот, зубы, язык...) — вслед за ближайшей кожей
rest = ~skin & ~eyev & (C[:, 2] > ZB0)
kd = cKDTree(C[reg]); dh, kh = kd.query(C[rest], k=6); wh = 1 / np.maximum(dh, 1e-5); wh /= wh.sum(1, keepdims=True); D[rest] = (D[reg][kh] * wh[..., None]).sum(1)
# зазор веко — глаз: кожа у глаза не ближе GAP к сфере белка
GAP = E("GAP", 0.0004); Xn = C + D
for sg in (1, -1):
    ce, rr = EC[sg]; ce2 = ce + D[eyev & (C[:, 0] * sg > 0)][0]; near = skin & (np.linalg.norm(Xn - ce2, axis=1) < rr + 0.006) & ((Xn - ce2) @ fwd < 0.004)
    dv = Xn[near] - ce2; dist = np.linalg.norm(dv, axis=1); bad = dist < rr + GAP
    print("веки %s: вершин у глаза %d, мин. зазор %.2f мм, ближе %.1f мм: %d" % ("левые" if sg > 0 else "правые", near.sum(), (dist.min() - rr) * 1e3, GAP * 1e3, bad.sum()))
    if bad.any():
        idx = np.where(near)[0][bad]; Xn[idx] = ce2 + dv[bad] / dist[bad, None] * (rr + GAP)
D = Xn - C
# лицо анфас: из MH — только крупная форма по глубине (сглаженный сдвиг), мелкий рельеф черт — прежний (совпадает с фото)
nsm = int(E("SMD", 25))
if nsm > 0:
    dz = D @ fwd; dzs = dz.copy(); An = Adj.copy(); An.data[:] = 1.0; degn = np.maximum(np.asarray(An.sum(1)).ravel(), 1)
    for _ in range(nsm): dzs = np.where(skin, 0.5 * dzs + 0.5 * (An @ dzs) / degn, dzs)
    wsm = wfr * skin; D += ((dzs - dz) * wsm)[:, None] * fwd[None]
    print("лицо: мелкий рельеф по глубине от MH убран (сглаживание %d), изменение до %.1f мм" % (nsm, np.abs((dzs - dz) * wsm).max() * 1e3))
# лицо анфас — полная глубина MH, черты MH совмещены с чертами фото (поле: точка фото → та же точка у MH в кадре анфас)
if os.environ.get("PAIRS"):
    from scipy.interpolate import RBFInterpolator
    Zp = np.load(S + os.environ["PAIRS"]); pn_, po_, kd_ = Zp["pnew"], Zp["pold"], Zp["kind"]; dm_ = np.linalg.norm(po_ - pn_, axis=1) / s_
    kp = ((kd_ == 0) | (kd_ == 2)) & (dm_ < 0.010); rbf = RBFInterpolator(po_[kp], pn_[kp] - po_[kp], kernel="thin_plate_spline", smoothing=2.0, neighbors=150)
    Xc_ = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"]); Pn = C + D; uv0 = np.c_[(Pn - Xc_) @ rgt * s_ + 565 / 2, (Pn - Xc_) @ dn * s_ + 768 / 2]
    sel = np.where((wfr > 0) & skin)[0]; q2 = uv0[sel] + rbf(uv0[sel]); zn = np.full(len(sel), np.nan)
    for j, (u_, v_) in enumerate(q2):
        o = Xc_ + rgt * (u_ - 565 / 2) / s_ + dn * (v_ - 768 / 2) / s_ - fwd * 0.4; h = bvm.ray_cast(Vector(o.tolist()), Vector(fwd.tolist()))
        if h[0] is not None: zn[j] = (np.array(h[0]) - Xc_) @ fwd
    zc_ = (Pn[sel] - Xc_) @ fwd; ok_ = np.isfinite(zn) & (np.abs(zn - zc_) < 0.015); dz_ = np.where(ok_, zn - zc_, 0.0)
    D[sel] += ((wfr[sel] * dz_))[:, None] * fwd[None]
    print("лицо: глубина MH с совмещёнными чертами — вершин %d, поправка медиана %.2f мм, макс %.1f мм" % (ok_.sum(), np.median(np.abs(dz_[ok_])) * 1e3, np.abs(dz_).max() * 1e3))
    Xn = C + D                                                                                           # зазор веко — глаз ещё раз (после новой глубины)
    for sg in (1, -1):
        ce, rr = EC[sg]; ce2 = ce + D[eyev & (C[:, 0] * sg > 0)][0]; near = skin & (np.linalg.norm(Xn - ce2, axis=1) < rr + 0.006) & ((Xn - ce2) @ fwd < 0.004)
        dv = Xn[near] - ce2; dist = np.linalg.norm(dv, axis=1); bad = dist < rr + GAP; idx = np.where(near)[0][bad]
        if bad.any(): t_ = (rr + GAP - dist[bad]); Xn[idx] -= fwd[None] * t_[:, None] * 1.0 / np.maximum(-(dv[bad] / dist[bad, None]) @ fwd, 0.3)[:, None]
        print("веки %s после глубины: ближе %.1f мм к глазу: %d — отодвинуты вдоль луча" % ("левые" if sg > 0 else "правые", GAP * 1e3, bad.sum()))
    D = Xn - C
for ax_ in (rgt, dn): D -= (wfr * (D @ ax_))[:, None] * ax_[None]
D[C[:, 2] < ZB0] = 0.0                                                                                      # тело — без изменений
pr = lambda X_: np.c_[X_ @ rgt, X_ @ dn] * 2751.0
dpx = np.linalg.norm(pr(C + D) - pr(C), axis=1); print("анфас: сдвиг в кадре у полностью фиксированных вершин макс %.4f px, у всех видимых медиана %.3f px" % (dpx[wfr > 0.99].max(), np.median(dpx[vis])))
print("сдвиг: макс %.1f мм; ниже основания шеи (z < %.2f) макс %.6f мм" % (np.linalg.norm(D, axis=1).max() * 1e3, ZB0, np.linalg.norm(D[C[:, 2] < ZB0], axis=1).max() * 1e3))
me.vertices.foreach_set("co", (C + D).astype(np.float32).ravel()); me.update()
kda = cKDTree(C)
for nmo in ("brows3d", "lashes3d", "hair3d"):
    ob = bpy.data.objects.get(nmo)
    if not ob: continue
    cd = ob.data; P = np.zeros(len(cd.points) * 3, np.float32); cd.attributes["position"].data.foreach_get("vector", P); P = P.reshape(-1, 3)
    dh, kh = kda.query(P, k=4); wh = 1 / np.maximum(dh, 1e-5); wh /= wh.sum(1, keepdims=True); P = P + (D[kh] * wh[..., None]).sum(1)
    cd.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel()); cd.update_tag(); print("%s: вслед за кожей" % nmo)
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
