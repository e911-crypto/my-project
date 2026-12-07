"""Голова: прежнее лицо (face_albedo.png — анфас, чёткие черты) + кожа черепа, висков, затылка и шеи из мозаики лысых
снимков. Граница — широкая плавная (по геометрии: обращённость вперёд и высота до линии лба), тон мозаики приводится
к тону лица плавным полем по кольцу перехода. python head_merge.py out.png  (env ZTOP — верх лица над бровями, м)"""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d))
face = np.asarray(Image.open(S + os.environ.get("FACE", "reom/face_albedo.png")).convert("RGB")).astype(np.float32) / 255; N = face.shape[0]
mos = np.asarray(Image.open(S + os.environ.get("MOS", "reom/head_mos_T.png")).convert("RGB").resize((N, N), Image.LANCZOS)).astype(np.float32) / 255
G = np.load(S + "reom/head_geo.npz"); up = lambda a: np.asarray(Image.fromarray(a).resize((N, N), Image.BILINEAR))[::-1]      # геометрия сохранена «низом вверх»
z = up(G["z"]); ny = up(G["ny"]); x = up(G["x"]); y = up(G["y"]) if "y" in G else None; cov = up(G["cov"].astype(np.float32)) > 0.5
lum = mos.mean(-1); medl = np.median(lum[cov]); bad = ndi.binary_dilation(cov & (lum < E("DARK", 0.62) * medl), iterations=int(E("DARKD", 10))) | ~cov        # тёмные провалы (чёрные поля кадров, цепочка) и края развёртки — закрасить соседней кожей
good = (~bad).astype(np.float32)
for sg_ in (12, 40, 120):
    den_ = ndi.gaussian_filter(good, sg_); fill_ = np.stack([ndi.gaussian_filter(mos[..., k] * good, sg_) for k in range(3)], -1) / np.maximum(den_, 1e-4)[..., None]
    upd = bad & (den_ > 0.05); mos[upd] = fill_[upd]; good = np.maximum(good, upd.astype(np.float32)); bad = bad & ~upd
skinC = np.median(mos[cov & good.astype(bool)], 0); mos[bad] = skinC
zmx = z[cov].max(); wc = np.clip((z - (zmx - E("CROWN", 0.05))) / E("CROWN", 0.05), 0, 1) * cov; wc = ndi.gaussian_filter(wc, 20)[..., None]     # макушка: плавно к сглаженному тону соседней кожи
mosb = np.stack([ndi.gaussian_filter(mos[..., k], 60) for k in range(3)], -1); mos = mos * (1 - wc) + mosb * wc          # что не дотянулось — ровным тоном кожи
top_ = int(E("TOPROWS", 260)); wt = np.clip((np.arange(N) - 40) / (top_ - 40), 0, 1)[:, None, None]; mos[:top_] = mos[:top_] * wt[:top_] + skinC * (1 - wt[:top_])     # полоса макушки (полюс развёртки)
print("закрашено тёмных провалов и краёв: %.1f %% текстуры" % (100 * (good > 0).mean() - 100 * (~(ndi.binary_dilation(cov & (lum < E("DARK", 0.62) * medl), iterations=int(E("DARKD", 10))) | ~cov)).mean()))
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); zbrow = Qc[[qi.index(105), qi.index(334)], 2].mean(); zchin = Qc[:, 2].min()
sm = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
w = sm(-ny, E("NY0", 0.35), E("NY1", 0.70)) * (1 - sm(z, zbrow + E("ZTOP", 0.030), zbrow + E("ZTOP", 0.030) + 0.02)) * sm(z, zchin - 0.005, zchin + 0.012) * cov
w = ndi.gaussian_filter(ndi.grey_erosion(w, size=(15, 15)), E("FEATHER", 24)) * cov
if os.environ.get("COV2"): c2 = np.asarray(Image.open(S + os.environ["COV2"]).convert("L").resize((N, N), Image.BILINEAR)).astype(np.float32) / 255; c2 = np.clip(ndi.gaussian_filter(ndi.grey_erosion(c2, size=(int(E("C2E", 1)),) * 2), E("C2BL", 1)), 0, 1); w = np.minimum(np.maximum(w, c2 * E("C2W", 1.0)), c2 if os.environ.get("C2ONLY") else 1); print("маска лица с фото: %.1f %%" % (100 * (w[cov] > 0.5).mean()))
ring = ((w > 0.15) & (w < 0.85)).astype(np.float32); sg = N / 30
if ring.sum() > 1000:
    num = np.stack([ndi.gaussian_filter(face[..., k] * ring, sg) for k in range(3)], -1); den = np.stack([ndi.gaussian_filter(mos[..., k] * ring, sg) for k in range(3)], -1); cw = ndi.gaussian_filter(ring, sg)[..., None]
    g0 = np.median(face[ring > 0], 0) / np.maximum(np.median(mos[ring > 0], 0), 1e-3); gf = np.where(cw > 0.01, num / np.maximum(den, 1e-4), g0); gf = np.clip(gf, g0 * E("GLO", 0.8), g0 * E("GHI", 1.25))
    far = ndi.gaussian_filter((cw[..., 0] > 0.01).astype(np.float32), sg * E("FAR", 4))[..., None]; gf = gf * far + g0 * (1 - far); mos = np.clip(mos * gf, 0, 1); print("тон мозаики → лицо: ×%s" % np.round(g0, 3))
ch = (w > 0.9) & (z > zchin + 0.03) & (z < zbrow - 0.02); faceC = np.median(face[ch], 0); nk = cov & (z < zchin - 0.03) & (z > zchin - 0.07); neckC = np.median(mos[nk], 0)
kn = (1 - sm(z, zchin - 0.035, zchin + 0.005)) * E("NECKK", 0.7); mos = np.clip(mos * (1 + kn[..., None] * (faceC / np.maximum(neckC, 1e-3) - 1)), 0, 1); print("тон шеи к тону лица: ×%s (доля %.1f)" % (np.round(faceC / neckC, 3), E("NECKK", 0.7)))
# 4) шов развёртки на затылке: левая и правая половины у средней линии — к общему тону (по высотам), плавно в стороны
bk = cov & (ny > 0.15)
if bk.any() and os.environ.get("SEAM", "0") == "1":
    zb = np.linspace(z[bk].min(), z[bk].max(), 24); gL = np.ones((len(zb), 3)); gR = np.ones((len(zb), 3))
    for i_, zz in enumerate(zb):
        sl = bk & (np.abs(z - zz) < 0.012); L_ = sl & (x < -0.004) & (x > -0.035); R_ = sl & (x > 0.004) & (x < 0.035)
        if L_.sum() > 50 and R_.sum() > 50:
            mL = np.median(mos[L_], 0); mR = np.median(mos[R_], 0); av = (mL + mR) / 2; gL[i_] = av / mL; gR[i_] = av / mR
    gLz = np.stack([np.interp(z, zb, gL[:, k]) for k in range(3)], -1); gRz = np.stack([np.interp(z, zb, gR[:, k]) for k in range(3)], -1)
    fall = np.exp(-(x / 0.06) ** 2)[..., None] * (ny > 0.0)[..., None]; g_ = np.where((x < 0)[..., None], gLz, gRz); mos = np.clip(mos * (1 + (g_ - 1) * fall), 0, 1)
    print("шов на затылке: тон половин выровнен (поправка до %.0f %%)" % (100 * np.abs(np.r_[gL, gR] - 1).max()))
# 2) уши — с прежней текстуры (там они без двойного контура)
if y is not None and os.environ.get("EARS", "0") in ("1", "2", "3"):
    import bpy, sys as _s; _s.path.insert(0, S + "work"); import reomlib as RL
    bpy.ops.wm.open_mainfile(filepath=S + os.environ.get("HEADBL", "reom/fitW.blend")); co_ = np.array([v.co[:] for v in bpy.data.objects["cm_reom"].data.vertices]); ew = np.zeros(len(co_))
    for nm_, (i_, w_) in RL.weights().items():
        if nm_.startswith("DEF-ear"): ew[i_] += w_
    from scipy.spatial import cKDTree
    ev = co_[ew > 0.4]; P_ = np.stack([x, y, z], -1); d_, _ = cKDTree(ev).query(P_[cov], k=1); em_ = np.zeros((N, N), np.float32); em_[cov] = np.clip((0.012 - d_) / 0.006, 0, 1)
    em_ = ndi.gaussian_filter(em_, 6) * cov; earD = np.full((N, N), 9.0, np.float32); earD[cov] = d_; em0 = em_.copy()
    if os.environ.get("EARS") == "3":      # уши — из исходной текстуры модели (нарисованы под форму её уха), тон — к коже рядом
        R4 = "/home/user/ext/CharMorph-db/characters/reom/textures/4K/LightSkin_Face_BaseColor.jpg"
        be = np.asarray(Image.open(R4).convert("RGB").resize((N, N), Image.LANCZOS)).astype(np.float32) / 255
        ring_ = (ndi.gaussian_filter(em_, 20) > 0.05) & (em_ < 0.05) & cov; core_ = em_ > 0.5
        g_ = np.median(mos[ring_], 0) / np.maximum(np.median(be[core_], 0), 1e-3); be = np.clip(be * g_, 0, 1)
        ew2 = np.clip(ndi.gaussian_filter(em_, 4) * 1.3, 0, 1)[..., None]; mos = mos * (1 - ew2) + be * ew2; em_ = em_ * 0
        print("уши из исходной текстуры: тон ×%s" % np.round(g_, 3))
    if os.environ.get("EARS") == "2":      # уши: двойной контур со снимков сглажен (форму передаёт сама геометрия уха)
        sm2 = mos[::2, ::2]; md2 = np.stack([ndi.zoom(ndi.median_filter(sm2[..., k], size=9), 2, order=1)[:N, :N] for k in range(3)], -1); md2 = np.stack([ndi.gaussian_filter(md2[..., k], 4) for k in range(3)], -1)
        mos = mos * (1 - em_[..., None]) + md2 * em_[..., None]; em_ = em_ * 0
    w = np.maximum(w, em_); print("уши с прежней текстуры: %.1f %% головы" % (100 * (em_[cov] > 0.5).mean()))
# цепочка на шее сзади (видна на снимке сзади): в зоне шеи сзади — медианный фильтр (тонкие тёмные линии исчезают)
nz = cov & (ny > 0.2) & (z < zchin + E("NAPEZ", 0.02)); nzf = ndi.gaussian_filter(nz.astype(np.float32), 8)[..., None]
sm4 = mos[::4, ::4]; med = np.stack([ndi.zoom(ndi.median_filter(sm4[..., k], size=11), 4, order=1)[:N, :N] for k in range(3)], -1);      # на уменьшенной копии (быстро)
mos = mos * (1 - nzf) + med * nzf; print("шея сзади: медианная чистка %.1f %% головы" % (100 * nz[cov].mean()))
if os.environ.get("CLEAN", "0") == "1":      # кожа вне лица: тон — гладкое поле в 3D (без границ кадров и шва развёртки), мелкая фактура — с чистой исходной текстуры модели
    base = face * w[..., None] + mos * (1 - w[..., None])
    ghost = cov & (earD < E("GZ", 0.03)) & (em0 < 0.3) if "earD" in dir() else np.zeros_like(cov)      # следы ушей со снимков на коже рядом
    val = cov & ~ghost; st_ = 2; vm = val[::st_, ::st_]; P3 = np.stack([x, y, z], -1)
    Pv = P3[::st_, ::st_][vm]; Cv = base[::st_, ::st_][vm]; vx = E("VOX", 0.003); lo = P3[cov].min(0) - 0.05; shp = tuple(((P3[cov].max(0) + 0.05 - lo) / vx).astype(int) + 1)
    ii = tuple(((Pv - lo) / vx).astype(int).T); acc = np.zeros(shp + (4,), np.float32)
    for k in range(3): np.add.at(acc[..., k], ii, Cv[:, k])
    np.add.at(acc[..., 3], ii, 1.0); sgv = E("LSIG", 0.02) / vx
    for k in range(4): acc[..., k] = ndi.gaussian_filter(acc[..., k], sgv)
    q = ((P3[cov] - lo) / vx).T; den3 = ndi.map_coordinates(acc[..., 3], q, order=1); LF = np.zeros_like(base)
    LF[cov] = np.stack([ndi.map_coordinates(acc[..., k], q, order=1) for k in range(3)], -1) / np.maximum(den3, 1e-6)[:, None]; del acc
    LF0_ = LF.copy()
    if E("TONEF", 0) == 1:      # тон всей кожи вне лица — как у лба со снимка (на снимке свод и шея того же тона, что лоб)
        fh = (w > 0.9) & cov & (z > zbrow + 0.003) & (z < zbrow + E("ZTOP", 0.03)); tgt = np.median(face[fh], 0); sk = cov & (w < 0.1)
        lm = np.median(LF[sk], 0); LV = E("LV", 0.5); LF[cov] = tgt * np.clip(LF[cov] / lm, 0.5, 2) ** LV
        print("тон кожи → лоб: было %s, стало %s" % (np.round(lm, 3), np.round(tgt, 3)))
    R4 = "/home/user/ext/CharMorph-db/characters/reom/textures/4K/LightSkin_Face_BaseColor.jpg"
    be_ = np.asarray(Image.open(R4).convert("RGB").resize((N, N), Image.LANCZOS)).astype(np.float32) / 255; hs = E("HSIG", 32) * N / 4096; cf = cov.astype(np.float32); cb = ndi.gaussian_filter(cf, hs)
    beb = np.stack([ndi.gaussian_filter(be_[..., k] * cf, hs) for k in range(3)], -1) / np.maximum(cb, 1e-4)[..., None]
    HF = np.clip(be_ / np.maximum(beb, 1e-3), E("HLO", 0.75), E("HHI", 1.25)); HF = 1 + (HF - 1) * E("HDET", 1.0)
    if "earD" in dir():      # кожа вокруг уха: нарисованные тени основания уха (ухо сдвинуто) — убрать, оставить поры
        zr = ndi.gaussian_filter(((earD < E("GZ", 0.03) + 0.01) & (em0 < 0.5)).astype(np.float32), 6)[..., None]; HF = HF * (1 - zr) + np.clip(HF, E("ELO", 0.95), E("EHI", 1.05)) * zr
    if os.environ.get("FACESRC") == "mos": face = mos.copy(); print("лицо — с мозаики снимков (анфас ИИ)")
    if E("TONEF", 0) == 2:      # делайтинг лица: запечённые тени снимка (крупнее ~2 см) убрать, черты оставить; вся кожа — один тон
        vmF = ((w > 0.5) & cov)[::st_, ::st_]; PvF = P3[::st_, ::st_][vmF]; CvF = face[::st_, ::st_][vmF]; iiF = tuple(((PvF - lo) / vx).astype(int).T); acc = np.zeros(shp + (4,), np.float32)
        for k in range(3): np.add.at(acc[..., k], iiF, CvF[:, k])
        np.add.at(acc[..., 3], iiF, 1.0); sgF = E("FSIG", 0.015) / vx
        for k in range(4): acc[..., k] = ndi.gaussian_filter(acc[..., k], sgF)
        dF = ndi.map_coordinates(acc[..., 3], q, order=1); LF0 = np.ones_like(base); LF0[cov] = np.stack([ndi.map_coordinates(acc[..., k], q, order=1) for k in range(3)], -1) / np.maximum(dF, 1e-6)[:, None]; del acc
        fd = face / np.maximum(LF0, 1e-3); fd = np.clip(fd, 0.3, 2.0); tg = np.median(face[(w > 0.9) & cov], 0) * E("TG", 1.0)
        ff = np.stack([np.full((N, N), tg[k], np.float32) for k in range(3)], -1); clean = np.clip(ff * HF, 0, 1); facef = np.clip(ff * fd, 0, 1); face = np.where(cov[..., None], facef, face)
        lid = cov & (z > zbrow - 0.035) & (z < zbrow - 0.004); kr = tg[0] / tg[1]; rmax = facef[..., 1] * kr * E("RED", 1.04); fix = lid[..., None] & (np.arange(3) == 0)[None, None]
        facef = np.where(fix, np.minimum(facef, rmax[..., None]), facef); face = np.where(cov[..., None], facef, face); print("красная кромка век убрана (%.2f %% текселей)" % (100 * (lid & (facef[..., 0] >= rmax - 1e-4)).mean()))
        print("делайтинг: тон кожи %s" % np.round(tg, 3))
    clean = np.clip(LF * HF, 0, 1) if E("TONEF", 0) != 2 else clean; wf = w * np.clip((earD - 0.02) / 0.01, 0, 1) if "earD" in dir() else w
    out = face * wf[..., None] + clean * (1 - wf[..., None]); out[~cov] = base[~cov]
    print("кожа вне лица: тон 3D-полем (%.0f мм), фактура с исходной текстуры; следы ушей убраны с %.1f %% головы" % (E("LSIG", 0.02) * 1000, 100 * ghost[cov].mean()))
else:
    out = face * w[..., None] + mos * (1 - w[..., None])
out = out; Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(sys.argv[1])
print("лицо с прежней текстуры: %.1f %% головы; остальное — мозаика" % (100 * (w[cov] > 0.5).mean()))
