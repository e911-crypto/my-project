"""L200: крайние дефлекторы, щели бокового обдува и надпись подушки безопасности — по снимку cb/interior_img_01. Детали лежат на поверхности
торпедо: рамка строится по контуру точка за точкой, а в листе торпедо под ней настоящее отверстие (плоская рамка тонула в выпуклом листе — IMG_2822)."""
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from mesh_lib import unit
from pk_lib import sdf, ccw
from txt3 import FN
XV, YV = .617, 1.2415; XD, ZD = .613, .6705      # середина дефлектора (x, y) и щели обдува (x, z)

def loop(P, r, na=16, ne=10):      # контур со скруглениями; у двух контуров с одинаковыми na, ne точки соответствуют друг другу
    P = np.asarray(P, float); n = len(P); arcs = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; e, f = unit(a - b), unit(c - b); h = np.arccos(np.clip(e @ f, -1, 1)) / 2; t = r[i] / np.tan(h); m = b + unit(e + f) * r[i] / np.sin(h)
        p, q = b + e * t - m, b + f * t - m; w = np.arctan2(p[0] * q[1] - p[1] * q[0], p @ q); g = w * np.linspace(0, 1, na); arcs.append(m + np.stack([p[0] * np.cos(g) - p[1] * np.sin(g), p[0] * np.sin(g) + p[1] * np.cos(g)], 1))
    o = []
    for i in range(n): a, b = arcs[i], arcs[(i + 1) % n][0]; o += [a, a[-1] + (b - a[-1]) * np.linspace(0, 1, ne + 2)[1:-1, None]]
    return np.concatenate(o)

# контуры: u — от середины машины наружу, v — вверх. Сверху и изнутри кромка тонкая, снаружи и снизу — широкий серп
OV = loop([(-.0600, .0315), (.0610, .0285), (.0545, -.0330), (-.0500, -.0352)], [.0085, .0030, .0400, .0025])
IV = loop([(-.0562, .0282), (.0535, .0252), (.0445, -.0255), (-.0462, -.0298)], [.0060, .0034, .0320, .0018])
OD_ = loop([(-.0490, .0172), (.0040, .0168), (.0520, -.0150), (-.0490, -.0145)], [.0050, .0500, .0020, .0040])
ID_ = loop([(-.0455, .0138), (.0035, .0134), (.0415, -.0112), (-.0455, -.0110)], [.0030, .0450, .0010, .0020])

class Face:      # поверхность листа торпедо: z(x, y) на лице и y(x, z) сверху, ровно между сечениями
    def __init__(s, xs, G, zf, hk):
        s.xs, s.L, s.T = xs, [], []
        for i, x in enumerate(xs):
            Y, Z = G[i, :, 1], G[i, :, 2]; f = (Z < zf(x) + .05) if hk(x) < .5 else (Z < .60) & (Y < 1.115); o = np.argsort(Y[f]); s.L.append((Y[f][o], Z[f][o]))
            m = np.r_[True, np.diff(Z) < 0] & (np.arange(len(Z)) < len(Z) // 2); m = np.cumprod(m).astype(bool); o = np.argsort(Z[m]); s.T.append((Z[m][o], Y[m][o]))
    def _q(s, T, x, w):
        i = int(np.clip(np.searchsorted(s.xs, x) - 1, 0, len(s.xs) - 2)); k = np.clip((x - s.xs[i]) / (s.xs[i + 1] - s.xs[i]), 0, 1); return np.interp(w, *T[i]) * (1 - k) + np.interp(w, *T[i + 1]) * k
    def z(s, x, y): return np.array([s._q(s.L, a, b) for a, b in np.broadcast(np.atleast_1d(x), np.atleast_1d(y))])
    def y(s, x, z): return np.array([s._q(s.T, a, b) for a, b in np.broadcast(np.atleast_1d(x), np.atleast_1d(z))])

mid = lambda O, I, k: O + (I - O) * k
def sheet(K, m, xs, G, N, F):      # лист торпедо с отверстиями под дефлекторы: крайние точки сетки стоят ровно на контуре под рамкой
    G = G.copy(); a, b = G.shape[:2]; ins = np.zeros((a, b), bool); snap = []
    for s in (1, -1):
        for C, c0, top in ((mid(OV, IV, .5), (XV, YV), 0), (mid(OD_, ID_, .5), (XD, ZD), 1)):
            q = np.stack([s * G[..., 0] - c0[0], (G[..., 2] if top else G[..., 1]) - c0[1]], -1); ok = (np.abs(q[..., 0]) < .09) & (np.abs(q[..., 1]) < .06) & ((G[..., 1] > 1.27) if top else (G[..., 2] < .70)); j = np.argwhere(ok)
            h = sdf(q[ok], ccw(C)) > 0; j = j[h]; ins[tuple(j.T)] = True; snap.append((s, C, c0, top, j, q[ok][h]))
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij"); all_ = ins[:-1, :-1] & ins[1:, :-1] & ins[1:, 1:] & ins[:-1, 1:]; i, j = i[~all_], j[~all_]
    for s, C, c0, top, J, q in snap:
        D = np.concatenate([C + (np.roll(C, -1, 0) - C) * t for t in np.arange(0, 1, .125)])
        for (u, v), p in zip(J, q):
            e = D[np.argmin(((D - p) ** 2).sum(1))]; x = s * (c0[0] + e[0]); w = c0[1] + e[1]; G[u, v] = (x, F.y(x, w)[0], w) if top else (x, w, F.z(x, w)[0])
    I = lambda x, y: x * b + y; A, B, C_, D_ = I(i, j), I(i + 1, j), I(i + 1, j + 1), I(i, j + 1); K.put(m, G, N, np.concatenate([np.stack([A, B, C_], 1), np.stack([A, C_, D_], 1)]))

def shell(K, m, P, to):      # поверхность, замкнутая вдоль контура, лицом к точке to
    du = np.roll(P, -1, 0) - np.roll(P, 1, 0); dv = np.gradient(P, axis=1); N = unit(np.cross(du, dv)); N *= np.sign((N * (np.asarray(to, float) - P)).sum()); K.surf(m, P, True, False, N=N)

RIM = [(0, None), (0, .0010), (.05, .0021), (.14, .0029), (.30, .0033), (.55, .0033), (.78, .0027), (.92, .0015), (.985, .0000), (1, -.0016), (1, -.0050), (1, -.0100)]      # доля ширины рамки, высота над листом
def side(K, F, s):      # крайний дефлектор: s = +1 у водителя, −1 у пассажира
    X = lambda q: s * (XV + q[:, 0]); Y = lambda q: YV + q[:, 1]; S = lambda q: F.z(X(q), Y(q)); T = lambda q: np.stack([np.ones(len(q)), q[:, 0], q[:, 1], q[:, 0] ** 2, q[:, 0] * q[:, 1], q[:, 1] ** 2], 1)
    so = S(OV); k = np.linalg.lstsq(T(OV), so, rcond=None)[0]; sm = lambda q: T(q) @ k; d0 = float(np.maximum(sm(OV) - so, 0).max())      # ровная рамка по плавному листу, нигде не ниже настоящего
    n = np.array([s * k[1], k[2], -1.]); n /= np.linalg.norm(n); pt = lambda q, h: np.stack([X(q), Y(q), sm(q) - d0], 1) + n * h
    P = np.stack([np.stack([X(OV), Y(OV), so + .0012], 1) if h is None else pt(mid(OV, IV, t), h) for t, h in RIM], 1); c = pt(np.zeros((1, 2)), 0.)[0]; shell(K, "silver", P, c + n * .5)
    W = np.stack([pt(IV, h) for h in (-.0095, -.020, -.040)], 1); shell(K, "black", W, c - n * .02)
    q = np.concatenate([[[0, 0]], IV]); m = len(IV); K.put("black", pt(q, -.039), np.repeat(n[None], m + 1, 0), [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)])
    y_ = unit(np.array([0, 1., 0]) - n * n[1]); K.at(c, np.stack([np.cross(y_, n), y_, n], 1)); e = -s; vv = np.linspace(-.0215, .0210, 5)
    for v in vv:
        j = [(np.roll(IV, -1, 0)[i] - IV[i]) * (v - IV[i, 1]) / (np.roll(IV, -1, 0)[i, 1] - IV[i, 1]) + IV[i] for i in range(m) if (IV[i, 1] - v) * (np.roll(IV, -1, 0)[i, 1] - v) < 0]; a, b = sorted(p[0] for p in j)
        K.sweep("trimd", [(e * (a + .0006), v, -.0125), (e * (b - .0006), v, -.0125)], [(-.0085, -.0007), (-.004, -.0013), (.006, -.0010), (.0085, 0), (.006, .0010), (-.004, .0013), (-.0085, .0007)], (0, 1, .16), cr=50.)
    for u in np.linspace(-.040, .040, 8): K.rbox("black", (e * u, .0, -.030), (.0012, .046, .012), .0004)      # поперечные заслонки в глубине
    K.rbox("silver", (e * .0065, vv[2], -.0065), (.0150, .0068, .0115), .0022); K.rbox("btn", (e * -.0085, vv[2], -.0068), (.0160, .0062, .0105), .0018)      # движок: блестящая половина и рифлёная
    for u in (-.0135, -.0110, -.0085, -.0060, -.0035): K.rbox("black", (e * u, vv[2], -.0014), (.0009, .0060, .0012), .0004)
    K.at()

def demist(K, F, s):      # щель обдува бокового стекла на верху торпедо
    X = lambda q: s * (XD + q[:, 0]); Z = lambda q: ZD + q[:, 1]; pt = lambda q, h: np.stack([X(q), F.y(X(q), Z(q)) + h, Z(q)], 1)
    P = np.stack([pt(mid(OD_, ID_, t), h) for t, h in [(0, -.0008), (.03, .0003), (.18, .0010), (.5, .0013), (.82, .0008), (.96, -.0004), (1, -.0024), (1, -.0060)]], 1); c = pt(np.zeros((1, 2)), 0.)[0]; shell(K, "dash", P, c + [0, .5, 0])
    shell(K, "black", np.stack([pt(ID_, h) for h in (-.0058, -.014, -.026)], 1), c - [0, .015, 0]); m = len(ID_); K.put("black", pt(np.concatenate([[[-.01, 0]], ID_]), -.025), np.repeat([[0, 1., 0]], m + 1, 0), [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)])
    for w in (-.0055, .0010, .0075):
        R = np.roll(ID_, -1, 0); j = [ID_[i] + (R[i] - ID_[i]) * (w - ID_[i, 1]) / (R[i, 1] - ID_[i, 1]) for i in range(m) if (ID_[i, 1] - w) * (R[i, 1] - w) < 0]; a, b = sorted(p[0] for p in j); L = np.stack([np.linspace(a + .0004, b - .0004, 24), np.full(24, w)], 1)
        K.sweep("trimd", pt(L, -.0052), [(-.0009, -.0045), (.0009, -.0045), (.0009, .0030), (.0004, .0036), (-.0004, .0036), (-.0009, .0030)], (0, 1, 0), cr=40.)

def text(K, F, m, s, xc, yc, h, rel=.00035):      # выпуклая надпись на листе: читается с места водителя (x растёт влево)
    f = ImageFont.truetype(FN["sans"], 300); b = f.getbbox(s); im = Image.new("L", (b[2] + 60, b[3] + 60), 0); ImageDraw.Draw(im).text((30, 30), s, font=f, fill=255); a = np.asarray(im); yy, xx = np.where(a > 128); k = h / (yy.max() - yy.min()); mx, my = (xx.min() + xx.max()) / 2, (yy.min() + yy.max()) / 2
    C, H = cv2.findContours(a, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); H = H[0]; q = lambda c: ccw(np.stack([(c[:, 0, 0] - mx) * k, (my - c[:, 0, 1]) * k], 1).astype(float)); ap = lambda c: cv2.approxPolyDP(c, 1.2, True)
    fm = lambda p, d: np.stack([xc - p[:, 0], yc + p[:, 1], F.z(xc - p[:, 0], yc + p[:, 1]) - rel - np.broadcast_to(d, (len(p),))], 1)
    for i, c in enumerate(C):
        if H[i][3] < 0 and len(c) > 30: K.plate(m, q(ap(c)), .0009, holes=[q(ap(C[j])) for j in range(len(C)) if H[j][3] == i and len(C[j]) > 20], fm=fm, ch=.0001, back=False)
