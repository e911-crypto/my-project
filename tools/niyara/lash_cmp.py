"""Сравнение верхних ресниц рендера с фото ИИ 1 одним и тем же замером (как lash_field.py): по дуге века (u: 0 — внутренний уголок,
1 — наружный) огибающая h (px фото), масса тёмности (сумма поперёк полосы 0…HMAX), «шипастость» — разброс тёмности вдоль века на
высоте 2…6 px. Рендер: кадр blink_video (камера на фото x 845…1175, y 300…470), может быть полосой BORDER (y0 — доля сверху);
сдвиг по высоте уточняется по глазу (под контуром фото и рендер совпадают). Пишет reom/_lcmp_{key}.png (фото | рендер крупно).
python lash_cmp.py render.png [y0frac]"""
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); K = 3
FX0, FX1, FY0, FY1, FW, FH = 845, 1175, 300, 470, 1280, 659
ph = np.asarray(Image.open(S + "nw/photo_clean_x3.png").convert("RGB")).astype(np.float32)
rn = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32); y0f = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
FD = np.load(S + "reom/lash_field.npz"); HMAX, B1, B2 = E("HMAX", 24), E("B1", 14), E("B2", 24)
sx, sy = FW / (FX1 - FX0), FH / (FY1 - FY0)
def samp_ph(img, X, Y, c=None): return np.stack([ndi.map_coordinates(img[..., k], [Y * K - .5, X * K - .5], order=1, mode="nearest") for k in range(3)], -1)
def samp_rn(img, X, Y, oy): return np.stack([ndi.map_coordinates(img[..., k], [(Y - FY0) * sy - .5 - oy, (X - FX0) * sx - .5], order=1, mode="nearest") for k in range(3)], -1)
# сдвиг по высоте: по глазу (радужка/белок) обоих глаз
yy, xx = np.mgrid[380:430:0.25, 880:1140:0.25]; best = None
base = samp_ph(ph, xx, yy).mean(-1)
for oy in np.arange(round(y0f * FH) - 4, round(y0f * FH) + 4.01, 0.25):
    r = samp_rn(rn, xx, yy, oy).mean(-1); e = np.nanmean(np.abs(r - r.mean() - (base - base.mean())))
    if best is None or e < best[0]: best = (e, oy)
oy = best[1]; print("сдвиг рендера по высоте: %.2f px кадра (ошибка %.1f)" % (oy, best[0]))
def field(L, hs):
    sk = (hs >= B1) & (hs <= B2); ref = np.percentile(L[:, sk], 70, axis=1); ref = ndi.gaussian_filter1d(ref, 3 * K, mode="nearest")
    d = np.clip((ref[:, None] - L) / ref[:, None], 0, 1); Ln = 1 - d; bg = ndi.grey_closing(Ln, size=(int(E("CW", 5) * K), 1)); con = (bg - Ln) / np.maximum(bg, 1e-3)
    msk = (con > E("TC", 0.10)) | (d > E("TA", 0.45)); msk = ndi.binary_opening(msk, np.ones((2, 2))); lab, nl = ndi.label(msk)
    bs = set(np.unique(lab[:, :int(1.5 * K)])) - {0}; msk = np.isin(lab, list(bs))
    h = np.array([hs[np.where(m)[0].max()] if m.any() else 0.0 for m in msk]); h = ndi.gaussian_filter1d(ndi.maximum_filter1d(h, 2 * K), 1.5 * K, mode="nearest")
    mass = (d * msk).sum(1) / K; band = (hs >= 2) & (hs <= 6); prof = d[:, band].mean(1)
    return h, mass, prof, d
for key in ("-1", "1"):
    P = FD[key + "_P"]; nr = FD[key + "_nr"]; u = FD[key + "_u"]; hs = FD[key + "_hs"]
    X = P[:, None, 0] + nr[:, None, 0] * hs[None]; Y = P[:, None, 1] + nr[:, None, 1] * hs[None]
    Lp = samp_ph(ph, X, Y).mean(-1); Lr = samp_rn(rn, X, Y, oy).mean(-1)
    hp, mp, pp, dp = field(Lp, hs); hr, mr, pr, dr = field(Lr, hs)
    print("глаз %s (%s):  u      h фото/рендер   масса фото/рендер   тёмн.2-6 фото/рендер   шипы фото/рендер" % (key, "её правый" if key == "-1" else "её левый"))
    for ua in np.arange(0, 1, 0.1):
        m = (u >= ua) & (u < ua + 0.1)
        hpf = ndi.gaussian_filter1d(pp, 1.0 * K) ; spp = np.std(pp[m] - ndi.gaussian_filter1d(pp, 4 * K)[m]); spr = np.std(pr[m] - ndi.gaussian_filter1d(pr, 4 * K)[m])
        print("   %.1f-%.1f   %5.1f / %5.1f     %5.2f / %5.2f        %.3f / %.3f          %.3f / %.3f" % (ua, ua + .1, hp[m].mean(), hr[m].mean(), mp[m].mean(), mr[m].mean(), pp[m].mean(), pr[m].mean(), spp, spr))
    mm = (u > 0.1) & (u < 0.95)
    print("   итого (u 0.1–0.95): h %.1f / %.1f; масса %.2f / %.2f; тёмность %.3f / %.3f" % (hp[mm].mean(), hr[mm].mean(), mp[mm].mean(), mr[mm].mean(), pp[mm].mean(), pr[mm].mean()))
    # картинка: фото | рендер, в координатах фото ×6
    x0, x1, y0, y1 = P[:, 0].min() - 12, P[:, 0].max() + 12, P[:, 1].min() - 22, P[:, 1].max() + 4; Z = 8
    gy, gx = np.mgrid[y0:y1:1 / Z, x0:x1:1 / Z]
    A = samp_ph(ph, gx, gy); B = samp_rn(rn, gx, gy, oy)
    Image.fromarray(np.clip(np.concatenate([A, np.full((A.shape[0], 6, 3), 255.0), B], 1), 0, 255).astype(np.uint8)).save(S + "reom/_lcmp_%s.png" % key)
