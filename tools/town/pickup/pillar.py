"""Обшивка стойки лобового стекла пикапов: выпуклый лист с загнутыми кромками, верх заведён под потолок, литой поручень на двух опорах с заглушками винтов,
резиновый уплотнитель проёма двери без разрыва от торпедо до задней стойки. Раньше лист шёл по одинаковой высоте двух кромок: у верхнего угла стекла кромка
уходила к середине крыши и торчала клином, между стойкой и потолком была щель на улицу (замечание заказчика, IMG_2841). Размеры — ОЦЕНКА по снимку салона."""
import numpy as np
from mesh_lib import unit, bend
from pk_in import cr_
st_ = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def sm(P, k=9):      # сглаживание линии без ухода концов
    for _ in range(k): P = np.r_[P[:1], (P[:-2] + 2 * P[1:-1] + P[2:]) / 4, P[-1:]]
    return P
def apillar(K, sg, ws, F, SDl, E, y0, zmin, dep=.064, handle=True, B0=None, w0=.030, bulge=.021, ztop=None, ins=.024):
    """ws — контур стекла; F — контур проёма двери (−z, y); SDl(d) — борт, сдвинутый внутрь на d; E — кромка потолка на стойке от стекла к двери (левый борт);
    y0 — низ (под торпедо); zmin — низ диапазона z двери; возвращает S(s, t) → (точка, нормаль внутрь салона) в осях борта sg"""
    q = ws[ws[:, 0] > .30]; q = q[np.argsort(q[:, 1])]; i1 = int(np.argmin(np.linalg.norm(q - (E[0] + [0, .016, .016]), axis=1))); q = q[:i1 + 1]; q = q[np.r_[True, np.linalg.norm(np.diff(q, axis=0), axis=1) > 1e-4]]
    N = 72; lo = q[0] + (q[0] - q[3]) / max(np.linalg.norm(q[0] - q[3]), 1e-6) * max(0, q[0][1] - y0) * 1.8; Q = sm(cr_(np.r_[[lo], q[::max(1, len(q) // 24)], q[-1:]], N), 6); s = np.linspace(0, 1, N); T = unit(np.gradient(Q, axis=0)); iv = np.array([-1., 0, 0]); iv = unit(iv - T * (T @ iv)[:, None])
    w = (w0 + (.012 - w0) * st_(.30, 1.0, s))[:, None]; a = Q + iv * w + np.array([0, -.012, -.022]) * (1 - st_(.35, 1, s))[:, None]; a = sm(a + (E[0] - a[-1]) * st_(.45, 1, s)[:, None], 6)
    f = np.asarray(F, float); f = f[(-f[:, 0] > zmin) & (f[:, 1] > y0 - .05)]; f = f[np.argsort(-f[:, 0])][::-1]; z = np.linspace(-f[0, 0], E[-1][2], N) if ztop is None else np.linspace(ztop, E[-1][2], N); o = np.argsort(-f[:, 0]); yf = np.interp(z, -f[o, 0], f[o, 1]); yf = np.convolve(np.pad(yf, 5, "edge"), np.ones(11) / 11, "valid")
    g = np.stack([-z, yf], 1); tg = unit(np.gradient(g, axis=0)); nn = np.stack([tg[:, 1], -tg[:, 0]], 1); nn = nn * np.sign((nn * (np.array([[.10, 1.0]]) - g)).sum(1, keepdims=True)); d = dep + (.036 - dep) * st_(.70, 1, s); b_ = g - nn * -ins * 1.; b = np.array([SDl(d[i])(b_[i:i + 1, 0], b_[i:i + 1, 1])[0] for i in range(N)]); b = b + (E[-1] - b[-1]) * st_(.80, 1, s)[:, None]; b = sm(b, 4)
    nt = 34; t = np.linspace(0, 1, nt); L = a[:, None] + (b - a)[:, None] * t[None, :, None]; ax = unit(np.gradient((a + b) / 2, axis=0)); nv = np.cross(ax, unit(b - a)); nv = unit(nv); nv = nv * np.sign((nv * (np.array([0, 1.35, 0.]) - (a + b) / 2)).sum(1, keepdims=True))
    pr = (1 - np.abs(2 * t - 1) ** 2.8) ** .75; P = L + nv[:, None] * (bulge * pr[None] * (1 - .62 * st_(.72, 1, s))[:, None])[..., None]
    Et = cr_(np.asarray(E), nt); wE = st_(.86, 1., s)[:, None, None]; dl = Et - P[-1]; P = P + dl[None] * wE - 0 * nv[:, None]
    out = np.array([sg * 3., 1.6, 2.]); fl = np.array([sg, 1, 1.]); ctr = np.array([0, 1.35, 0.])
    tk = unit(np.gradient(Et, axis=0)); ad = unit((P[-1] - P[-4]).mean(0)); no = nv[-1]; X = [P[-1] + ad * v - no * (.0035 + .10 * v) for v in np.linspace(.003, .034, 6)]; Pq = np.concatenate([P[:-1], (P[-1] - no * .0030)[None], X])      # верх уходит под потолок
    K.surf("pillar", Pq * fl, out=out)
    r1 = np.stack([a + (Q - a) * v + np.array([0, 0, -.004]) * v for v in np.linspace(0, 1, 5)], 1); K.surf("trimd", r1[:-3] * fl, out=ctr * 0 + np.array([sg * .3, 1.1, 1.6]))      # отгиб к стеклу
    K.tube("pillar", a * fl, .0016, 10)
    # уплотнитель: круглая губка и юбка по кромке проёма, дальше вдоль потолка
    sl = b - nv * .002; sl = np.r_[sl[:-4], (B0 * fl)[2:] + [-.003, .001, 0]] if B0 is not None else sl; sl = cr_(sl[np.r_[True, np.linalg.norm(np.diff(sl, axis=0), axis=1) > 2e-3]], 260); sl = sm(sl, 14); K.tube("rubber", sl * fl, .0078, 14); K.tube("rubber", (sl + np.r_[np.repeat(nv[-1:], len(sl), 0)] * .0062 + [-.0015, 0, 0]) * fl, .0030, 8)
    K.tube("headl", (Et - no * .0004) * fl, .0030, 10)      # валик на кромке потолка
    def S(si, ti):
        i = np.clip(si * (N - 1), 0, N - 1.001); j = np.clip(ti * (nt - 1), 0, nt - 1.001); i0, j0 = int(i), int(j); u, v = i - i0, j - j0; p = (P[i0, j0] * (1 - u) + P[i0 + 1, j0] * u) * (1 - v) + (P[i0, j0 + 1] * (1 - u) + P[i0 + 1, j0 + 1] * u) * v
        n = unit(np.cross(P[min(i0 + 2, N - 1), j0] - P[max(i0 - 1, 0), j0], P[i0, min(j0 + 2, nt - 1)] - P[i0, max(j0 - 1, 0)])); n = n * np.sign(n @ (ctr - p)); return p * fl, n * fl
    if handle: grab(K, S, .44, .80, .50)
    return S
def grab(K, S, s0, s1, tt, h=.040):      # литой поручень: толстые опоры на обшивке, рукоять с пальцевой выемкой, заглушки винтов
    c0, n0 = S(s0, tt); c1, n1 = S(s1, tt); n = unit(n0 + n1); ax = unit(c1 - c0); L = np.linalg.norm(c1 - c0); m = 84; u = np.linspace(0, 1, m); e = np.minimum(u, 1 - u) * L
    hh = h * (1 - np.clip(1 - e / .060, 0, 1) ** 2.4) - .006 * np.clip(1 - e / .012, 0, 1); C = c0 + ax * (u * L)[:, None]; base = np.array([S(s0 + (s1 - s0) * v, tt)[0] for v in u]); C = C + n * ((base - C) @ n)[:, None] * (1 - st_(.035, .075, e))[:, None] + n * hh[:, None]
    T = unit(np.gradient(C, axis=0)); W = unit(np.cross(n, ax)); wd = .0145 + .0085 * (1 - st_(0, .055, e)); th = .0098 + .0062 * (1 - st_(0, .050, e)); ph = np.linspace(0, 2 * np.pi, 34, endpoint=False); cs, sn = np.cos(ph), np.sin(ph); sq = lambda v: np.sign(v) * np.abs(v) ** .72
    R = np.array([C[i] + W * (wd[i] * sq(cs))[:, None] + np.cross(T[i], W) * (th[i] * sq(sn))[:, None] for i in range(m)]); K.surf("pillar", R, False, True, out=C[:, None])
    for i, k in ((0, 1), (m - 1, -1)): K.surf("pillar", np.stack([R[i], np.repeat(C[i][None], len(ph), 0)]), False, True, out=C[i] + ax * k * .02)
    for si, k in ((s0, 1), (s1, -1)):      # площадка под опорой и заглушка винта на ней
        p, q = S(si, tt); K.rbox("pillar", p + q * .0006 + ax * k * .004, (.036, .044, .0040), .0018, 5, np.stack([W, unit(np.cross(q, W)), q], 1), None, None, .012)
        i = int(np.argmin(np.abs(u * L - (.022 if k > 0 else L - .022)))); o = np.cross(T[i], W); o = o * np.sign(o @ n); K.rbox("pillar", C[i] + o * (th[i] + .0002), (.0150, .0225, .0013), .0006, 4, np.stack([W, T[i], np.cross(W, T[i])], 1), None, None, .0045); K.rbox("btn", C[i] + o * (th[i] + .0009) - T[i] * k * .0105, (.0060, .0011, .0006), .0002, 1, np.stack([W, T[i], np.cross(W, T[i])], 1))
def tweeter(K, S, s=.115, t=.62):
    c, n = S(s, t); K.lathe("trimd", [(.0225, .0035), (.0245, .0080), (.0290, .0085), (.0325, .0055), (.0345, -.010)], c, n, 60); K.lathe("perf", [(0, .0075), (.012, .0070), (.0225, .0035)], c, n, 64, cr=60.)
    [K.lathe("trimd", [(r - .0009, .0067), (r, .0081), (r + .0009, .0067)], c, n, 44) for r in np.arange(.004, .021, .0042)]
