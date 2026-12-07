"""Текстура головы с нуля по лысым снимкам ИИ (мозаика): для каждого текселя развёртки головы — 3D-точка и нормаль
плотной сетки модели; каждый кадр даёт цвет (ортографическая камера из ref3/cams.json), если точка видна из камеры, лежит
на коже (сегментация) и обращена к камере. Каждый участок берётся с ОДНОГО лучшего кадра (вес: угол, разрешение), стыки —
узкое смешение; тон кадров приводится к опорному плавным полем по перекрытиям; невидимое — заполнение «push-pull».
python head_mosaic.py -- head.blend out.png   (env N, FRAMES, REF)"""
import bpy, sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); N = int(E("N", 4096))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh(); em.calc_loop_triangles()
V = np.array([v.co[:] for v in em.vertices]); Nv = np.array([v.normal[:] for v in em.vertices]); UVd = np.array([d.uv[:] for d in em.uv_layers["UVMap"].data])
T = [(t.vertices[:], t.loops[:]) for t in em.loop_triangles if t.material_index == 3]; print("треугольников головы: %d" % len(T))
bvh = BVHTree.FromPolygons(V.tolist(), [t.vertices[:] for t in em.loop_triangles])
CB = json.load(open(S + "ref3/cams.json")); FR = os.environ.get("FRAMES", "b34L,b4panelA_0,bprofR,bprofL,b4panelA_3,b3panel_2,b4panelB_3,b3panel_1,bbelow1,bbelow2").split(",")
# ---- растеризация развёртки: тексель → треугольник и барицентрики
P3 = np.zeros((N, N, 3), np.float32); NN = np.zeros((N, N, 3), np.float32); VI = np.full((N, N, 3), -1, np.int32); BC = np.zeros((N, N, 3), np.float32); cov = np.zeros((N, N), bool)
for vi, li in T:
    uv = UVd[list(li)] * N; lo = np.floor(uv.min(0)).astype(int); hi = np.ceil(uv.max(0)).astype(int); lo = np.clip(lo, 0, N - 1); hi = np.clip(hi, 0, N - 1)
    X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); q = np.c_[X.ravel() + 0.5, Y.ravel() + 0.5]
    M2 = np.c_[uv[1] - uv[0], uv[2] - uv[0]]
    if abs(np.linalg.det(M2)) < 1e-9: continue
    b = np.linalg.solve(M2, (q - uv[0]).T).T; b = np.c_[1 - b.sum(1), b]; ins = (b >= -0.01).all(1)
    if not ins.any(): continue
    xs, ys, b = X.ravel()[ins], Y.ravel()[ins], b[ins]; vv = list(vi)
    P3[ys, xs] = b @ V[vv]; nn = b @ Nv[vv]; NN[ys, xs] = nn / np.linalg.norm(nn, axis=1, keepdims=True); VI[ys, xs] = vv; BC[ys, xs] = b; cov[ys, xs] = True
print("текселей головы: %.1f %%" % (100 * cov.mean()))
ys, xs = np.nonzero(cov); Pc = P3[ys, xs]; Nc = NN[ys, xs]; vic = VI[ys, xs]; bcc = BC[ys, xs]
COL = {}; W = {}; MED = {}; CLO = {}
for fn in FR:
    if fn not in CB: continue
    cb = CB[fn]; X_, Y_, Z_ = np.array(cb["X"]), np.array(cb["Y"]), np.array(cb["Z"]); Z_ = Z_ / np.linalg.norm(Z_)
    vis_v = np.zeros(len(V), np.float32); zv = Vector(Z_)
    need = np.unique(vic.ravel())
    for i in need:
        h = bvh.ray_cast(Vector(V[i]) + Vector(Nv[i]) * 0.0004 + zv * 0.0004, zv); vis_v[i] = 0.0 if h[0] is not None else 1.0
    vis = (vis_v[vic] * bcc).sum(1)
    u = Pc @ X_ * cb["s"] + cb["tx"]; v = -(Pc @ Y_) * cb["s"] + cb["ty"]
    im = np.asarray(Image.open(S + "ref3/%s.png" % fn).convert("RGB")).astype(np.float32) / 255; H, Wd = im.shape[:2]
    pr = np.load(S + "ref3/seg_%s_prob.npy" % fn).astype(np.float32); sk = (pr[2] + pr[3]) > 0.5
    if pr.shape[1:] != (H, Wd): sk = np.asarray(Image.fromarray(sk.astype(np.uint8) * 255).resize((Wd, H))) > 127
    sk = ndi.binary_erosion(sk, iterations=max(2, int(0.006 * Wd))); skd = ndi.distance_transform_edt(sk)
    inb = (u > 2) & (u < Wd - 3) & (v > 2) & (v < H - 3); ui = np.clip(u, 0, Wd - 1.001); vi_ = np.clip(v, 0, H - 1.001)
    x0 = ui.astype(int); y0 = vi_.astype(int); fx = (ui - x0)[:, None]; fy = (vi_ - y0)[:, None]
    c = (im[y0, x0] * (1 - fx) + im[y0, x0 + 1] * fx) * (1 - fy) + (im[y0 + 1, x0] * (1 - fx) + im[y0 + 1, x0 + 1] * fx) * fy
    imb = np.stack([ndi.gaussian_filter(im[..., j], E("HPX", 0.012) * Wd) for j in range(3)], -1)
    clo = (imb[y0, x0] * (1 - fx) + imb[y0, x0 + 1] * fx) * (1 - fy) + (imb[y0 + 1, x0] * (1 - fx) + imb[y0 + 1, x0 + 1] * fx) * fy; CLO[fn] = clo.astype(np.float32)
    edge = np.clip(skd[y0, x0] / (0.02 * Wd), 0, 1)                # у края кожи на снимке — меньше доверия
    cosv = np.clip(Nc @ Z_, 0, 1); res = cb["s"] / 5000.0
    zcut = E("ZCUT", 1.555) + E("ZBACK", 0.045) * np.clip(Nc[:, 1], 0, 1); low = np.clip((Pc[:, 2] - zcut) / 0.02, 0, 1)      # сзади срез выше: на снимке сзади у шеи — воротник
    lumok = np.clip((c.mean(1) - 0.22) / 0.1, 0, 1)             # чёрные поля кадра и тени фона — не кожа
    w = lumok * low * vis * inb * edge * np.clip((cosv - 0.25) / 0.75, 0, 1) ** 2 * (0.5 + 0.5 * min(res, 1.0))
    skp = im[sk & (im.mean(-1) > 0.15) & (im.mean(-1) < 0.95)]; MED[fn] = np.median(skp, 0)        # средний цвет кожи на снимке (экспозиция/баланс кадра)
    COL[fn] = c.astype(np.float32); W[fn] = w.astype(np.float32); print("кадр %s: покрывает %.1f %% головы (вес>0.2)" % (fn, 100 * (w > 0.2).mean()))
names = list(W.keys()); Wm = np.stack([W[k] for k in names]); 
# сглаженные веса в развёртке → один лучший кадр на участок
def to_img(vals, fill=0.0):
    out = np.full((N, N), fill, np.float32); out[ys, xs] = vals; return out
Ws = np.stack([ndi.gaussian_filter(to_img(Wm[k]), E("WSIG", 10)) for k in range(len(names))])[:, ys, xs]
Ws = np.where(Wm > 0.02, Ws, 0); lab = np.argmax(Ws, 0); has = Ws.max(0) > 0.01
# тон: опорный кадр REF; для остальных — плавное поле поправки по перекрытиям с уже собранной мозаикой (порядок — по охвату)
ref = os.environ.get("REF", "b34L"); order = [ref] + [k for k in sorted(names, key=lambda k: -float((W[k] > 0.2).sum())) if k != ref]
mos = np.zeros((N, N, 3), np.float32); mw = np.zeros((N, N), np.float32); sg = E("TSIG", 60)
for k in order:
    i = names.index(k); c = np.zeros((N, N, 3), np.float32); c[ys, xs] = COL[k]; w = to_img(Wm[i])
    if k != ref:
        ov = (w > 0.25) & (mw > 0.25); ovf = ov.astype(np.float32)
        if ov.sum() > 2000:
            ref_c = mos / np.maximum(mw, 1e-4)[..., None]; g0 = MED[ref] / np.maximum(MED[k], 1e-3); c = c * g0; g0 = np.ones(3)      # общий тон кадра — по средней коже снимка
            num = np.stack([ndi.gaussian_filter(ref_c[..., j] * ovf, sg) for j in range(3)], -1); den = np.stack([ndi.gaussian_filter(c[..., j] * ovf, sg) for j in range(3)], -1); cw = ndi.gaussian_filter(ovf, sg)[..., None]
            gf = np.where(cw > 0.03, num / np.maximum(den, 1e-4), g0); gf = np.clip(gf, 1 - E("GCL", 0.2), 1 + E("GCL", 0.2)); c = c * gf
            print("тон %s → %s: ×%s" % (k, ref, np.round(MED[ref] / np.maximum(MED[k], 1e-3), 3)))
        else: c = c * (MED[ref] / np.maximum(MED[k], 1e-3)); print("тон %s: по средней коже ×%s (перекрытия мало)" % (k, np.round(MED[ref] / np.maximum(MED[k], 1e-3), 3)))
    COL[k] = c[ys, xs]; mos += c * w[..., None]; mw += w
# смешение по полосам частот (пирамида Лапласа): низкие частоты — широко (без ступенек тона), детали — с одного кадра
def pushpull(img, m):
    if min(img.shape[:2]) <= 4 or m.all(): return img
    small_w = ndi.zoom(m.astype(np.float32), 0.5, order=1); small = np.stack([ndi.zoom(img[..., j] * m, 0.5, order=1) for j in range(3)], -1) / np.maximum(small_w, 1e-6)[..., None]
    sm_ = pushpull(small, small_w > 0.05); up = np.stack([ndi.zoom(sm_[..., j], 2, order=1)[:img.shape[0], :img.shape[1]] for j in range(3)], -1)
    return np.where(m[..., None], img, up)
# два слоя: общий тон — плавное взвешенное среднее всех кадров (без ступенек); деталь — отношение к размытой копии, с одного кадра
HS = E("HSIG", 24); LS = E("LSIG", 30)
def nblur(c, m, sg):
    mm = ndi.gaussian_filter(m.astype(np.float32), sg); return np.stack([ndi.gaussian_filter(c[..., j] * m, sg) for j in range(3)], -1) / np.maximum(mm, 1e-4)[..., None], mm
LFn = np.zeros((N, N, 3), np.float32); LFd = np.zeros((N, N), np.float32); HF = np.zeros((N, N, 3), np.float32); HW = np.zeros((N, N), np.float32)
one = np.zeros((N, N), np.float32)
for i, k in enumerate(names):
    valid = np.zeros((N, N), np.float32); valid[ys, xs] = Wm[i]; c = np.zeros((N, N, 3), np.float32); c[ys, xs] = COL[k]
    LFn += c * valid[..., None]; LFd += valid
    lo_, mm = nblur(c, (valid > 0.02).astype(np.float32), HS); hf = c / np.maximum(lo_, 1e-3)
    one[:] = 0; one[ys, xs] = ((lab == i) & has).astype(np.float32); bw = ndi.gaussian_filter(one, E("BSIG", 3)) * (valid > 0.02)
    HF += hf * bw[..., None]; HW += bw
LF, _ = nblur(LFn / np.maximum(LFd, 1e-4)[..., None], (LFd > 0.02).astype(np.float32), LS)
img = LF * np.where(HW[..., None] > 1e-3, HF / np.maximum(HW, 1e-6)[..., None], 1.0); wsum = [HW]
# середина лица — целиком с одного фронтального кадра (без усреднения тона: черты не размываются)
CF = os.environ.get("CORE", "b34L")
if CF in names:
    ic = names.index(CF); cz = np.zeros((N, N, 3), np.float32); cz[ys, xs] = COL[CF]
    zf = np.zeros((N, N), np.float32); zf[ys, xs] = np.clip((Nc[:, 1] * -1 - 0.55) / 0.25, 0, 1) * np.clip((Wm[ic] - 0.3) / 0.3, 0, 1)
    zf = ndi.gaussian_filter(ndi.grey_erosion(zf, size=(9, 9)), 8); img = img * (1 - zf[..., None]) + cz * zf[..., None]
    print("середина лица с кадра %s: %.1f %% головы" % (CF, 100 * (zf[ys, xs] > 0.5).mean()))
msk = np.zeros((N, N), bool); msk[ys, xs] = has; msk &= (wsum[0] > 0.5) & (ndi.gaussian_filter(LFd, 6) > 0.15); out = np.where(msk[..., None], img, 0)
print("кожа со снимков: %.1f %% головы; по кадрам: %s" % (100 * has.mean(), ", ".join("%s %.0f%%" % (k, 100 * ((lab == i) & has).mean()) for i, k in enumerate(names))))
# заполнение невидимого (push-pull) и края развёртки
def pushpull(img, m):
    if min(img.shape[:2]) <= 4 or m.all(): return img
    small_w = ndi.zoom(m.astype(np.float32), 0.5, order=1); small = np.stack([ndi.zoom(img[..., j] * m, 0.5, order=1) for j in range(3)], -1) / np.maximum(small_w, 1e-6)[..., None]
    sm_ = pushpull(small, small_w > 0.05); up = np.stack([ndi.zoom(sm_[..., j], 2, order=1)[:img.shape[0], :img.shape[1]] for j in range(3)], -1)
    return np.where(m[..., None], img, up)
_z = np.zeros((N, N), np.float32); _z[ys, xs] = Pc[:, 2]; _ny = np.zeros((N, N), np.float32); _ny[ys, xs] = Nc[:, 1]; _x = np.zeros((N, N), np.float32); _x[ys, xs] = Pc[:, 0]; _y = np.zeros((N, N), np.float32); _y[ys, xs] = Pc[:, 1]; np.savez_compressed(S + "reom/head_geo.npz", z=_z, ny=_ny, x=_x, y=_y, cov=cov)
full = pushpull(out, msk); zt_ = np.full((N, N), 9.0, np.float32); zt_[ys, xs] = Pc[:, 2]; zc0 = E("ZCUT", 1.555)
nyt_ = np.zeros((N, N), np.float32); nyt_[ys, xs] = Nc[:, 1]; zc0 = zc0 + E("ZBACK", 0.045) * np.clip(nyt_, 0, 1); band = (zt_ > zc0 + 0.005) & (zt_ < zc0 + 0.035) & msk; neckC = np.median(full[band], 0); print("цвет шеи: %s" % np.round(neckC, 3))
wn = np.clip((zt_ - zc0) / 0.03, 0, 1); wn[~cov] = 0; wn = ndi.gaussian_filter(wn, 4) * cov       # ниже среза и вне развёртки — ровный цвет шеи
full = full * wn[..., None] + neckC * (1 - wn[..., None]); np.save(S + "reom/head_mosaic_mask.npy", msk)
Image.fromarray((np.clip(full, 0, 1) * 255).astype(np.uint8)[::-1]).save(a[1]); print("сохранено", a[1])
