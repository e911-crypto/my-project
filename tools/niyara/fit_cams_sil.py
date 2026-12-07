"""Камеры лысых кадров без разметки (профили, затылок, макушка) — по силуэту головы: ортографическая камера (поворот,
масштаб, сдвиг) подбирается так, чтобы контур модели (выше среза ZCUT) совпал с контуром головы на снимке (фон — серый,
маска по цвету). Пишет ref3/cams.json (добавляет/заменяет кадры). python fit_cams_sil.py -- кадр:Zx,Zy,Zz:Yx,Yy,Yz ..."""
import bpy, sys, os, json, math, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.optimize import minimize
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + os.environ.get("HEAD", "reom/fitT.blend")); o = bpy.data.objects["cm_reom"]; dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh()
V = np.array([v.co[:] for v in em.vertices]); zt = V[:, 2].max(); CB = json.load(open(S + "ref3/cams.json"))
head = V[V[:, 2] > zt - 0.30]
def rot(r):
    th = np.linalg.norm(r)
    if th < 1e-12: return np.eye(3)
    k = r / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
for spec in a:
    sp_ = spec.split(":"); nm, zs, ys, zcut = sp_[:4]; S0 = float(sp_[4]) if len(sp_) > 4 else None; Z0 = np.array([float(t) for t in zs.split(",")]); Y0 = np.array([float(t) for t in ys.split(",")]); Y0 = Y0 - (Y0 @ Z0) * Z0; Y0 /= np.linalg.norm(Y0); X0 = np.cross(Y0, Z0)
    im = np.asarray(Image.open(S + "ref3/%s.png" % nm).convert("RGB")).astype(np.float32); H, W, _ = im.shape
    pr = np.load(S + "ref3/seg_%s_prob.npy" % nm).astype(np.float32); fg = pr[0] < 0.5
    fg = ndi.binary_fill_holes(ndi.binary_opening(fg, iterations=2)); lab, nl = ndi.label(fg); fg = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)
    k_ = 0.5; Hs, Ws = int(H * k_), int(W * k_); fgs = np.asarray(Image.fromarray(fg.astype(np.uint8) * 255).resize((Ws, Hs))) > 127
    Pm = head[head[:, 2] > zt - float(zcut)]; Pc = head[(head[:, 2] > zt - float(zcut)) & (head[:, 2] < zt - float(zcut) + 0.02)]
    edge_p = fgs & ~ndi.binary_erosion(fgs); dtp = ndi.distance_transform_edt(~edge_p)
    rows = np.nonzero(fgs.any(1))[0]; top = rows.min()
    def sil(p):
        R = rot(p[:3]); X, Y = R @ X0, R @ Y0; s, tx, ty = p[3], p[4], p[5]
        u = (Pm @ X * s + tx) * k_; v = (-(Pm @ Y) * s + ty) * k_; m = np.zeros((Hs, Ws), bool); ui = np.clip(u.astype(int), 0, Ws - 1); vi = np.clip(v.astype(int), 0, Hs - 1); m[vi, ui] = True
        m = ndi.binary_closing(ndi.binary_dilation(m, iterations=2), iterations=3); m = ndi.binary_fill_holes(m)
        vc = (-(Pc @ Y) * s + ty) * k_; return m, vc.min() if len(vc) else Hs
    def cost(p):
        m, vcut = sil(p); vc = int(np.clip(vcut - 4, top + 10, Hs))            # сравнение площадей выше среза: 1 − IoU (малый масштаб не выигрывает)
        a_, b_ = m[:vc], fgs[:vc]; un = (a_ | b_).sum()
        return 1e3 if un < 100 else 100.0 * (1 - (a_ & b_).sum() / un) + 0.15 * math.degrees(np.linalg.norm(p[:3]))      # поворот от заданного вида — со штрафом
    # профиль: масштаб — по расстоянию «макушка — кончик носа» по вертикали (обе точки у модели уже выверены по анфасу),
    # сдвиг — по тем же двум точкам; затылок в подгонке камеры не участвует
    wr = fgs.sum(1).astype(float); rmax = top + int(np.argmax(wr[top:top + int(0.6 * Hs)])); wmax = wr[rmax]
    um = Pm @ X0; vm = Pm @ Y0; fwd = float(np.array([0.0, -1.0, 0.0]) @ X0); inose = int(np.argmin(Pm[:, 1]))
    class R_: pass
    r = R_()
    if abs(fwd) > 0.5 and os.environ.get("MODE") == "nose":
        rows_ = np.arange(top, min(Hs, top + int(1.15 * wmax))); cols_ = np.array([(np.nonzero(fgs[q])[0].max() if fwd > 0 else np.nonzero(fgs[q])[0].min()) if fgs[q].any() else (0 if fwd > 0 else Ws) for q in rows_])
        qn = int(np.argmax(cols_ * np.sign(fwd))); rn, cn = rows_[qn], cols_[qn]
        s0 = (rn - top) / k_ / (vm.max() - vm[inose]); tx0 = cn / k_ - um[inose] * s0; ty0 = top / k_ + vm.max() * s0
        p0 = np.array([0, 0, 0, s0, tx0, ty0]); r.x = p0; r.fun = cost(p0); print("   по макушке и кончику носа: масштаб %.0f" % s0)
    else:
        cols = np.nonzero(fgs[rmax])[0]; s0 = float(os.environ.get("S_" + nm, wmax / k_ / (um.max() - um.min()))); tx0 = (cols.min() + cols.max()) / 2 / k_ - (um.max() + um.min()) / 2 * s0; ty0 = top / k_ + vm.max() * s0
        p0 = np.array([0, 0, 0, s0, tx0, ty0])
        def simplex(p0, f):
            st = np.array([0.04, 0.04, 0.04, 0.03 * p0[3], 8, 8]) * f; return np.vstack([p0] + [p0 + np.eye(6)[i] * st[i] for i in range(6)])
        r = minimize(cost, p0, method="Nelder-Mead", options={"maxiter": 1200, "initial_simplex": simplex(p0, 1.0)})
        r = minimize(cost, r.x, method="Nelder-Mead", options={"maxiter": 800, "initial_simplex": simplex(r.x, 0.3)})
        if r.fun > cost(p0): r.x = p0; r.fun = cost(p0)
    p = r.x; R = rot(p[:3]); X, Y = R @ X0, R @ Y0; Zc = np.cross(X, Y)
    print("%s: силуэт выше среза совпал на %.1f %% (кадр %dx%d), поворот %.1f°, масштаб %.0f" % (nm, 100 - r.fun, W, H, math.degrees(np.linalg.norm(p[:3])), p[3]))
    CB[nm] = {"X": X.tolist(), "Y": Y.tolist(), "Z": Zc.tolist(), "s": float(p[3]), "tx": float(p[4]), "ty": float(p[5]), "w": W, "h": H, "sil": True}
    m, _ = sil(p); vis = np.stack([fgs * 255, m * 255, np.zeros_like(m, np.uint8)], -1).astype(np.uint8); Image.fromarray(vis).save(S + "reom/_sil_%s.png" % nm)
json.dump(CB, open(S + "ref3/cams.json", "w"), indent=1)
