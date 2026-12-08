"""Голова MakeHuman по фото, версия 2. Симметричные цели MH (голова, лицо, нос, рот, глаза, брови, щёки, подбородок, лоб, уши, шея —
без «двойного подбородка»). Голова стоит по оси тела: без поворота и крена, по центру (x=0), масштаб фиксирован; свободны наклон и сдвиг
вверх/вперёд. Данные: внутренние точки лица фото анфас (без овала — его привязка неверна), глубина точек модели (слабо), череп модели
под волосами (ICP), силуэты кожи на всех снимках ref11 и фото анфас (контур лица, челюсти, шеи, ушей — где граница снимка не волосы),
линия челюсти (кожа лица / кожа шеи). Пишет reom/mh_B.npz.  python mh_photo_fit2.py -- model.blend
env: IT, WLMK, WDEP, WCR, WSIL, WJAW, RABS, DIAG"""
import bpy, sys, os, json, numpy as np, glob
sys.path.insert(0, "/tmp/claude-0/s/704453742176/scratchpad/work"); import mh_lib as MH
from scipy.spatial import cKDTree
from scipy.optimize import lsq_linear
from scipy import ndimage as ndi
from mathutils.bvhtree import BVHTree
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); rng = np.random.default_rng(5)
V0, F = MH.load_base(); N = len(V0); TR = MH.tris(F, ("body",))
base = V0.copy()
for nm, w in (("universal-female-young-averagemuscle-averageweight", 1.0), ("asian-female-young", 0.5), ("caucasian-female-young", 0.5)):
    base += w * MH.load_target(MH.D + "targets/macrodetails/%s.target.gz" % nm, N)
files = []
for d_ in ("head", "neck", "cheek", "chin", "forehead", "ears", "nose", "mouth", "eyes", "eyebrows"):
    files += [f for f in sorted(glob.glob(MH.D + "targets/%s/*.target.gz" % d_)) if not any(x in f for x in ("double", "neck-trans", "neck-height", "head-trans-in", "head-trans-out", "nose-trans-in", "nose-trans-out", "mouth-trans-in", "mouth-trans-out"))]   # боковые сдвиги — несимметричны
nm_of = lambda f: os.path.basename(f)[:-10]
XT = os.environ.get("EXCLT", "").split()                                                                   # исключённые цели (складки, возраст)
files = [f for f in files if not any(nm_of(f).endswith(x) for x in XT)]
byname = {nm_of(f): f for f in files}; names = []; TG = []
for n_, f in byname.items():
    if n_.startswith("r-"): continue
    if n_.startswith("l-"):
        fr = byname.get("r-" + n_[2:])
        if fr is None: continue
        TG.append(MH.load_target(f, N) + MH.load_target(fr, N)); names.append("lr-" + n_[2:])
    else: TG.append(MH.load_target(f, N)); names.append(n_)
avg = MH.load_target(MH.D + "targets/macrodetails/universal-female-young-averagemuscle-averageweight.target.gz", N)
for nm in ("universal-female-young-averagemuscle-maxweight", "universal-female-young-averagemuscle-minweight"):
    TG.append(MH.load_target(MH.D + "targets/macrodetails/%s.target.gz" % nm, N) - avg); names.append(nm)
TG = np.stack(TG); print("симметричных целей: %d" % len(TG), flush=True)
body = np.unique(TR); headv = body[V0[body, 1] > 5.75]; tri_head = TR[np.all(np.isin(TR, headv), axis=1)]
# штраф бугристости: лапласиан смещения от целей по вершинам головы (плавные изменения — свободно, местные бугры — дорого)
WLAP = E("WLAP", 0.0)
if WLAP > 0:
    from scipy import sparse as _sp
    _ed = np.r_[tri_head[:, [0, 1]], tri_head[:, [1, 2]], tri_head[:, [2, 0]]]; _A = _sp.coo_matrix((np.ones(len(_ed)), (_ed[:, 0], _ed[:, 1])), shape=(N, N)).tocsr(); _A = ((_A + _A.T) > 0).astype(float)
    _deg = np.asarray(_A.sum(1)).ravel(); _Lap = (_sp.identity(N) - _sp.diags(1 / np.maximum(_deg, 1)) @ _A).tocsr()[headv]
    LT = np.stack([_Lap @ T_ for T_ in TG]); print("штраф бугристости: вес %.2f, вершин %d" % (WLAP, len(headv)), flush=True)
OPP = [("-decr", "-incr"), ("-in", "-out"), ("-up", "-down"), ("-forward", "-backward"), ("-compress", "-uncompress"), ("-concave", "-convex"), ("-backward", "-forward")]
nidx = {n_: i for i, n_ in enumerate(names)}; pair = -np.ones(len(names), int)
for i, n_ in enumerate(names):
    for a_, b_ in OPP + [(y, x) for x, y in OPP]:
        if n_.endswith(a_) and (n_[:-len(a_)] + b_) in nidx: pair[i] = nidx[n_[:-len(a_)] + b_]
# привязка точек лица; овал лица — не используем (на рендере анфас луч скользит по краю и попадает не туда)
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
BROWS = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46, 300, 293, 334, 296, 336, 285, 295, 282, 283, 276]     # брови: на MH это гребень без волос — не та же точка, что брови на фото
B = np.load(S + os.environ.get("BIND", "reom/mh_lm_bind2.npz")); btri, bbc = B["tri"], B["bc"]; okb = btri >= 0; use = okb.copy(); use[OVAL] = False; use[BROWS] = False
TLM = B["TR"][btri[use]]; BCLM = bbc[use]; LMI = np.where(use)[0]
# фото анфас (орто) и модель
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2))
rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); up = -dn; fwd = np.cross(up, rgt); fwd /= np.linalg.norm(fwd)
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"]); PW, PH = Image.open(S + "nw/photo.jpg").size; LPH = np.load(S + "reom/lm3d_47.npz")["L"]
Lph = LPH[use]; uph = (Lph[:, 0] - PW / 2) / s; vph = (Lph[:, 1] - PH / 2) / s
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; sub = bo.modifiers["sub"]; sub.levels = sub.render_levels; bo.modifiers["photo_uv"].show_viewport = False
dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh(); mats = [m.name.split(".")[0] if m else "" for m in bo.data.materials]
Vm = np.array([v.co[:] for v in em.vertices]); Tm = []; Tmm = []
for p in em.polygons:
    vs = p.vertices[:]
    for k in range(1, len(vs) - 1): Tm.append((vs[0], vs[k], vs[k + 1])); Tmm.append(mats[p.material_index])
Tm = np.array(Tm); Tmm = np.array(Tmm); bvh = BVHTree.FromPolygons(Vm.tolist(), Tm.tolist())
dep = np.full(len(Lph), np.nan)
for j, (u_, v_) in enumerate(Lph):
    o = Xc + rgt * (u_ - PW / 2) / s + dn * (v_ - PH / 2) / s - fwd * 0.3; h = bvh.ray_cast(Vector(o.tolist()), Vector(fwd.tolist()))
    if h[0] is not None: dep[j] = (np.array(h[0]) - Xc) @ fwd
skin = np.isin(Tmm, ("ny_face", "hunter_skin")); P0, P1, P2 = Vm[Tm[:, 0]], Vm[Tm[:, 1]], Vm[Tm[:, 2]]; cen = (P0 + P1 + P2) / 3
arT = 0.5 * np.linalg.norm(np.cross(P1 - P0, P2 - P0), axis=1)
ar = arT * (skin & (cen[:, 2] > 1.60)); n_s = 15000; ti = rng.choice(len(ar), n_s, p=ar / ar.sum())
r1 = np.sqrt(rng.random(n_s)); r2 = rng.random(n_s); Qm = (1 - r1)[:, None] * P0[ti] + (r1 * (1 - r2))[:, None] * P1[ti] + (r1 * r2)[:, None] * P2[ti]
Nm = np.cross(P1 - P0, P2 - P0)[ti]; Nm /= np.linalg.norm(Nm, axis=1, keepdims=True) + 1e-12; hc_ = Qm.mean(0); Nm[((Qm - hc_) * Nm).sum(1) < 0] *= -1
browz = np.nanmax([(Xc + rgt * (LPH[i][0] - PW / 2) / s + dn * (LPH[i][1] - PH / 2) / s)[2] for i in (70, 105, 336, 334)])
Zh = np.load(S + "reom/hair_roots.npz"); cH = Zh["cH"]; Bg = Zh["Bg"]
crane = (Qm[:, 2] > browz + 0.02) | ((Qm - cH) @ fwd > 0.0) & (Qm[:, 2] > 1.64)
Qc, Nc = Qm[crane][::2], Nm[crane][::2]; print("точек черепа модели: %d; точек лица: %d (без овала)" % (len(Qc), len(LMI)), flush=True)
# центр перспективы — как в sil12 (центр поверхности головы выше 1.55)
eyes_ = np.isin(Tmm, ("ny_face", "hunter_skin", "ny_sclera", "ny_corner", "ny_iris", "ny_pupil")); wHC = arT * eyes_ * (cen[:, 2] > 1.55); HC = (cen * wHC[:, None]).sum(0) / wHC.sum()
exec(open(S + "work/_earpts.py").read()); C0 = np.array([v.co[:] for v in bo.data.vertices]); kdear = cKDTree(ear_points(C0))
z17 = (Xc + rgt * (LPH[17][0] - PW / 2) / s + dn * (LPH[17][1] - PH / 2) / s)[2]
# ---------- виды ----------
NOM = {"g1687": (88, 0), "g1688": (88, 0), "g1689": (-88, 0), "g1690": (-88, 0), "g1691": (180, 0), "g1692": (180, 0), "g1693": (130, 0), "g1695": (-130, 0),
       "g1694": (-33, 6), "g1697": (0, -45), "g1698": (0, -45), "g1699": (-1, 20), "g1700": (0, 31), "g1701": (-7, 27),
       "g1702": (45, -10), "g1703": (40, -8), "g1704": (-40, -5), "g1705": (-60, -3), "g1706": (140, 0), "g1707": (110, 0), "g1708": (-105, 0),
       "g1709": (180, 0), "g1711": (0, -55), "g1712": (0, -35), "g1714": (80, 0), "g1715": (60, -8), "g1716": (-70, -3),
       "g1717": (0, -45), "g1719": (0, -55), "g1720": (55, 5), "g1721": (75, 20), "g1722": (-70, 25), "g1723": (-85, 20), "g1724": (-60, -5),
       "g1725": (-80, 0), "g1727": (-60, -10), "g1729": (-145, 0), "g1732": (0, -45), "g1733": (0, -78)}
EXCL = os.environ.get("EXCL", "g1697 g1711 g1719 g1732 g1733").split(); refs = [k_ for k_ in NOM if k_ not in EXCL]; DS = 4; DCAM = 2.0
poses = json.load(open(S + os.environ.get("POSES", "reom/poses11.json")))
def cam(yaw, pitch):
    Ry = Matrix.Rotation(np.radians(yaw), 3, Vector(up.tolist())); r2 = np.array(Ry @ Vector(rgt.tolist())); f2 = np.array(Ry @ Vector(fwd.tolist()))
    Rp = Matrix.Rotation(np.radians(pitch), 3, Vector(r2.tolist())); u2 = np.array(Rp @ Vector(up.tolist())); return r2, u2
rs_ = lambda M, w2, h2: np.asarray(Image.fromarray((M * 255).astype(np.uint8)).resize((w2, h2), Image.BILINEAR)) > 127
class View:
    pass
VIEWS = []
for nm in refs:
    z = np.load(S + "reom/seg11_%s.npz" % nm); H, W = z["head"].shape; h2, w2 = H // DS, W // DS; v = View(); v.nm = nm; v.h, v.w = h2, w2
    v.hd = rs_(z["head"], w2, h2); cl = rs_(z["cloth"], w2, h2); v.hair = ndi.binary_dilation(rs_(z["hair"], w2, h2), iterations=3)
    va = ~ndi.binary_dilation(cl, iterations=3); va[:2] = va[-2:] = False; va[:, :2] = va[:, -2:] = False
    cc = np.where(cl[:, int(w2 * 0.2):int(w2 * 0.8)].any(1))[0]; rcut = cc.min() - 2 if (len(cc) and NOM[nm][1] > -30) else h2; va[rcut:] = False
    v.valid = va; pz = poses[nm]; v.yaw = pz["yaw"]; r2, u2 = cam(pz["yaw"], pz["pitch"]); f2 = np.cross(u2, r2); k, phi, tx, ty = pz["k"], pz["phi"], pz["tx"], pz["ty"]; c, s_ = np.cos(phi), np.sin(phi)
    def uv(P, r2=r2, u2=u2, f2=f2, k=k, c=c, s_=s_, tx=tx, ty=ty):
        Pc = P - HC; fac = DCAM / (DCAM + Pc @ f2); X = (Pc @ r2) * fac + HC @ r2; Y = -((Pc @ u2) * fac + HC @ u2); return k * (c * X - s_ * Y) + tx, k * (s_ * X + c * Y) + ty
    v.uv = uv; v.f2 = f2; v.pxm = k                                                                        # пикселей на метр (у центра)
    v.bun = (Bg - HC) @ f2 < 0.02; v.bunr = k * 0.030
    jf = S + "reom/jaw11_%s.npz" % nm
    if os.path.exists(jf) and NOM[nm][1] > -30 and abs(((pz["yaw"] + 180) % 360) - 180) <= 95:
        zj = np.load(jf); Fd, Bd = rs_(zj["F"], w2, h2), rs_(zj["B"], w2, h2); EFB = Fd & ndi.binary_dilation(Bd, iterations=2)
        if EFB.sum() > 20: dJ = ndi.distance_transform_edt(~EFB); v.sdJ = np.where(Fd, dJ, -dJ); v.FB = ndi.binary_dilation(Fd | Bd, iterations=2); v.EFB = EFB
    v.L = None
    if os.path.exists(S + "reom/lmref11.npz"):
        _LR = np.load(S + "reom/lmref11.npz")
        if nm in _LR.files and abs(((pz["yaw"] + 180) % 360) - 180) < 100: v.L = _LR[nm] / DS
    VIEWS.append(v)
# фото анфас
zf = np.load(S + "reom/seg_front.npz"); v = View(); v.nm = "front"; v.h, v.w = PH, PW; v.hd = zf["head"]; v.hair = ndi.binary_dilation(zf["hair"], iterations=6)
va = ~ndi.binary_dilation(zf["cloth"], iterations=8); va[:4] = va[-4:] = False; va[:, :4] = va[:, -4:] = False; v.valid = va; v.yaw = 0.0
v.uv = lambda P: (PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s); v.f2 = fwd; v.pxm = s; v.bun = False; v.L = None
EFB = zf["F"] & ndi.binary_dilation(zf["B"], iterations=3); dJ = ndi.distance_transform_edt(~EFB); v.sdJ = np.where(zf["F"], dJ, -dJ); v.FB = ndi.binary_dilation(zf["F"] | zf["B"], iterations=3); v.EFB = EFB
VIEWS.append(v)
for v in VIEWS:
    ins = ndi.distance_transform_edt(v.hd); outs = ndi.distance_transform_edt(~v.hd); v.sd = ins - outs
print("видов: %d (снимков %d + анфас)" % (len(VIEWS), len(refs)), flush=True)
def back(v, P, du, dv_):
    """3D-сдвиг в плоскости вида, дающий сдвиг (du, dv) пикселей в кадре (численно)."""
    e = 1e-4; f2 = v.f2; a_ = np.cross(f2, [0, 0, 1.0]); a_ /= np.linalg.norm(a_); b_ = np.cross(f2, a_)
    u0, v0 = v.uv(P[None]); ua, va_ = v.uv((P + e * a_)[None]); ub, vb = v.uv((P + e * b_)[None])
    J = np.array([[ua[0] - u0[0], ub[0] - u0[0]], [va_[0] - v0[0], vb[0] - v0[0]]]) / e; x = np.linalg.solve(J, [du, dv_]); return x[0] * a_ + x[1] * b_
# выборка точек поверхности головы MH (фиксированные барицентрические)
arM = None; NSMP = int(E("NSMP", 600000))
def mh_samples(Wx):
    global arM, STI, SBC
    if arM is None:
        Q0, Q1, Q2 = Wx[tri_head[:, 0]], Wx[tri_head[:, 1]], Wx[tri_head[:, 2]]; arM = 0.5 * np.linalg.norm(np.cross(Q1 - Q0, Q2 - Q0), axis=1)
        STI = rng.choice(len(arM), NSMP, p=arM / arM.sum()); r1_ = np.sqrt(rng.random(NSMP)); r2_ = rng.random(NSMP); SBC = np.c_[1 - r1_, r1_ * (1 - r2_), r1_ * r2_]
    T_ = tri_head[STI]; P = (Wx[T_] * SBC[..., None]).sum(1); Q0, Q1, Q2 = Wx[tri_head[:, 0]], Wx[tri_head[:, 1]], Wx[tri_head[:, 2]]
    Nt = np.cross(Q1 - Q0, Q2 - Q0); Nt /= np.linalg.norm(Nt, axis=1, keepdims=True) + 1e-15; Nn = Nt[STI]; cc_ = P.mean(0)
    if ((P - cc_) * Nn).sum(1).mean() < 0: Nn = -Nn
    return P, Nn
def view_constraints(v, P, Nn, want_diag=False):
    """Силуэт кожи и линия челюсти: список (индекс выборки, направление 3D, величина м)."""
    u, w_ = v.uv(P); ui = np.round(u).astype(int); vi = np.round(w_).astype(int); ok = (ui >= 0) & (ui < v.w) & (vi >= 0) & (vi < v.h)
    m = np.zeros((v.h, v.w), bool); m[vi[ok], ui[ok]] = True; m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=2))
    va = v.valid.copy()
    if v.bun:
        ub, vb = v.uv(Bg[None]); yy, xx = np.mgrid[0:v.h, 0:v.w]; va &= ~((xx - ub[0]) ** 2 + (yy - vb[0]) ** 2 < v.bunr ** 2)
    dep_ = (P - HC) @ v.f2; sel = np.where(ok)[0]; lin = vi[sel] * v.w + ui[sel]; o = np.lexsort((dep_[sel], lin)); li = lin[o]; first = np.r_[True, li[1:] != li[:-1]]
    zb = np.full(v.h * v.w, np.inf); idm = np.full(v.h * v.w, -1); zb[li[first]] = dep_[sel[o][first]]; idm[li[first]] = sel[o][first]; zb = zb.reshape(v.h, v.w); idm = idm.reshape(v.h, v.w)
    ndot = np.abs(Nn @ v.f2); order = np.argsort(lin); ls = lin[order]
    sm = ndi.gaussian_filter(m.astype(float), 2.0); gy, gx = np.gradient(sm); edge = m & ~ndi.binary_erosion(m) & ndi.binary_erosion(va, iterations=3)
    out_s = []; out_j = []; st = 1 if v.nm != "front" else 2
    for y_, x_ in zip(*np.where(edge)):
        nx, ny = -gx[y_, x_], -gy[y_, x_]; nn = np.hypot(nx, ny)
        if nn < 1e-6: continue
        nx, ny = nx / nn, ny / nn; d = v.sd[y_, x_]; bx, by = int(round(x_ + nx * d)), int(round(y_ + ny * d))
        if not (0 <= bx < v.w and 0 <= by < v.h) or v.hair[by, bx] or v.hair[y_, x_] or not va[by, bx]: continue     # граница снимка — волосы: не сравниваем
        l0 = y_ * v.w + x_; a0, b0 = np.searchsorted(ls, l0), np.searchsorted(ls, l0 + 1)
        if b0 <= a0: continue
        cand = sel[order[a0:b0]]; i_ = cand[np.argmin(ndot[cand])]
        if P[i_, 2] < 1.46: continue
        dv3 = back(v, P[i_], nx * d, ny * d); mg = np.linalg.norm(dv3)
        if mg > E("DMAXS", 0.02) or mg < 1e-7: continue
        out_s.append((i_, dv3 / mg, mg))
    cmJ = np.zeros((v.h, v.w), bool)
    if hasattr(v, "sdJ"):
        zb2 = np.where(np.isfinite(zb), zb, ndi.minimum_filter(np.where(np.isfinite(zb), zb, 1e9), 3))
        ys, xs = np.where(idm >= 0); ids = idm[ys, xs]; keep = (ndot[ids] < E("JNV", 0.15)) & (P[ids, 2] > 1.50) & (P[ids, 2] < z17 + 0.005) & (kdear.query(P[ids])[0] > 0.015)
        for y_, x_, i_ in zip(ys[keep], xs[keep], ids[keep]):
            n3 = Nn[i_] - (Nn[i_] @ v.f2) * v.f2; u0, w0 = v.uv(P[i_][None]); u1, w1 = v.uv((P[i_] + 1e-3 * n3)[None]); ni = np.array([u1[0] - u0[0], w1[0] - w0[0]]); nl = np.linalg.norm(ni)
            if nl < 1e-9: continue
            ni /= nl; qx, qy = int(round(x_ + st * 3 * ni[0])), int(round(y_ + st * 3 * ni[1]))
            if not (0 <= qx < v.w and 0 <= qy < v.h) or not (zb2[qy, qx] < 1e8) or zb2[qy, qx] - zb[y_, x_] < 0.005 or not v.FB[y_, x_]: continue
            d = v.sdJ[y_, x_]
            if abs(d) / v.pxm > E("DMAXJ", 0.015): continue
            dv3 = back(v, P[i_], ni[0] * d, ni[1] * d); mg = np.linalg.norm(dv3)
            if mg < 1e-7: continue
            out_j.append((i_, dv3 / mg, mg)); cmJ[y_, x_] = True
    if want_diag: return out_s, out_j, m, va, cmJ
    return out_s, out_j
# ---------- начальное совмещение: только наклон, сдвиг (x=0), масштаб ----------
Wb = MH.to_world(base); LM_in = np.array([33, 133, 362, 263, 1, 2, 61, 291, 0, 17, 168, 6, 4]); sel = np.isin(LMI, LM_in) & np.isfinite(dep)
Pph3 = Xc[None] + np.outer(uph, rgt) + np.outer(vph, dn) + np.outer(np.nan_to_num(dep), fwd); Pmh3 = (Wb[TLM] * BCLM[..., None]).sum(1)
ma, mb = Pmh3[sel].mean(0), Pph3[sel].mean(0); A0, B0 = Pmh3[sel] - ma, Pph3[sel] - mb
best = None
for ang in np.radians(np.arange(-15, 15.1, 0.5)):
    Rx = np.array(Matrix.Rotation(ang, 3, "X")); A1 = A0 @ Rx.T; sc_ = (A1 * B0).sum() / (A1 ** 2).sum(); e_ = np.linalg.norm(sc_ * A1 - B0, axis=1).mean()
    if best is None or e_ < best[0]: best = (e_, ang, sc_, Rx)
_, ang0, sc, R = best; t = mb - sc * R @ ma; t[0] = 0.0; sc *= E("SCK", 1.0)
print("совмещение: наклон %.1f°, масштаб %.3f, остаток %.1f мм" % (np.degrees(ang0), sc, best[0] * 1e3), flush=True)
world = lambda X: sc * MH.to_world(X) @ R.T + t
w = np.zeros(len(TG)); lock = np.zeros(len(TG), bool)
if os.environ.get("INIT"):
    Z0 = np.load(S + os.environ["INIT"]); sc, R, t = float(Z0["sc"]), Z0["R"], Z0["t"]; ix0 = {n_: i for i, n_ in enumerate(Z0["names"])}
    w = np.array([Z0["w"][ix0[n_]] if n_ in ix0 else 0.0 for n_ in names]); print("начало из %s (целей перенесено %d из %d)" % (os.environ["INIT"], sum(n_ in ix0 for n_ in names), len(names)))
_ = 0; WL, WD, WC, WS, WJ = E("WLMK", 1.0), E("WDEP", 0.3), E("WCR", 1.0), E("WSIL", 0.5), E("WJAW", 0.7)
hub = lambda r_, d0=0.004: min(1.0, d0 / max(abs(r_), 1e-9)) ** 0.5
NX = 6                                                                                                     # поворот (x наклон, y крен, z поворот), сдвиг xyz
RB = E("ROTB", 0.0) + 1e-9
for it in range(int(E("IT", 16))):
    Wx = world(base + np.tensordot(w, TG, 1)); TGw = np.stack([sc * MH.to_world(T_) @ R.T for T_ in TG]); cen_ = Wx[headv].mean(0)
    def simJ(p, n_): xr = p - cen_; return [np.cross(e_, xr) @ n_ for e_ in np.eye(3)] + list(n_)
    rows = []; rhs = []; st_ = {}
    Pl = (Wx[TLM] * BCLM[..., None]).sum(1); Jl = (TGw[:, TLM, :] * BCLM[None, ..., None]).sum(2); rl = []
    for j in range(len(Pl)):
        for ax, tgt, wgt in ((rgt, uph[j] + Xc @ rgt, WL), (dn, vph[j] + Xc @ dn, WL), (fwd, (dep[j] + Xc @ fwd) if np.isfinite(dep[j]) else None, WD)):
            if tgt is None: continue
            r_ = tgt - Pl[j] @ ax; hb = hub(r_); rows.append(wgt * hb * np.r_[Jl[:, j, :] @ ax, simJ(Pl[j], ax)]); rhs.append(wgt * hb * r_)
            if ax is not fwd: rl.append(abs(r_))
    Hb = BVHTree.FromPolygons(Wx.tolist(), tri_head.tolist()); rc = []
    for q, nq in zip(Qc, Nc):
        h = Hb.find_nearest(Vector(q.tolist()))
        if h[0] is None or h[3] > 0.02: continue
        tv = tri_head[h[2]]; A3 = Wx[tv]; hp = np.array(h[0]); v0_, v1_, v2_ = A3[1] - A3[0], A3[2] - A3[0], hp - A3[0]
        d00, d01, d11 = v0_ @ v0_, v0_ @ v1_, v1_ @ v1_; d20, d21 = v2_ @ v0_, v2_ @ v1_; den = d00 * d11 - d01 * d01 + 1e-18; bv_ = (d11 * d20 - d01 * d21) / den; bw_ = (d00 * d21 - d01 * d20) / den
        bc = np.array([1 - bv_ - bw_, bv_, bw_]); nrm = np.array(h[1]); r_ = (q - hp) @ nrm; rc.append(abs(r_)); hb = hub(r_)
        rows.append(WC * hb * np.r_[(TGw[:, tv, :] * bc[None, :, None]).sum(1) @ nrm, simJ(hp, nrm)]); rhs.append(WC * hb * r_)
    # точки лица на снимках 3/4 и в профиль: надёжные (нос, губы, уголки глаз и рта), видимые
    RELI = [1, 2, 4, 6, 168, 0, 17, 13, 14, 263, 362, 291, 386, 374, 33, 133, 61, 159, 145]; WLV = E("WLMV", 0.0); rmv = []
    if WLV > 0:
        NLt = np.cross(Wx[TLM[:, 1]] - Wx[TLM[:, 0]], Wx[TLM[:, 2]] - Wx[TLM[:, 0]]); NLt /= np.linalg.norm(NLt, axis=1, keepdims=True)
        if (NLt @ -fwd).mean() < 0: NLt = -NLt
        for v in VIEWS:
            if v.L is None: continue
            ya = abs(((v.yaw + 180) % 360) - 180); vis = np.isin(LMI, RELI) & ((NLt @ -v.f2) > 0.3)
            if ya > 60: vis &= ~np.isin(LMI, [133, 362])
            for j in np.where(vis)[0]:
                p_ = Pl[j]; u0, w0 = v.uv(p_[None]); e_ = 1e-4; Jp = np.array([[(v.uv((p_ + e_ * ax_)[None])[k_][0] - (u0, w0)[k_][0]) / e_ for ax_ in np.eye(3)] for k_ in (0, 1)])
                du, dw = v.L[LMI[j]][0] - u0[0], v.L[LMI[j]][1] - w0[0]
                for k_, rpx in ((0, du), (1, dw)):
                    g = Jp[k_] / v.pxm; r_ = rpx / v.pxm; hb = hub(r_); rows.append(WLV * hb * np.r_[Jl[:, j, :] @ g, simJ(p_, g)]); rhs.append(WLV * hb * r_)
                rmv.append(np.hypot(du, dw) / v.pxm)
    P, Nn = mh_samples(Wx); T_s = tri_head[STI]; rs_all = {"front": [], "side": [], "back": []}; rj = []
    for v in VIEWS:
        cs, cj = view_constraints(v, P, Nn); nv = max(len(cs), 1); FWv = E("FRONTW", 1.0) if v.nm == "front" else 1.0; wv = FWv * WS * np.sqrt(400.0 / nv) if len(cs) else 0
        ya = abs(((v.yaw + 180) % 360) - 180); grp = "front" if ya < 30 else ("side" if ya < 120 else "back")
        for i_, dir3, mg in cs:
            hb = hub(mg); tv = T_s[i_]; bc = SBC[i_]; rows.append(wv * hb * np.r_[(TGw[:, tv, :] * bc[None, :, None]).sum(1) @ dir3, simJ(P[i_], dir3)]); rhs.append(wv * hb * mg); rs_all[grp].append(mg)
        nj = max(len(cj), 1); wj = FWv * WJ * np.sqrt(200.0 / nj) if len(cj) else 0
        for i_, dir3, mg in cj:
            hb = hub(mg); tv = T_s[i_]; bc = SBC[i_]; rows.append(wj * hb * np.r_[(TGw[:, tv, :] * bc[None, :, None]).sum(1) @ dir3, simJ(P[i_], dir3)]); rhs.append(wj * hb * mg); rj.append(mg)
    rlap = 0.0
    if WLAP > 0:
        kL = sc * 0.1; Dw = np.tensordot(w, LT, 1); rlap = np.median(np.linalg.norm(Dw, axis=1)) * kL
        for c_ in range(3): rows.extend(np.c_[WLAP * kL * LT[:, :, c_].T, np.zeros((LT.shape[1], 6))]); rhs.extend(-WLAP * kL * Dw[:, c_])
    Am = np.array(rows); b = np.array(rhs); nw = len(w)
    if it == int(E("PAIRIT", 5)):
        for i in range(nw):
            j = pair[i]
            if j > i:
                if w[i] >= w[j]: w[i] -= w[j]; w[j] = 0; lock[j] = True
                else: w[j] -= w[i]; w[i] = 0; lock[i] = True
    la = E("RABS", 0.01) * np.array([E("NECKR", 8.0) if "neck" in n_ else 1.0 for n_ in names]); lam = E("RIDGE", 0.004)
    Ar = np.r_[Am, np.c_[lam * np.eye(nw), np.zeros((nw, NX))], np.c_[np.diag(la), np.zeros((nw, NX))], np.c_[np.zeros((NX, nw)), 1e-4 * np.eye(NX)]]; br = np.r_[b, np.zeros(nw), -la * w, np.zeros(NX)]
    lo = np.r_[-w, -0.05, -RB, -RB, -0.01, -0.01, -0.01]; hi = np.r_[np.where(lock, -w + 1e-9, 1 - w + 1e-9), 0.05, RB, RB, 0.01, 0.01, 0.01]
    dx = lsq_linear(Ar, br, bounds=(lo, hi), lsmr_tol="auto", max_iter=500).x; w = np.clip(w + dx[:nw], 0, 1)
    th = dx[nw:nw + 3]; an = np.linalg.norm(th); Rd = np.array(Matrix.Rotation(an, 3, Vector((th / an).tolist()))) if an > 1e-12 else np.eye(3)
    t = Rd @ (t - cen_) + cen_ + dx[nw + 3:nw + 6]; R = Rd @ R
    md = lambda x: (np.median(x) * 1e3, np.percentile(x, 90) * 1e3, len(x)) if len(x) else (0, 0, 0)
    print("итерация %d: точки лица %.2f мм (90%% %.2f); череп %.2f (90%% %.2f); силуэт анфас/бок/зад %.2f/%.2f/%.2f мм (точек %d/%d/%d); челюсть %.2f мм (%d); точки 3/4 и профиль %.2f мм (%d); бугристость %.3f мм; целей %d" % (
        it + 1, *md(rl)[:2], *md(rc)[:2], md(rs_all["front"])[0], md(rs_all["side"])[0], md(rs_all["back"])[0], len(rs_all["front"]), len(rs_all["side"]), len(rs_all["back"]), md(rj)[0], len(rj), md(rmv)[0], len(rmv), rlap * 1e3, int((w > 0.02).sum())), flush=True)
Wx = world(base + np.tensordot(w, TG, 1))
def grp_(g): return np.unique(np.concatenate([np.array(f) for f in F[g]]))
def sph(P_):
    A3 = np.c_[2 * P_, np.ones(len(P_))]; s3 = np.linalg.lstsq(A3, (P_ ** 2).sum(1), rcond=None)[0]; c3 = s3[:3]; return c3, np.sqrt(s3[3] + c3 @ c3)
(eL_, rL_), (eR_, rR_) = sph(Wx[grp_("helper-l-eye")]), sph(Wx[grp_("helper-r-eye")])
from scipy.spatial.transform import Rotation as _Rot
print("глаза MH: левый %s, правый %s мм, радиус %.1f/%.1f мм; поворот xyz %s°, сдвиг x %.1f мм" % (np.round(eL_ * 1e3, 1), np.round(eR_ * 1e3, 1), rL_ * 1e3, rR_ * 1e3, np.round(_Rot.from_matrix(R).as_euler("xyz", degrees=True), 2), t[0] * 1e3))
np.savez(S + os.environ.get("OUT", "reom/mh_B.npz"), W=Wx, tri=tri_head, eyeL=eL_, eyeR=eR_, eyer=0.5 * (rL_ + rR_), headv=headv, w=w, names=np.array(names), sc=sc, R=R, t=t, trilm=btri, bclm=bbc, HC=HC)
top = np.argsort(-w)[:30]; print("главные цели:", ", ".join("%s %.2f" % (names[i], w[i]) for i in top if w[i] > 0.05))
Pl = (Wx[TLM] * BCLM[..., None]).sum(1); ru = np.abs(uph + Xc @ rgt - Pl @ rgt); rv = np.abs(vph + Xc @ dn - Pl @ dn); rr_ = np.hypot(ru, rv)
GR = {"глаза": [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246, 263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466],
      "брови": [70, 63, 105, 66, 107, 55, 65, 52, 53, 46, 300, 293, 334, 296, 336, 285, 295, 282, 283, 276],
      "нос": [1, 2, 4, 5, 6, 168, 197, 195, 98, 327, 129, 358, 49, 279, 64, 294, 48, 278, 115, 344, 220, 440],
      "губы": [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 185, 40, 39, 37, 0, 267, 269, 270, 409, 78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 191, 80, 81, 82, 13, 312, 311, 310, 415]}
for g_, ids in GR.items():
    k_ = np.isin(LMI, ids)
    if not k_.any(): continue
    print("точки лица, %s: медиана %.2f мм, макс %.2f мм (%d)" % (g_, np.median(rr_[k_]) * 1e3, rr_[k_].max() * 1e3, k_.sum()))
k_ = ~np.isin(LMI, sum(GR.values(), [])); print("точки лица, прочие (щёки, лоб): медиана %.2f мм, 90%% %.2f мм (%d)" % (np.median(rr_[k_]) * 1e3, np.percentile(rr_[k_], 90) * 1e3, k_.sum()))
# пары для коррекции фото анфас: где точка/контур фото (старое) → где эта точка у новой головы в кадре анфас (новое)
vF = [v for v in VIEWS if v.nm == "front"][0]; Pf, Nf = mh_samples(Wx); csF, cjF = view_constraints(vF, Pf, Nf)
Pl_all = (Wx[B["TR"][btri[okb]]] * bbc[okb][..., None]).sum(1); uF, vF_ = vF.uv(Pl_all); idsF = np.where(okb)[0]; keepF = ~np.isin(idsF, OVAL + BROWS + list(range(468, 478)))
pn = [np.c_[uF, vF_][keepF]]; po = [LPH[idsF[keepF]]]; kind = [np.zeros(keepF.sum(), int)]
for k_, cs_ in ((1, csF), (2, cjF)):
    if not cs_: continue
    Pc_ = Pf[[c_[0] for c_ in cs_]]; u0, w0 = vF.uv(Pc_); u1, w1 = vF.uv(Pc_ + np.array([c_[1] * c_[2] for c_ in cs_])); pn.append(np.c_[u0, w0]); po.append(np.c_[u1, w1]); kind.append(np.full(len(cs_), k_))
np.savez(S + os.environ.get("OUT", "reom/mh_B.npz")[:-4] + "_front.npz", pnew=np.concatenate(pn), pold=np.concatenate(po), kind=np.concatenate(kind))
dd_ = np.linalg.norm(np.concatenate(pn) - np.concatenate(po), axis=1) / s * 1e3; kk_ = np.concatenate(kind)
for k_, nm_ in ((0, "черты лица"), (1, "контур щёк/лица"), (2, "линия челюсти")):
    if (kk_ == k_).any(): print("анфас, %s: сдвиг медиана %.2f мм, 90%% %.2f мм, макс %.2f мм (%d)" % (nm_, np.median(dd_[kk_ == k_]), np.percentile(dd_[kk_ == k_], 90), dd_[kk_ == k_].max(), (kk_ == k_).sum()))
if E("DIAG", 1):
    P, Nn = mh_samples(Wx)
    for v in VIEWS:
        if v.nm not in os.environ.get("DIAGV", "front g1687 g1689 g1702 g1704 g1694 g1691 g1699 g1714 g1725").split(): continue
        cs, cj, m, va, cmJ = view_constraints(v, P, Nn, True); img = Image.open(S + ("nw/photo.jpg" if v.nm == "front" else "ref11/%s.jpg" % v.nm)).convert("RGB").resize((v.w * (2 if v.nm != "front" else 1), v.h * (2 if v.nm != "front" else 1)), Image.LANCZOS)
        SC = 2 if v.nm != "front" else 1; A_ = np.asarray(img).astype(float); upm = lambda M: np.asarray(Image.fromarray(M.astype(np.uint8) * 255).resize((v.w * SC, v.h * SC), Image.NEAREST)) > 127
        A_[upm(v.hd & ~ndi.binary_erosion(v.hd))] = [40, 230, 40]; A_[upm(m & ~ndi.binary_erosion(m))] = [255, 40, 40]
        if hasattr(v, "EFB"): A_[upm(v.EFB)] = [40, 220, 255]
        A_[upm(cmJ)] = [255, 40, 255]; Image.fromarray(A_.astype(np.uint8)).save(S + "chk/_mhB_%s.png" % v.nm)
        print("%s: силуэт %d точек, медиана %.2f мм; челюсть %d, %.2f мм" % (v.nm, len(cs), np.median([c_[2] for c_ in cs]) * 1e3 if cs else 0, len(cj), np.median([c_[2] for c_ in cj]) * 1e3 if cj else 0))
