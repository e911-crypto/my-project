"""Позы снимков ref11 по голове MakeHuman: поворот, наклон, масштаб, крен, сдвиг в кадре. Цель — контур КОЖИ (лоб, нос, губы, подбородок,
шея, уши; где граница снимка — волосы, не сравниваем) и видимые точки лица (снимок: reom/lmref11.npz; MH: привязка mh_lm_bind).
Наклон в профиль задают черты лица, а не общий контур головы с волосами.  python mh_pose.py MHF POSES_IN POSES_OUT   env: NAMES, WLMP, NPROC"""
import sys, os, json, numpy as np
sys.path.insert(0, "/tmp/claude-0/s/704453742176/scratchpad/bpy_site")
import bpy
from mathutils import Matrix, Vector
from scipy import ndimage as ndi
from scipy.optimize import minimize
from PIL import Image
from multiprocessing import Pool
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[1:]
Z = np.load(S + a[0]); W, TRI, HC = Z["W"], Z["tri"], Z["HC"]
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); a1, a2 = A_[:3, 0], A_[:3, 1]; rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); up = -dn; fwd = np.cross(up, rgt); fwd /= np.linalg.norm(fwd)
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
B = np.load(S + os.environ.get("BIND", "reom/mh_lm_bind2.npz")); use = B["tri"] >= 0; use[OVAL] = False; LMI = np.where(use)[0]; TLM = B["TR"][B["tri"][use]]; BCLM = B["bc"][use]
PL = (W[TLM] * BCLM[..., None]).sum(1); NL = np.cross(W[TLM[:, 1]] - W[TLM[:, 0]], W[TLM[:, 2]] - W[TLM[:, 0]]); NL /= np.linalg.norm(NL, axis=1, keepdims=True)
if (NL @ -fwd).mean() < 0: NL = -NL
LMR = dict(np.load(S + "reom/lmref11.npz")); DS = 4; DCAM = 2.0
RELI = [1, 2, 4, 6, 168, 0, 17, 13, 14, 263, 362, 291, 386, 374, 33, 133, 61, 159, 145]          # нос, губы, уголки глаз и рта — надёжны и в профиль
rng = np.random.default_rng(3); Q0, Q1, Q2 = W[TRI[:, 0]], W[TRI[:, 1]], W[TRI[:, 2]]; ar = 0.5 * np.linalg.norm(np.cross(Q1 - Q0, Q2 - Q0), axis=1)
NS = int(E("NS", 300000)); ti = rng.choice(len(ar), NS, p=ar / ar.sum()); r1 = np.sqrt(rng.random(NS)); r2_ = rng.random(NS)
P = (1 - r1)[:, None] * Q0[ti] + (r1 * (1 - r2_))[:, None] * Q1[ti] + (r1 * r2_)[:, None] * Q2[ti]; P = P[P[:, 2] > 1.46]
NOM = {"g1687": (88, 0), "g1688": (88, 0), "g1689": (-88, 0), "g1690": (-88, 0), "g1691": (180, 0), "g1692": (180, 0), "g1693": (130, 0), "g1695": (-130, 0),
       "g1694": (-33, 6), "g1697": (0, -45), "g1698": (0, -45), "g1699": (-1, 20), "g1700": (0, 31), "g1701": (-7, 27),
       "g1702": (45, -10), "g1703": (40, -8), "g1704": (-40, -5), "g1705": (-60, -3), "g1706": (140, 0), "g1707": (110, 0), "g1708": (-105, 0),
       "g1709": (180, 0), "g1711": (0, -55), "g1712": (0, -35), "g1714": (80, 0), "g1715": (60, -8), "g1716": (-70, -3),
       "g1717": (0, -45), "g1719": (0, -55), "g1720": (55, 5), "g1721": (75, 20), "g1722": (-70, 25), "g1723": (-85, 20), "g1724": (-60, -5),
       "g1725": (-80, 0), "g1727": (-60, -10), "g1729": (-145, 0), "g1732": (0, -45), "g1733": (0, -78)}
def cam(yaw, pitch):
    Ry = Matrix.Rotation(np.radians(yaw), 3, Vector(up.tolist())); r2 = np.array(Ry @ Vector(rgt.tolist()))
    Rp = Matrix.Rotation(np.radians(pitch), 3, Vector(r2.tolist())); u2 = np.array(Rp @ Vector(up.tolist())); return r2, u2
def uvf(X, yaw, pitch, k, phi, tx, ty):
    r2, u2 = cam(yaw, pitch); f2 = np.cross(u2, r2); Pc = X - HC; fac = DCAM / (DCAM + Pc @ f2); Xp = (Pc @ r2) * fac + HC @ r2; Yp = -((Pc @ u2) * fac + HC @ u2)
    c, s_ = np.cos(phi), np.sin(phi); return k * (c * Xp - s_ * Yp) + tx, k * (s_ * Xp + c * Yp) + ty, f2
rs_ = lambda M, w2, h2: np.asarray(Image.fromarray((M * 255).astype(np.uint8)).resize((w2, h2), Image.BILINEAR)) > 127
def fit_view(args):
    nm, p0 = args; z = np.load(S + "reom/seg11_%s.npz" % nm); H, W_ = z["head"].shape; h, w = H // DS, W_ // DS
    hd = rs_(z["head"], w, h); cl = rs_(z["cloth"], w, h); hair = rs_(z["hair"], w, h)
    va = ~ndi.binary_dilation(cl, iterations=3); va[:3] = va[-3:] = False; va[:, :3] = va[:, -3:] = False
    cc = np.where(cl[:, int(w * 0.2):int(w * 0.8)].any(1))[0]; rcut = cc.min() - 2 if (len(cc) and NOM[nm][1] > -30) else h; va[rcut:] = False
    sd = ndi.distance_transform_edt(hd) - ndi.distance_transform_edt(~hd)
    bnd = hd & ~ndi.binary_erosion(hd); hairb = bnd & ndi.binary_dilation(hair, iterations=3)                  # граница снимка у волос
    _, (iy, ix) = ndi.distance_transform_edt(~bnd, return_indices=True); nbh = hairb[iy, ix] | ndi.binary_dilation(hair, iterations=2)   # ближайшая граница — волосы
    okpx = ndi.binary_erosion(va, iterations=3) & ~nbh
    Lr = LMR.get(nm); y0, pt0 = NOM[nm]
    _, _, f20 = uvf(PL[:1], p0["yaw"], p0["pitch"], p0["k"], p0["phi"], p0["tx"], p0["ty"]); VIS = np.isin(LMI, RELI) & ((NL @ -f20) > 0.2)   # надёжные точки, видимые в начальной позе
    def parts(q):
        yaw, pitch, k, phi, tx, ty = p0["yaw"] + q[0], p0["pitch"] + q[1], p0["k"] * np.exp(q[2]), p0["phi"] + np.radians(q[3]), p0["tx"] + q[4], p0["ty"] + q[5]
        u, v, f2 = uvf(P, yaw, pitch, k, phi, tx, ty); ui = np.round(u).astype(int); vi = np.round(v).astype(int); ok = (ui >= 0) & (ui < w) & (vi >= 0) & (vi < h)
        m = np.zeros((h, w), bool); m[vi[ok], ui[ok]] = True; m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=2)); e = m & ~ndi.binary_erosion(m) & okpx
        ds_ = np.abs(sd[e]); cs = float(np.mean(np.minimum(ds_, 8.0))) if e.sum() > 30 else 8.0
        cl_ = 0.0; nl = 0
        if Lr is not None and abs(((yaw + 180) % 360) - 180) < 110:
            vis = VIS
            if vis.sum() > 4:
                ul, vl, _ = uvf(PL[vis], yaw, pitch, k, phi, tx, ty); d = np.hypot(ul - Lr[LMI[vis], 0] / DS, vl - Lr[LMI[vis], 1] / DS); cl_ = float(np.mean(np.minimum(d, 10.0))); nl = int(vis.sum())
        return cs, cl_, nl, e.sum(), (yaw, pitch, k, phi, tx, ty)
    WL = E("WLMP", 1.0)
    def obj(q):
        cs, cl_, nl, ne, _ = parts(q); return cs + WL * cl_ + (q[0] / E("YTOL", 4.0)) ** 2 + (q[1] / E("PTOL", 15.0)) ** 2   # поворот — близко к прежнему (его надёжно задают волосы и пучок)
    c0 = parts(np.zeros(6)); best = None
    for st in ([0, 0, 0, 0, 0, 0], [0, 8, 0, 0, 0, 0], [0, -8, 0, 0, 0, 0]):
        q0 = np.array(st, float); SIM = np.array([q0, q0 + [4, 0, 0, 0, 0, 0], q0 + [0, 4, 0, 0, 0, 0], q0 + [0, 0, 0.04, 0, 0, 0], q0 + [0, 0, 0, 3, 0, 0], q0 + [0, 0, 0, 0, 6, 0], q0 + [0, 0, 0, 0, 0, 6]])
        r = minimize(obj, q0, method="Nelder-Mead", options=dict(maxiter=int(E("MAXIT", 260)), xatol=0.02, fatol=1e-4, initial_simplex=SIM))
        if best is None or r.fun < best.fun: best = r
    r = minimize(obj, best.x, method="Nelder-Mead", options=dict(maxiter=int(E("MAXIT", 260)), xatol=0.01, fatol=1e-5, initial_simplex=np.r_[[best.x], best.x + np.diag([1.5, 1.5, 0.015, 1, 2, 2])]))
    cs, cl_, nl, ne, pp = parts(r.x)
    return nm, dict(yaw=pp[0], pitch=pp[1], k=pp[2], phi=pp[3], tx=pp[4], ty=pp[5], sil=cs * DS, lm=cl_ * DS, nlm=nl, nedge=int(ne), sil0=c0[0] * DS, lm0=c0[1] * DS)
if __name__ == "__main__":
    poses = json.load(open(S + a[1])); names = os.environ.get("NAMES", " ".join(k_ for k_ in NOM if k_ in poses)).split()
    with Pool(int(E("NPROC", 4))) as pool: res = pool.map(fit_view, [(nm, poses[nm]) for nm in names])
    out = dict(poses)
    for nm, d in res:
        p0 = poses[nm]; out[nm] = {**p0, **d}
        print("%s: поворот %+.1f→%+.1f°, наклон %+.1f→%+.1f°, масштаб ×%.3f; контур кожи %.1f→%.1f px, точки лица %.1f→%.1f px (%d)" % (
            nm, p0["yaw"], d["yaw"], p0["pitch"], d["pitch"], d["k"] / p0["k"], d["sil0"], d["sil"], d["lm0"], d["lm"], d["nlm"]), flush=True)
    json.dump(out, open(S + a[2], "w"), indent=1)
