"""Hilux: крайние дефлекторы по снимку 2018_Toyota_HiLux_Invincible_X_facelift_Interior (контур снят лучами камеры на лист торпедо, tools_py/hil_vent_px.py).
Снаружи и снизу — широкий глянцевый серп с хромом, изнутри проём закрывает выпуклый край панели подушки безопасности, сверху — серебристая полоса.
Рамка строится по контуру точка за точкой на поверхности листа, под ней настоящее отверстие: плоская рамка тонула в выпуклой торпедо (IMG_2825, IMG_2826)."""
import numpy as np
from scipy.interpolate import PchipInterpolator as PC
from mesh_lib import unit
from pk_lib import sdf, ccw
from l2_vent import shell, mid
XV, YV = .715, 1.153
def rs(P, n):      # n точек по длине плавной линии
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; w = np.linspace(0, d[-1], 600); Q = np.stack([PC(d, P[:, k])(w) for k in (0, 1)], 1); e = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = np.linspace(0, e[-1], n + 1)[:-1]
    return np.stack([np.interp(t, e, Q[:, k]) for k in (0, 1)], 1)
NT, NA, NI = 60, 150, 80      # верх, наружный серп с низом, внутренний край
OV = np.concatenate([rs([(-.0580, .0500), (.0640, .0530)], NT), rs([(.0640, .0530), (.0715, .0400), (.0750, .0270), (.0740, .0120), (.0690, 0), (.0585, -.0165), (.0420, -.0320), (.0200, -.0440), (-.0120, -.0510), (-.0500, -.0538), (-.0850, -.0540)], NA), rs([(-.0850, -.0540), (-.0735, -.0320), (-.0655, -.0160), (-.0595, -.0010), (-.0545, .0130), (-.0525, .0240), (-.0532, .0370), (-.0580, .0500)], NI)])
IV = np.concatenate([rs([(-.0545, .0462), (.0440, .0480)], NT), rs([(.0440, .0480), (.0508, .0370), (.0540, .0250), (.0512, .0090), (.0435, -.0070), (.0310, -.0212), (.0130, -.0328), (-.0260, -.0402), (-.0600, -.0440), (-.0790, -.0462)], NA), rs([(-.0790, -.0462), (-.0692, -.0310), (-.0615, -.0160), (-.0553, -.0010), (-.0505, .0130), (-.0485, .0240), (-.0492, .0360), (-.0545, .0462)], NI)])
ARC = np.arange(NT - 1, NT + NA + 1); LIP = np.arange(NT + NA - 1, NT + NA + NI + 1) % len(OV)
VV = (.0345, .0215, .0070, -.0085, -.0245)

def hole(xs, G, zf):      # точки сетки листа — на контур под рамкой; ins — клетки, которых больше нет
    G = G.copy(); ins = np.zeros(G.shape[:2], bool); C = mid(OV, IV, .5); D = np.concatenate([C + (np.roll(C, -1, 0) - C) * t for t in np.arange(0, 1, .25)]); z = np.array([zf(x) for x in xs])[:, None]
    for s in (1, -1):
        q = np.stack([s * G[..., 0] - XV, G[..., 1] - YV], -1); ok = (np.abs(q[..., 0]) < .10) & (np.abs(q[..., 1]) < .07) & (G[..., 2] < z + .06) & (np.arange(G.shape[1])[None] > 60); J = np.argwhere(ok); h = sdf(q[ok], ccw(C)) > 0; J = J[h]; ins[tuple(J.T)] = True
        for (u, v), p in zip(J, q[ok][h]):
            e = D[np.argmin(((D - p) ** 2).sum(1))]; x, y = s * (XV + e[0]), YV + e[1]; G[u, v] = (x, y, face(xs, G0(G), zf, x, y))
    return G, ins
_g = {}
def G0(G): return _g.setdefault("g", G.copy())
def face(xs, G, zf, x, y):      # z листа в точке, ровно между сечениями
    i = int(np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)); k = np.clip((x - xs[i]) / (xs[i + 1] - xs[i]), 0, 1); r = []
    for a in (i, i + 1):
        Y, Z = G[a, 60:, 1], G[a, 60:, 2]; f = Z < zf(xs[a]) + .060; o = np.argsort(Y[f]); r.append(np.interp(y, Y[f][o], Z[f][o]))
    return r[0] * (1 - k) + r[1] * k

RIM = [(0, None), (0, .0010), (.05, .0024), (.14, .0036), (.30, .0044), (.55, .0042), (.78, .0032), (.92, .0014), (.985, -.0004), (1, -.0022), (1, -.0070), (1, -.0130)]
def side(K, xs, G, zf, s):
    F = lambda x, y: np.array([face(xs, G, zf, a, b) for a, b in zip(x, y)]); X = lambda q: s * (XV + q[:, 0]); Y = lambda q: YV + q[:, 1]; T = lambda q: np.stack([np.ones(len(q)), q[:, 0], q[:, 1], q[:, 0] ** 2, q[:, 0] * q[:, 1], q[:, 1] ** 2], 1)
    so = F(X(OV), Y(OV)); k = np.linalg.lstsq(T(OV), so, rcond=None)[0]; sm = lambda q: T(q) @ k; d0 = float(np.maximum(sm(OV) - so, 0).max()); print("дефлектор", s, "рамка выше листа на", round(d0 * 1000, 1), "мм")
    n = np.array([s * k[1], k[2], -1.]); n /= np.linalg.norm(n); pt = lambda q, h: np.stack([X(q), Y(q), sm(q) - d0], 1) + n * np.reshape(h, (-1, 1) if np.ndim(h) else ())
    P = np.stack([np.stack([X(OV), Y(OV), so + .0012], 1) if h is None else pt(mid(OV, IV, t), h) for t, h in RIM], 1); c = pt(np.zeros((1, 2)), 0.)[0]; shell(K, "frit", P, c + n * .5)
    W = np.stack([pt(IV, h) for h in (-.0125, -.022, -.045)], 1); shell(K, "black", W, c - n * .02); m = len(IV); K.put("black", pt(np.concatenate([[[0, 0]], IV]), -.044), np.repeat(n[None], m + 1, 0), [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)])
    # хром: тонкая кромка проёма по всему серпу, утолщение внизу и отдельный наружный штрих
    a = np.linspace(0, 1, len(ARC)); w = .0010 + .0016 * np.exp(-((a - .84) / .13) ** 2) + .0010 * np.exp(-((a - .06) / .09) ** 2); q = mid(OV[ARC], IV[ARC], .90); b = pt(q, .0016)
    e = unit(pt(IV[ARC], .0016) - pt(OV[ARC], .0016)); K.surf("chrome", np.stack([b + e * (np.cos(v) * w)[:, None] + n * (np.sin(v) * w * .75)[:, None] for v in np.linspace(0, 2 * np.pi, 17)], 1), out=b[:, None])
    r = (a > .02) & (a < .34); g = np.sin(np.pi * (a[r] - .02) / .32) ** .6 * .0021 + .0001; b = pt(mid(OV[ARC], IV[ARC], .13)[r], .0030); K.surf("chrome", np.stack([b + e[r] * (np.cos(v) * g * 1.5)[:, None] + n * (np.sin(v) * g * .6)[:, None] for v in np.linspace(0, 2 * np.pi, 15)], 1), out=b[:, None])
    # выпуклый край панели подушки безопасности
    b = pt(mid(OV[LIP], IV[LIP], .35), .0010); e = unit(pt(IV[LIP], 0.) - pt(OV[LIP], 0.)); f = np.minimum(1, np.minimum(np.linspace(0, 1, len(LIP)), np.linspace(1, 0, len(LIP))) * 9)[:, None]
    PR = [(-.0165, -.0012), (-.0125, .0016), (-.0080, .0040), (-.0040, .0054), (0, .0060), (.0030, .0054), (.0050, .0036), (.0058, .0008), (.0056, -.0060), (.0050, -.0140)]; Q = np.stack([b + e * (x * (.5 + .5 * f)) + n * (y * f if y > 0 else y) for x, y in PR], 1); K.surf("dash", Q, out=c - n * .4)
    y_ = unit(np.array([0, 1., 0]) - n * n[1]); K.at(c, np.stack([np.cross(y_, n), y_, n], 1)); e = -s; R = np.roll(IV, -1, 0)
    for v in VV:
        j = [IV[i] + (R[i] - IV[i]) * (v - IV[i, 1]) / (R[i, 1] - IV[i, 1]) for i in range(m) if (IV[i, 1] - v) * (R[i, 1] - v) < 0]; lo, hi = min(p[0] for p in j), max(p[0] for p in j)
        K.sweep("trimd", [(e * (lo + .0004), v, -.0150), (e * (hi - .0004), v, -.0150)], [(-.0095, -.0009), (-.004, -.0019), (.005, -.0016), (.0092, -.0009), (.0100, 0), (.0092, .0007), (.005, .0013), (-.004, .0018), (-.0095, .0009)], (0, 1, .16), cr=50.)
        for u in np.linspace(lo + .012, hi - .010, 6): K.rbox("black", (e * u, v - .0070, -.0360), (.0013, .0150, .014), .0004)      # поперечные заслонки
    K.rbox("silver", (e * -.0070, VV[1] + .0004, -.0062), (.0260, .0072, .0150), .0024, 5); K.rbox("chrome", (e * -.0070, VV[1] - .0004, .0010), (.0250, .0040, .0014), .0006, 4)
    K.at()
