"""Ресницы на фото ИИ 1 — отдельные волоски. Отклик «тёмная линия» (гессиан, σ = SIG px), нормирован по полосе ресниц. Корни — по контуру
заказчика (reom/eye_contour.json) через 0.4 px, сдвинуты наружу на R0U (верх) / R0L (низ) px. Из каждого корня — веер дуг (угол от нормали
±AMAX°, кривизна из KAP); оценка дуги — средний отклик на участке от RA px до длины ℓ (ℓ — пока отклик держится выше TEND). Отбор жадный:
лучшие дуги, которые не идут ближе DMIN px к уже принятым на участке r > RA. Пишет reom/lash_strands.json {глаз: {up/lo: [[[x,y],..],..]}}
(корень первым) и картинку проверки reom/_lashdet_*.png. python lash_detect.py"""
import os, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + "nw/photo_clean.jpg").convert("RGB"); A = np.asarray(ph).astype(np.float32) / 255; L = A.mean(2); CJ = json.load(open(S + "reom/eye_contour.json"))
def ridge(sig):
    g = ndi.gaussian_filter(L, sig); gyy = ndi.gaussian_filter(L, sig, order=(2, 0)); gxx = ndi.gaussian_filter(L, sig, order=(0, 2)); gxy = ndi.gaussian_filter(L, sig, order=(1, 1))
    tr = gxx + gyy; disc = np.sqrt(np.clip((gxx - gyy) ** 2 / 4 + gxy ** 2, 0, None)); return np.clip(tr / 2 + disc, 0, None) * sig * sig
R = ridge(E("SIG", 0.8))
def samp(img, P): return ndi.map_coordinates(img, [P[..., 1] - .5, P[..., 0] - .5], order=1, mode="nearest")
out = {}
TH = np.radians(np.arange(-E("AMAX", 72), E("AMAX", 72) + 0.1, 2.0)); KAP = np.array([-0.06, -0.03, 0.0, 0.03, 0.06]); DR = 0.25
for key, v in CJ.items():
    U = np.array(v["up"]); Lw = np.array(v["lo"]); cen = np.r_[U, Lw].mean(0); res = {}
    for br, Pl, r0, LMAX, T, TEND in (("up", U, E("R0U", 0.8), E("LMU", 16), E("TU", 0.30), E("TEU", 0.15)), ("lo", Lw, E("R0L", 2.0), E("LML", 14), E("TL", 0.30), E("TEL", 0.15))):
        Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pl, axis=0), axis=1))]; ss = np.arange(E("CEND", 2.5), Ls[-1] - E("CEND", 2.5), E("RS", 0.4))
        C0 = np.c_[np.interp(ss, Ls, Pl[:, 0]), np.interp(ss, Ls, Pl[:, 1])]; tg = np.c_[np.interp(ss + .5, Ls, Pl[:, 0]) - np.interp(ss - .5, Ls, Pl[:, 0]), np.interp(ss + .5, Ls, Pl[:, 1]) - np.interp(ss - .5, Ls, Pl[:, 1])]
        tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.c_[-tg[:, 1], tg[:, 0]]; nr *= np.sign(((C0 - cen) * nr).sum(1))[:, None]
        Rt = C0 + nr * r0
        band = samp(R, (Rt + nr * 2.5)); Rn = R / (np.percentile(band, 85) + 1e-9)
        rr = np.arange(0, LMAX + 1e-6, DR); ia = int(E("RA", 2.5) / DR)
        cands = []; tfr = ss / Ls[-1]; uin = (1 - tfr) if key == "-1" else tfr                # 0 — внутренний уголок, 1 — внешний
        lo_cut, hi_cut = ((E("UIN", 0.15), 1.0) if br == "up" else (E("LIN", 0.28), E("LOUT", 0.96)))
        def dcont(q): return np.min(np.linalg.norm(Pl - q, axis=1))
        for i in range(len(Rt)):
            if not (lo_cut <= uin[i] <= hi_cut): continue
            a0 = np.arctan2(nr[i, 1], nr[i, 0])
            ang = a0 + TH[:, None, None] + KAP[None, :, None] * rr[None, None, :]                        # (nθ, nκ, nr)
            dx = np.cumsum(np.cos(ang) * DR, -1) - np.cos(ang[..., :1]) * DR; dy = np.cumsum(np.sin(ang) * DR, -1) - np.sin(ang[..., :1]) * DR
            P = np.stack([Rt[i, 0] + dx, Rt[i, 1] + dy], -1); val = samp(Rn, P)                         # (nθ, nκ, nr)
            vs = ndi.uniform_filter1d(val, size=5, axis=-1)
            alive = np.cumprod(vs[..., ia:] > TEND, -1).astype(bool); ln = alive.sum(-1)                    # длина участка, где отклик держится
            cs = np.cumsum(val[..., ia:], -1); mean = np.where(ln > 0, np.take_along_axis(cs, np.clip(ln - 1, 0, None)[..., None], -1)[..., 0] / np.maximum(ln, 1), 0)
            score = mean * np.minimum(1, ln * DR / E("LREF", 5.0))
            for _ in range(4):                                                                             # лучшая дуга, что уходит от века (не вдоль)
                j = np.unravel_index(np.argmax(score), score.shape)
                if score[j] <= T or ln[j] * DR < E("LMIN", 2.0): break
                n_ = ia + ln[j]; pth_ = P[j][:n_ + 1]
                amax = np.radians(E("AUP", 62) if br == "up" else E("ALO", 50)); th_ = abs(TH[j[0]] + KAP[j[1]] * n_ * DR / 2)        # средний угол дуги к нормали
                op = pth_[ia:]; tv = np.gradient(op, axis=0); tv /= np.linalg.norm(tv, axis=1, keepdims=True) + 1e-9; pv = np.c_[-tv[:, 1], tv[:, 0]]
                Lg = ndi.gaussian_filter(L, 0.5) if "Lg" not in globals() else globals()["Lg"]; globals()["Lg"] = Lg
                ctr = (0.5 * (samp(Lg, op + pv * E("SIDE", 1.6)) + samp(Lg, op - pv * E("SIDE", 1.6))) - samp(Lg, op)).mean()   # волосок темнее, чем по бокам
                if dcont(pth_[-1]) >= E("RADF", 0.55) * n_ * DR and th_ <= amax and ctr >= E("CT", 0.035): cands.append((score[j], i, pth_)); break
                score[j] = 0
        cands.sort(key=lambda c: -c[0]); acc = []
        for sc_, i, pth_ in cands:
            outer = pth_[ia:]
            if any(np.min(np.linalg.norm(outer[:, None] - q[None, ia:], axis=-1)) < E("DMIN", 1.1) for q in acc): continue
            acc.append(pth_)
        # заполнение по фото: между найденными волосками — там, где на фото тёмный ряд ресниц, но отдельный волосок не выделить. Направление,
        # кривизна и длина — от соседних найденных (по положению на веке); принимается, если на фото вдоль всей ресницы темно (относительно
        # кожи над рядом ресниц) и она не ближе DMIN к уже принятым.
        if E("FILL", 1) and (br == "up" or E("FILLLO", 0)) and len(acc) >= 2:
            jr = np.array([np.argmin(np.linalg.norm(C0 - p_[0], axis=1)) for p_ in acc]); sr = ss[jr]
            vv = np.array([p_[-1] - p_[0] for p_ in acc]); a_rel = np.array([np.arctan2(*(v_[::-1])) - np.arctan2(nr[j, 1], nr[j, 0]) for v_, j in zip(vv, jr)]); a_rel = (a_rel + np.pi) % (2 * np.pi) - np.pi
            ln_ = np.array([len(p_) * DR for p_ in acc]); o_ = np.argsort(sr)
            skinref = samp(ndi.gaussian_filter(L, 1.0), Rt + nr * E("SKD", 17.0)); Lg2 = ndi.gaussian_filter(L, 0.5); nfill = 0
            for i in range(0, len(Rt), int(round(E("FST", 0.8) / E("RS", 0.4)))):
                if not (lo_cut <= uin[i] <= hi_cut): continue
                ang_i = np.interp(ss[i], sr[o_], a_rel[o_]); L_i = np.interp(ss[i], sr[o_], ln_[o_])
                a0 = np.arctan2(nr[i, 1], nr[i, 0]) + ang_i; rr_ = np.arange(0, L_i + 1e-6, DR)
                pth_ = np.c_[Rt[i, 0] + np.cos(a0) * rr_, Rt[i, 1] + np.sin(a0) * rr_]
                dk_ = skinref[i] - samp(Lg2, pth_[ia:])
                if len(dk_) < 4 or np.percentile(dk_, 30) < E("FDK", 0.12): continue
                if any(np.min(np.linalg.norm(pth_[ia:, None] - q[None, ia:], axis=-1)) < E("DMIN", 1.1) for q in acc): continue
                acc.append(pth_); nfill += 1
            print("   заполнено по фото: %d" % nfill)
        # ширина и тёмность волоска по фото: поперёк волоска — провал яркости относительно фона по бокам (±SW px); ширина — на половине провала
        Lb = ndi.gaussian_filter(L, 0.35); outl = []
        for p_ in acc:
            tv = np.gradient(p_, axis=0); tv /= np.linalg.norm(tv, axis=1, keepdims=True) + 1e-9; pv = np.c_[-tv[:, 1], tv[:, 0]]
            offs = np.linspace(-E("SW", 2.5), E("SW", 2.5), 41); prof = samp(Lb, p_[:, None, :] + offs[None, :, None] * pv[:, None, :])   # (n, 41)
            bg = 0.5 * (prof[:, :4].mean(1) + prof[:, -4:].mean(1)); mn = prof[:, 15:26].min(1); depth_ = np.clip(bg - mn, 0, None)
            half = bg - depth_ / 2; wv = np.array([(prof[k] < half[k]).sum() * (offs[1] - offs[0]) for k in range(len(p_))])
            wv = np.where(depth_ > 0.02, wv, 0); wv = ndi.median_filter(wv, 5, mode="nearest")
            dk = float(np.median(depth_[ia:])) if len(p_) > ia + 2 else float(np.median(depth_))
            ds = ndi.uniform_filter1d(depth_, 5, mode="nearest"); good = np.where(ds >= E("TRIM", 0.4) * dk)[0]
            n_end = max(ia + 4, (good.max() + 1) if len(good) else len(p_)); n_end = min(n_end, len(p_))          # кончик — где провал на фото кончается
            outl.append({"pts": p_[:n_end].tolist(), "w": np.clip(wv[:n_end], 0, E("WMAX", 1.8)).tolist(), "dark": dk})
        res[br] = outl
        lens = [len(p) * DR for p in acc]
        print("глаз %s, %s: волосков %d (кандидатов %d), длина в кадре сред %.1f px (%.1f…%.1f)" % ("её правый" if key == "-1" else "её левый", "верх" if br == "up" else "низ", len(acc), len(cands), np.mean(lens) if lens else 0, min(lens) if lens else 0, max(lens) if lens else 0))
    out[key] = res
json.dump(out, open(S + "reom/lash_strands.json", "w"))
Z = 8
for key, v in CJ.items():
    P = np.array(v["up"] + v["lo"]); x0, y0 = (P.min(0) - [8, 24]).astype(int); x1, y1 = (P.max(0) + [8, 16]).astype(int)
    im = ph.crop((x0, y0, x1, y1)).resize(((x1 - x0) * Z, (y1 - y0) * Z), Image.LANCZOS); im2 = im.copy(); d = ImageDraw.Draw(im2)
    for br in ("up", "lo"):
        d.line([((x - x0) * Z, (y - y0) * Z) for x, y in v[br]], fill=(0, 255, 255), width=1)
        for st in out[key][br]:
            st = st["pts"]; d.line([((x - x0) * Z, (y - y0) * Z) for x, y in st], fill=(255, 60, 0), width=2); x, y = st[0]; d.ellipse(((x - x0) * Z - 3, (y - y0) * Z - 3, (x - x0) * Z + 3, (y - y0) * Z + 3), fill=(255, 255, 0))
    o = Image.new("RGB", (im.width, im.height * 2 + 6)); o.paste(im, (0, 0)); o.paste(im2, (0, im.height + 6)); o.save(S + "reom/_lashdet_%s.png" % ("R" if key == "-1" else "L"))
