"""Ресницы на фото ИИ 1 — отдельные волоски, прослеживанием (как брови): полоса снаружи контура заказчика (верх: R0U..BU px, низ: R0L..BL px),
без внутреннего уголка (доля века UIN/LIN от него); отклик «тёмная линия» (гессиан σ=SIG), направление — гессиан σ=SIGO. Затравки — сильные
точки полосы; штрих прослеживается в обе стороны; конец у века продлевается по направлению до линии ресниц (корень на контуре + R0 px).
Волосок должен уходить от века (угол к нормали ≤ AUP/ALO). Ширина/тёмность — по фото. Пишет reom/lash_strands.json и reom/_lashdet2.png."""
import os, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from matplotlib.path import Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + "nw/photo_clean.jpg").convert("RGB"); A = np.asarray(ph).astype(np.float32) / 255; L = A.mean(2); PH, PW = L.shape; CJ = json.load(open(S + "reom/eye_contour.json"))
def hess(sig):
    gxx = ndi.gaussian_filter(L, sig, order=(0, 2)); gyy = ndi.gaussian_filter(L, sig, order=(2, 0)); gxy = ndi.gaussian_filter(L, sig, order=(1, 1))
    tr = gxx + gyy; disc = np.sqrt(np.clip((gxx - gyy) ** 2 / 4 + gxy ** 2, 0, None)); l1 = tr / 2 + disc
    vx, vy = gxy, l1 - gxx; nn = np.hypot(vx, vy) + 1e-12; return np.clip(l1, 0, None) * sig * sig, vx / nn, vy / nn
R, _, _ = hess(E("SIG", 0.7)); _, cx, cy = hess(E("SIGO", 0.9)); tx, ty = -cy, cx
def samp(img, P): return ndi.map_coordinates(img, [P[..., 1] - .5, P[..., 0] - .5], order=1, mode="nearest")
yy, xx = np.mgrid[0:PH, 0:PW]
out = {}; Z = 8; tiles = []
for key, v in CJ.items():
    U = np.array(v["up"]); Lw = np.array(v["lo"]); poly = np.r_[U, Lw[::-1]]; cen = poly.mean(0); res = {}
    bx0, by0 = (poly.min(0) - 20).astype(int); bx1, by1 = (poly.max(0) + 20).astype(int)
    G = np.c_[xx[by0:by1, bx0:bx1].ravel() + .5, yy[by0:by1, bx0:bx1].ravel() + .5]; inside = Path(poly).contains_points(G).reshape(by1 - by0, bx1 - bx0)
    dist = ndi.distance_transform_edt(~inside)                                                   # px снаружи контура
    for br, Pl, r0, bw, lin_, lout_, amax in (("up", U, E("R0U", 0.8), E("BU", 15), E("UIN", 0.12), 1.0, E("AUP", 65)), ("lo", Lw, E("R0L", 2.0), E("BL", 13), E("LIN", 0.28), E("LOUT", 0.97), E("ALO", 50))):
        Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pl, axis=0), axis=1))]
        # полоса этой ветви: снаружи, ближайшая точка контура — на ветви и в допустимой доле века
        Pq = G.reshape(by1 - by0, bx1 - bx0, 2); dd = np.linalg.norm(Pq[..., None, :] - Pl[None, None, ::4, :], axis=-1); jn = dd.argmin(-1) * 4
        tfr = Ls[np.clip(jn, 0, len(Ls) - 1)] / Ls[-1]; uin = (1 - tfr) if key == "-1" else tfr
        yu = np.interp(Pq[..., 0], U[:, 0], U[:, 1]); yl = np.interp(Pq[..., 0], Lw[:, 0], Lw[:, 1]); side_ok = (Pq[..., 1] < yu) if br == "up" else (Pq[..., 1] > yl)
        band = (~inside) & (dist > E("BIN", 1.2)) & (dist < bw) & side_ok & (uin >= lin_) & (uin <= lout_)
        M = np.zeros_like(L, bool); M[by0:by1, bx0:bx1] = band; Md = ndi.binary_dilation(M, iterations=2)
        Rn = R / (np.percentile(R[M], 90) + 1e-9)
        occ = np.zeros((PH * 2, PW * 2), bool)
        def occupied(q): return occ[int(np.clip(q[1] * 2, 0, PH * 2 - 1)), int(np.clip(q[0] * 2, 0, PW * 2 - 1))]
        def dcont(q): return np.min(np.linalg.norm(Pl - q, axis=1))
        def trace(p0, d0):
            pts = [p0.copy()]; d = d0
            for _ in range(int(E("MAXS", 40))):
                q = pts[-1]; t = np.array([samp(tx, q[None])[0], samp(ty, q[None])[0]]); t /= np.linalg.norm(t) + 1e-9
                if t @ d < 0: t = -t
                if t @ d < np.cos(np.radians(E("TURN", 20))): t = d
                nq = q + t * 0.5; crs = np.array([-t[1], t[0]]); offs = np.linspace(-0.5, 0.5, 5); v_ = samp(Rn, nq[None] + offs[:, None] * crs[None]); nq = nq + crs * offs[np.argmax(v_)] * 0.6
                iy, ix = int(nq[1]), int(nq[0])
                if dcont(nq) < r0 + 0.3: pts.append(nq); break                             # дошли до линии ресниц
                if samp(Rn, nq[None])[0] < E("TE", 0.25) or not Md[iy, ix] or (len(pts) > 2 and occupied(nq)): break
                pts.append(nq); d = t
            return np.array(pts)
        ys_, xs_ = np.nonzero(M & (Rn > E("TS", 0.5))); order = np.argsort(-Rn[ys_, xs_]); acc = []
        for k in order:
            p0 = np.array([xs_[k] + .5, ys_[k] + .5])
            if occupied(p0): continue
            t0 = np.array([tx[ys_[k], xs_[k]], ty[ys_[k], xs_[k]]]); st = np.r_[trace(p0, -t0)[::-1], trace(p0, t0)[1:]]
            if len(st) < 3: occ[int(p0[1] * 2), int(p0[0] * 2)] = True; continue
            if dcont(st[0]) > dcont(st[-1]): st = st[::-1]                                     # корень — у века
            # продлить к линии ресниц по направлению начала
            dr = dcont(st[0])
            if dr > r0 + 0.3:
                d0 = st[0] - st[min(3, len(st) - 1)]; d0 /= np.linalg.norm(d0) + 1e-9; ext = [st[0]]
                for _ in range(int(E("EXT", 10) / 0.5)):
                    q = ext[-1] + d0 * 0.5; ext.append(q)
                    if dcont(q) <= r0 + 0.3: break
                if dcont(ext[-1]) > r0 + 0.6: occ[int(p0[1] * 2), int(p0[0] * 2)] = True; continue   # не дотянулся до века — не ресница
                st = np.r_[np.array(ext[::-1]), st[1:]]
            ln = np.sum(np.linalg.norm(np.diff(st, axis=0), axis=1)); jr = np.argmin(np.linalg.norm(Pl - st[0], axis=1)); tg = Pl[min(jr + 1, len(Pl) - 1)] - Pl[max(jr - 1, 0)]
            nrm = np.array([-tg[1], tg[0]]); nrm /= np.linalg.norm(nrm); nrm *= np.sign((st[0] - cen) @ nrm); vv = st[-1] - st[0]; ang = np.degrees(np.arccos(np.clip(vv @ nrm / (np.linalg.norm(vv) + 1e-9), -1, 1)))
            if ln < E("LMIN", 3.0) or ang > amax or dcont(st[-1]) < E("RADF", 0.5) * ln: occ[int(p0[1] * 2), int(p0[0] * 2)] = True; continue
            for q in st:
                for oy in (-1, 0, 1):
                    for ox in (-1, 0, 1): occ[int(np.clip(q[1] * 2 + oy, 0, PH * 2 - 1)), int(np.clip(q[0] * 2 + ox, 0, PW * 2 - 1))] = True
            if len(st) > 4:
                sm = np.c_[ndi.gaussian_filter1d(st[:, 0], 1.5, mode="nearest"), ndi.gaussian_filter1d(st[:, 1], 1.5, mode="nearest")]; w_ = np.clip(np.minimum(np.arange(len(st)), np.arange(len(st))[::-1]) / 3.0, 0, 1)[:, None]; st = st * (1 - w_) + sm * w_
            tv = np.gradient(st, axis=0); tv /= np.linalg.norm(tv, axis=1, keepdims=True) + 1e-9; pv = np.c_[-tv[:, 1], tv[:, 0]]
            offs = np.linspace(-2.0, 2.0, 33); prof = samp(ndi.gaussian_filter(L, 0.35), st[:, None, :] + offs[None, :, None] * pv[:, None, :]); bgp = 0.5 * (prof[:, :4].mean(1) + prof[:, -4:].mean(1))
            dep = np.clip(bgp - prof[:, 12:21].min(1), 0, None); outer = np.array([dcont(q) for q in st]) > E("RA", 2.5)
            acc.append({"pts": st.tolist(), "dark": float(np.median(dep[outer])) if outer.sum() > 2 else float(np.median(dep))})
        res[br] = acc
        lens = [np.sum(np.linalg.norm(np.diff(np.array(s_["pts"]), axis=0), axis=1)) for s_ in acc]
        print("глаз %s, %s: волосков %d, длина в кадре сред %.1f px (%.1f…%.1f)" % ("её правый" if key == "-1" else "её левый", "верх" if br == "up" else "низ", len(acc), np.mean(lens) if lens else 0, min(lens) if lens else 0, max(lens) if lens else 0))
    out[key] = res
    x0, y0, x1, y1 = bx0 + 6, by0 + 2, bx1 - 6, by1 - 2
    im = ph.crop((x0, y0, x1, y1)).resize(((x1 - x0) * Z, (y1 - y0) * Z), Image.LANCZOS); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for br in ("up", "lo"):
        d.line([((x - x0) * Z, (y - y0) * Z) for x, y in v[br]], fill=(0, 255, 255, 160), width=1)
        for s_ in res[br]:
            q = np.array(s_["pts"]); d.line([((x - x0) * Z, (y - y0) * Z) for x, y in q], fill=(0, 255, 0, 150), width=2)
    im2 = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"); t_ = Image.new("RGB", (im.width, im.height * 2 + 4), (255, 255, 255)); t_.paste(im, (0, 0)); t_.paste(im2, (0, im.height + 4)); tiles.append(t_)
json.dump(out, open(S + "reom/lash_strands.json", "w"))
W = sum(t.width for t in tiles) + 8; o = Image.new("RGB", (W, max(t.height for t in tiles)), (255, 255, 255)); x = 0
for t in tiles: o.paste(t, (x, 0)); x += t.width + 8
o.save(S + "reom/_lashdet2.png"); print("картинка", o.size)
