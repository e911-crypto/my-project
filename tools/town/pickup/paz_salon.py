"""Салон ПАЗ-32053 по фото: сиденья из кожзама на трубчатых ножках, пол с пятачками и алюминиевыми полосами, ступени из рифлёного листа, стёганый капот двигателя, торпедо, перегородка водителя со шторкой, поручни,
багажные полки, отопители, люки, шторки окон, руль. Размеры — с модели кузова (probe_in.py) и по фото (docs/measure/paz32053.md). python3 paz_salon.py <salon.glb>"""
import sys, numpy as np
from mesh_lib import *
k = Kit(); FL = .796
def seat(W, legs=(.0, .0), ins=.0):      # начало — пол под плоскостью спинки, вперёд +z
    n = max(4, int(round((W - .06) / .088))); w = W - .055; xs = np.linspace(-w / 2, w / 2, n + 1)[1:-1]
    def ribs(ax, amp):
        def f(P, N):
            d = np.min(np.abs(P[..., 0][..., None] - xs), -1); face = np.clip(np.abs(N[..., ax]) * 1.6 - .5, 0, 1); q = np.exp(-(d / .0045) ** 2); return face * (-amp * q + .0035 * (1 - np.exp(-(d / .022) ** 2)))
        return f
    X = lambda V: V
    def grid(z, r, ax, amp, c, R):      # подушка с продольными швами: сетка гуще у швов
        z = np.asarray(z, float) / 2; q = np.linspace(0, 1, 6)[:-1]; e = r * (1 - np.cos(q * np.pi / 2)); base = np.linspace(-z[0] + r, z[0] - r, 3); X_ = [base] + [xs + o for o in (-.022, -.013, -.0075, -.004, 0, .004, .0075, .013, .022)]; X_ = np.unique(np.concatenate(X_ + [-z[0] + e, z[0] - e]).round(5)); X_ = X_[(X_ >= -z[0]) & (X_ <= z[0])]; A = [None] * 3; A[0] = X_
        for i in (1, 2): m = np.linspace(-z[i] + r, z[i] - r, max(2, int((z[i] - r) * 2 / .035) + 1)); A[i] = np.concatenate([-z[i] + e, m, (z[i] - e)[::-1]])
        D = ribs(ax, amp)
        for i in range(3):
            a, b = (i + 1) % 3, (i + 2) % 3; U, V = np.meshgrid(A[a], A[b], indexing="ij")
            for g in (-1, 1):
                P = np.zeros(U.shape + (3,)); P[..., a], P[..., b], P[..., i] = U, V, g * z[i]; Q = np.clip(P, -z + r, z - r); N = unit(P - Q); S = Q + N * r; bow = np.zeros(U.shape)
                if ax == 1: bow = .008 * (1 - (S[..., 2] / z[2]) ** 2) * np.clip(N[..., 1], 0, 1)      # подушка чуть выпуклая
                S = S + N * (D(S, N) + bow)[..., None]; k.surf("seat", S @ R.T + c, out=c)
    Rc, Rb = rot((1, 0, 0), -3.5), rot((1, 0, 0), -7.5); cc, cb = np.array([0, .378, .232]), np.array([0, .690, -.036])
    grid((w, .098, .455), .026, 1, .0050, cc, Rc); grid((w, .430, .056), .022, 2, .0040, cb, Rb)
    for z, r, c, R, up in (((w, .098, .455), .026, cc, Rc, 0.), ((w, .430, .056), .022, cb, Rb, 0.)):      # кант по шву
        if z[2] > z[1]: L = [(x, .030, y) for x, y in rrect(z[0] - .004, z[2] - .004, .024)]
        else: L = [(x, y, .012) for x, y in rrect(z[0] - .004, z[1] - .004, .020)]
        k.tube("seat", np.array(L) @ R.T + c, .0034, 6, True)
    k.plate("black", rrect(w - .05, .40, .02), .012, cc + Rc @ [0, -.047, 0], (1, 0, 0), Rc @ np.array([0, 0, 1.]))      # фанера сиденья
    h, ya, yb = W / 2 - .0125, legs[0] + .0125, legs[1] + .0125; hl = h - ins
    P = [(-h, .955, -.072), (h, .955, -.072), (h, .44, -.012), (hl, yb, .040), (hl, yb, .400), (hl, .325, .425), (-hl, .325, .425), (-hl, ya, .400), (-hl, ya, .040), (-h, .44, -.012)]; k.tube("tubes", bend_loop(P, [.055, .055, .10, .045, .045, .045, .045, .045, .045, .10], 7), .0125, 16, True)
    for z in (.10, .32): k.tube("tubes", [(-h, .322 - (z - .1) * .02, z), (h, .322 - (z - .1) * .02, z)], .011, 12)
    for x, yl in ((-hl, legs[0]), (hl, legs[1])):
        k.tube("tubes", [(x, .322, .425), (x, .322, -.004)], .011, 12)
        for z in (.095, .345): k.plate("black", rrect(.050, .074, .012), .0045, (x, yl + .0045, z), (1, 0, 0), (0, 0, -1)); [k.bolt((x + d, yl + .0045, z), (0, 1, 0), .0052, "steel", True) for d in (-.0185, .0185)]
        for y in (.56, .80): p = np.array([np.sign(x) * h * .985, y, -.012 - (y - .44) * .117]); k.rbox("tubes", p, (.020, .034, .012), .004); k.bolt(p + [0, 0, .006], (0, 0, 1), .0042, "bright")
    k.rbox("black", (0, .957, -.0725), (W - .20, .044, .038), .0185, 6)      # накладка поручня
    for x in (-1, 1): k.lathe("black", [(0, 0), (.0185, 0), (.0170, .010), (.0135, .014), (0, .014)], (x * (W / 2 - .102), .955, -.072), (x, 0, 0), 18)
k.node("seat2"); seat(.86); k.node("seat1"); seat(.42); k.node("seat_wl"); seat(.86, (.125, .202), .178); k.node("seat_wr"); seat(.86, (.202, .125), .178)
# ------------------------------------------------------------ кресло водителя (начало — пол, вперёд +z)
k.node("seat_d")
def cush(c, z, r, R, amp, seams, ax):      # толстая подушка с поперечными валиками и боковой поддержкой
    z = np.asarray(z, float); o = 2 if ax == 1 else 1
    def f(P, N):
        d = np.min(np.abs(P[..., o][..., None] - np.array(seams)), -1); g = np.clip(N[..., ax] * 1.6 - .5, 0, 1); s = np.clip((np.abs(P[..., 0]) - z[0] * .29) / (z[0] * .10), 0, 1); s = s * s * (3 - 2 * s); return g * ((1 - s) * (-amp * np.exp(-(d / .006) ** 2) + .004 * (1 - np.exp(-(d / .03) ** 2))) + s * .022 - .007 * np.exp(-((np.abs(P[..., 0]) - z[0] * .30) / .006) ** 2))
    k.rbox("seat", c, z, r, 6, R, None, f, .0065)
cush(np.array([0, .400, .02]), (.480, .125, .490), .045, rot((1, 0, 0), -6), .006, [-.10, 0, .10], 1); cush(np.array([0, .725, -.262]), (.460, .580, .115), .045, rot((1, 0, 0), -11), .006, [-.18, -.09, 0, .09, .18], 2)
k.rbox("seat", (0, 1.098, -.345), (.265, .165, .085), .038, 6, rot((1, 0, 0), -11), None, None, .02)
for x in (-.06, .06): k.tube("bright", [(x, .97, -.318), (x, 1.06, -.336)], .0060, 12)
k.rbox("black", (0, .322, .01), (.44, .035, .45), .012); k.plate("black", rrect(.40, .52, .03), .006, (0, .72, -.330), (-1, 0, 0), rot((1, 0, 0), -11) @ np.array([0, 1., 0]))
for i in range(6): L = np.array([(x, .075 + i * .040, z) for x, z in dens(rrect(.345, .345, .06), .02)]); k.tube("rubber", L, .020, 10, True)
k.rbox("black", (0, .030, 0), (.42, .040, .44), .010)
for x in (-.150, .150): k.sweep("steel", [(x, .008, -.27), (x, .008, .29)], [(-.020, 0), (.020, 0), (.020, .016), (.014, .016), (.014, .006), (-.014, .006), (-.014, .016), (-.020, .016)], (0, 1, 0)); [k.bolt((x, .007, z), (0, 1, 0), .0055, "steel", True) for z in (-.25, .27)]
k.tube("steel", bend([(-.215, .335, -.10), (-.275, .335, -.10), (-.275, .375, .06)], .03), .0055, 10); k.lathe("black", [(0, 0), (.009, 0), (.0135, .012), (.012, .032), (0, .040)], (-.275, .370, .045), (0, .3, 1), 16)
k.rbox("black", (.262, .43, -.20), (.030, .085, .055), .010); k.rbox("red", (.262, .476, -.196), (.022, .014, .032), .004)      # замок ремня
k.tube("strap", bend([(-.255, .33, -.22), (-.240, .47, -.17), (-.10, .478, .02), (.10, .478, .02), (.245, .46, -.17)], .07), .0060, 8)
# ------------------------------------------------------------ руль: обод с выемками под пальцы, две широкие спицы, накладка со знаком; ось — z, лицо к +z
k.node("steer"); R = .235; w = np.linspace(0, 2 * np.pi, 241)[:-1]; C = np.stack([R * np.cos(w), R * np.sin(w), 0 * w], 1); t = np.stack([-np.sin(w), np.cos(w), 0 * w], 1); q = np.linspace(0, 2 * np.pi, 20, endpoint=False); e = np.stack([np.cos(w), np.sin(w), 0 * w], 1)
rr = .0145 - .0016 * np.maximum(0, np.cos(w * 36)) [:, None] * np.clip(-np.cos(q - .4) + .2, 0, 1)[None] + 0 * q[None]; k.surf("grip", C[:, None] + rr[..., None] * (e[:, None] * np.cos(q)[None, :, None] + np.array([0, 0, 1.]) * np.sin(q)[None, :, None]), True, True, sgn=-1)
for g in (-1, 1):      # спица: от ступицы к ободу, раздваивается наружу
    U = np.linspace(0, 1, 26); wd = pchip([0, .3, .7, .92, 1], [.066, .050, .040, .050, .070], U); th = pchip([0, .6, 1], [.015, .011, .0085], U); r0 = .060 + (R - .004 - .060) * U; dz = -.050 * (1 - U) ** 1.6; dy = -.030 * U ** 1.4 + .012; P = np.zeros((26, 24, 3))
    for i in range(26): a = q24 = np.linspace(0, 2 * np.pi, 24, endpoint=False); s_ = lambda v, p: np.sign(v) * np.abs(v) ** p; P[i] = np.stack([np.full(24, g * r0[i]), dy[i] + wd[i] * s_(np.cos(a), .55), dz[i] + th[i] * s_(np.sin(a), .75)], 1)
    k.surf("grip", P, False, True, out=P.mean(1, keepdims=True))
H = []
for i, (s_, z) in enumerate(((.92, -.075), (1., -.062), (1., -.034), (.97, -.024), (.90, -.018), (.80, -.0155), (.0, -.0135))):
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False); f = lambda v: np.sign(v) * np.abs(v) ** .62; H.append(np.stack([.088 * s_ * f(np.cos(a)) * (1 - .06 * np.sin(a)), .092 * s_ * f(np.sin(a)) + .002, np.full(72, z)], 1))
k.surf("grip", np.array(H), False, True, sgn=1, out=np.array([0, 0, -.05])); k.tube("grip", [(.043 * np.cos(a), .043 * np.sin(a) + .002, -.0135) for a in np.linspace(0, 2 * np.pi, 48, endpoint=False)], .0034, 10, True)
k.plate("grip", dens([(0, -.024), (.024, 0), (.009, .014), (.009, .030), (0, .025), (-.024, 0)], .01), .007, (0, .002, -.0066), ch=.0018)
k.lathe("grip", [(0, 0), (.052, 0), (.060, -.03), (.060, -.10), (.046, -.115), (0, -.115)][::-1], (0, 0, -.070), (0, 0, 1), 32)
def flat(m, poly, y): poly = np.asarray(poly, float); f = delaunay_2d_cdt([Vector(q) for q in poly], [(i, (i + 1) % len(poly)) for i in range(len(poly))], [], 1, 1e-7); v = np.array([tuple(q) for q in f[0]]); k.put(m, np.c_[v[:, 0], np.full(len(v), y), v[:, 1]], np.tile([0, 1., 0], (len(v), 1)), [q for q in f[2] if len(q) == 3])
# ------------------------------------------------------------ неподвижное
k.node("trim")
# капот двигателя: стёганый чехол
x0, x1, y1, z0, z1 = -1.105, .345, 1.545, 1.768, 2.735; sz = np.array([x1 - x0, y1 - FL + .10, z1 - z0]); c = np.array([(x0 + x1) / 2, y1 - sz[1] / 2, (z0 + z1) / 2]); PT = .165
RG = np.random.default_rng(3205); FO = []      # складки чехла: (начало, направление, длина, высота, полуширина, изгиб) на верхе и на боку
for i in range(26):
    e = i % 3; L_ = sz[0], sz[2]
    p_ = (RG.uniform(.05, L_[0] - .05), RG.choice([.02, L_[1] - .02])) if e else (RG.choice([.02, L_[0] - .02]), RG.uniform(.1, L_[1] - .1)); q_ = (L_[0] * RG.uniform(.25, .75), L_[1] * RG.uniform(.3, .7)); an = np.arctan2(q_[1] - p_[1], q_[0] - p_[0]) + RG.uniform(-.5, .5)
    FO.append((*p_, an, RG.uniform(.22, .62), RG.uniform(.005, .0125), RG.uniform(.009, .020), RG.uniform(-.35, .35)))
def folds(u, v):
    o = np.zeros(np.shape(u))
    for x, y, an, L, h, w, bd in FO:
        s_ = (u - x) * np.cos(an) + (v - y) * np.sin(an); t = -(u - x) * np.sin(an) + (v - y) * np.cos(an) - bd * s_ * (s_ / L); r = np.clip(s_ / L, 0, 1); env = np.where((s_ > -.03) & (s_ < L), np.sin(np.pi * np.clip((s_ + .03) / (L + .03), 0, 1)) ** .7, 0); ww = w * (.7 + .8 * r)
        o += h * env * (np.exp(-np.abs(t / ww) ** 1.7) - .45 * np.exp(-((t - 2.1 * ww) / (1.3 * ww)) ** 2))      # гребень и ложбина рядом с ним
    return o
def quilt(P, N):      # простёжка шагом PT и складки: гладкий чехол выглядел обитым кожей (кадр 170)
    Q = P + sz / 2; A = np.abs(N); i = A.argmax(-1); u = np.where(i == 0, Q[..., 2], Q[..., 0]); v = np.where(i == 1, Q[..., 2], Q[..., 1]); d = np.minimum(np.abs((u / PT + .5) % 1 - .5), np.abs((v / PT + .5) % 1 - .5)) * PT; edge = np.clip((A.max(-1) - .80) / .19, 0, 1); sd = np.where(i == 1, 1., .55)
    return edge * (.0034 * (1 - np.exp(-(d / .016) ** 2)) - .0012 * np.exp(-(d / .004) ** 2) + sd * folds(u + .3 * (i != 1), v))
k.rbox("quilt", c, sz, .110, 14, None, None, quilt, .0060)
k.tube("quilt", bend([(x1 + .002, FL + .01, z0 + .082), (x1 + .004, y1 + .004, z0 + .012), (x0, y1 + .004, z0 + .012)], .118, 14) if False else [q for q in bend([(x1 - .004, FL + .01, z0 - .003), (x1 - .004, y1 - .004, z0 - .003), (x0, y1 - .004, z0 - .003)], .110, 14)], .0050, 8)      # кант чехла
k.sweep("strip", [(x0, FL, z0 - .002), (x1 + .012, FL, z0 - .002), (x1 + .012, FL, z1 - .2)], [(0, 0), (.022, 0), (.022, .003), (.003, .003), (.003, .030), (0, .030)], (0, 1, 0))
# пол салона с вырезом под ступени
fl = np.array([(-1.115, -3.835), (1.105, -3.835), (1.110, -2.258), (.474, -2.258), (.474, -1.342), (1.110, -1.342), (1.110, 1.275), (.604, 1.275), (.604, 2.320), (1.150, 2.320), (1.150, 2.55), (1.02, 2.90), (.85, 2.955), (-.85, 2.955), (-1.02, 2.90), (-1.150, 2.55), (-1.150, 2.248), (-.704, 2.248), (-.704, 1.346), (-1.135, 1.346),
               (-1.135, .9755), (-.638, .9755), (-.6155, .955), (-.6155, .160), (-.638, .1395), (-1.135, .1395), (-1.115, -1.342), (-.474, -1.342), (-.474, -2.258), (-1.115, -2.258)])      # вырезы под колёсные ниши (paz_body.py well); flat("lino", fl, FL)
# пол: алюминиевые полосы с рёбрами и винтами вдоль прохода, резиновые маты
prof = [(-.0230, 0), (.0230, 0), (.0215, .0022), (.0170, .0030), (.0145, .0018), (.0100, .0018), (.0070, .0034), (-.0070, .0034), (-.0100, .0018), (-.0145, .0018), (-.0170, .0030), (-.0215, .0022)]
def strip(a, b, step=.24):
    a, b = np.array(a, float), np.array(b, float); k.sweep("strip", [a, b], prof, (0, 1, 0)); L = np.linalg.norm(b - a); n = max(2, int(L / step)); [k.bolt(a + (b - a) * (i + .5) / n + [0, .0030, 0], (0, 1, 0), .0042, "steel", False, False) for i in range(n)]
for xa_, xb_, za_ in ((-.375, .285, .62), (-.895, -.425, 1.085)):      # люки над двигателем и коробкой передач
    strip((xa_, FL, za_), (xa_, FL, 1.742)); strip((xb_, FL, za_), (xb_, FL, 1.742)); strip((xa_ + .025, FL, za_ + .022), (xb_ - .025, FL, za_ + .022), .15); strip((xa_ + .025, FL, 1.720), (xb_ - .025, FL, 1.720), .15)
strip((-.42, FL, -3.150), (.42, FL, -3.150), .15)
# колодец двери: две ступени из рифлёного листа с алюминиевой кромкой, коврики с пятачками
xw, xa, zb, zf = -1.120, -.615, .140, .975; ys, ym = .488, .642
edge = bend([(xw, FL, zf), (xa - .02, FL, zf), (xa, FL, zf - .10), (xa, FL, zb + .02), (xa - .02, FL, zb), (xw, FL, zb)], [.10, .05, .05, .03], 8); k.sweep("strip", edge, prof, (0, 1, 0)); [k.bolt(edge[i] + [0, .003, 0], (0, 1, 0), .0042, "steel", False, False) for i in range(1, len(edge) - 1, 4)]
def wall(L, y0, y1, m="cheq"): L = np.array(L, float); P = np.stack([np.c_[L[:, 0], np.full(len(L), y0), L[:, 1]], np.c_[L[:, 0], np.full(len(L), y1), L[:, 1]]], 1); t = unit(np.gradient(P[:, 0], axis=0)); N = np.stack([-t[:, 2], 0 * t[:, 0], t[:, 0]], 1); N = N * np.sign((N * (np.array([-.95, 0, .55]) - P[:, 0])).sum(1, keepdims=True)); k.surf(m, P, N=np.repeat(N[:, None], 2, 1))
E = np.c_[edge[:, 0], edge[:, 2]]; wall(E, ys - .02, FL)
mid = bend([(-.880, 0, zf - .01), (-.860, 0, .70), (-.885, 0, .45), (-.850, 0, zb + .01)], .25, 8); M2 = np.c_[mid[:, 0], mid[:, 2]]; wall(M2, ys, ym); k.sweep("strip", mid + [0, ym, 0], prof, (0, 1, 0)); [k.bolt(mid[i] + [0, ym + .003, 0], (0, 1, 0), .0042, "steel", False, False) for i in range(1, len(mid) - 1, 4)]
k.plate("lino", np.concatenate([M2, [(xa + .002, zb), (xa + .002, zf)]])[:, [0, 1]], .004, (0, ym, 0), (1, 0, 0), (0, 0, 1), back=False) if False else None
flat("lino", np.concatenate([M2, [(xa + .01, zb), (xa + .01, zf)]]), ym); flat("lino", [(xw, zb), (-.80, zb), (-.80, zf), (xw, zf)], ys); strip((xw + .035, ys, zb + .01), (xw + .035, ys, zf - .01), .12)
flat("lino", [(-1.13, 1.0), (-1.13, 1.0), ][:1] + [(-1.13, 1.76), (.0, 1.76), (0, 1.0)], FL + .0006) if False else None
# торпедо: лицо с приборами под рулём, верх с мягким козырьком до стекла, полка до капота
O, U, V = np.array([.735, 1.425, 2.553]), np.array([-1., 0, 0]), unit(np.array([0, .270, .112])); n = np.cross(U, V)      # u — вправо от водителя, v — вверх по лицу; нормаль к водителю
xl = np.array([-.375, -.345, -.28, -.18, -.05, .10, .25, .33, .378]); tp = np.array([.035, .085, .118, .137, .146, .148, .146, .143, .140]); us = np.linspace(-.375, .378, 60); top = pchip(xl, tp, us)
poly = np.concatenate([np.stack([us, top], 1), [(.378, -.150), (-.330, -.150), (-.375, -.105)]]); hs = [np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1) for cx, cy, r in ((-.292, -.012, .0415), (-.150, .010, .0740), (.030, .010, .0740)) for a in [np.linspace(0, 2 * np.pi, 48, endpoint=False)]]; k.plate("dash", poly, .012, O, U, V, hs, .004)
for cx, cy, r in ((-.292, -.012, .0415), (-.150, .010, .0740), (.030, .010, .0740)):
    p = O + U * cx + V * cy; k.lathe("black", [(r - .003, -.004), (r + .0065, -.004), (r + .0075, .002), (r + .0045, .0065), (r + .0005, .0070), (r - .0040, .0020), (r - .0055, -.012)], p, n, 64, 50.); k.lathe("lensglass", [(0, .0014), (r - .004, .0010)], p, n, 48); k.lathe("black", [(0, -.0125), (r + .002, -.0125)], p, n, 40)
wind = lambda x: 2.952 - .022 * (x / 1.19) ** 2 - .36 * (1 - np.sqrt(np.clip(1 - np.clip((abs(x) - .915) / .275, 0, .999) ** 2, 0, 1))) - .030
S_, r_ = [], .016
for u_, t_ in zip(us, top):      # верх: валик по кромке лица, затем к стеклу
    p = O + U * u_ + V * t_; x = p[0]; zE = max(wind(x), p[2] + .03); yE = 1.558; a = np.linspace(0, 1, 9); L = [p - n * .002 + V * -.004, p + n * .010 + V * .001, p + n * .013 + V * .010, p + n * .008 + V * .019, p - n * .004 + V * .023]; q0 = L[-1]; e_ = np.array([x, yE, zE]); L += [q0 + (e_ - q0) * s + np.array([0, .010 * np.sin(np.pi * s), 0]) for s in a[1:]]; S_.append(L)
k.surf("dash", np.array(S_), out=np.array([.735, 1.2, 2.75]))
flat_ = np.array([(.35, wind(.35)), (.35, 2.62), (1.09, 2.62), (1.09, wind(1.09))])
k.plate("dash", [(-.375, -.105), (-.330, -.150), (.378, -.150), (.378, -.50), (-.375, -.50)], .006, O - n * .045, U, V)      # щит под приборами
k.rbox("dash", O + U * .0 + V * -.158 - n * .012, (.70, .030, .070), .012, 5, np.stack([U, V, n], 1))
sx = np.linspace(-1.10, .3565, 60); zs = 2.712; lip = [(1.532, zs + .014), (1.5312, zs + .0085), (1.5285, zs + .0040), (1.5240, zs + .0010), (1.5185, zs), (1.30, zs)]      # полка под стеклом за капотом двигателя; передняя кромка скруглена и уходит вниз за чехол: лист шёл сквозь чехол до z 2,60 и висел клином у щитка (замечание заказчика, IMG_2837)
k.surf("dash", np.array([[(x, 1.532, z) for z in np.linspace(zs + .014, wind(x), 7)] for x in sx]), out=np.array([-.4, 1.2, 2.85])); k.surf("dash", np.array([[(x, y, z) for y, z in lip] for x in sx]), out=np.array([-.4, 1.2, 2.95]))
a_ = [O + U * .378 + V * v_ - n * .003 for v_ in (-.50, -.150, .137)]; sp_ = np.array([(2.93, a_[0][1]), (2.93, 1.556), (a_[2][2], a_[2][1]), (a_[1][2], a_[1][1]), (a_[1][2] + .030, a_[1][1] - .02), (a_[0][2] + .045, a_[0][1])])
k.plate("dash", sp_, .005, (.3560, 0, 0), (0, 0, 1), (0, 1, 0)); k.plate("dash", (sp_ * [-1, 1])[::-1], .005, (.3570, 0, 0), (0, 0, -1), (0, 1, 0))      # боковая стенка щитка с двух сторон: лист был виден только изнутри, и сквозь него просвечивал чехол (IMG_2838)
# отопитель и перегородка водителя: белая формованная панель с закруглённым краем, вытяжки рёбер, решётка
zp = 1.752; Lp = bend([(1.092, 0, zp), (.440, 0, zp), (.372, 0, zp + .120), (.372, 0, zp + .300)], [.10, .05], 10); hY = np.array([FL + .002, FL + .02, 1.02, 1.05, 1.30, 1.33, 1.415, 1.424, 1.428]); dY = np.array([0, 0, 0, .008, .008, 0, 0, .004, .012]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Lp, axis=0), axis=1))]); si = np.unique(np.concatenate([np.linspace(0, s[-1], 70), s])); L2 = np.stack([np.interp(si, s, Lp[:, i]) for i in (0, 2)], 1); tn = unit(np.gradient(L2, axis=0)); nn = np.stack([tn[:, 1], -tn[:, 0]], 1); nn = nn * np.sign(-(nn[0, 1]) or 1)
nn = np.where((nn[:1] * [0, -1]).sum() > 0, nn, -nn); G = []
for i, q_ in enumerate(L2):
    m = np.clip(min(si[i] - .06, si[-1] - .30 - si[i]) / .02, 0, 1); G.append([(q_[0] + nn[i, 0] * d * m, y, q_[1] + nn[i, 1] * d * m) for y, d in zip(np.interp(np.linspace(0, 8, 33), range(9), hY), np.interp(np.linspace(0, 8, 33), range(9), dY))])
k.surf("grp", np.array(G), out=np.array([.75, 1.1, 2.1])); G2 = np.array(G); G2[..., 0] += .012 * 1; G2[..., 2] += .012; k.surf("grp", G2, sgn=1, out=np.array([.75, 1.1, 1.0])); k.tube("rubber", [g[-1] for g in G2 - [.006, 0, .006]], .009, 10)
hz = zp - .072
k.rbox("black", (.860, FL + .155, hz + .035), (.340, .250, .075), .010)
for i in range(13): k.rbox("black", (.715 + i * .0242, FL + .155, hz - .0045), (.0095, .200, .012), .003, 3, rot((0, 1, 0), 32))
k.plate("black", rrect(.340, .250, .012), .006, (.860, FL + .155, hz - .010), (-1, 0, 0), (0, 1, 0), [rrect(.300, .206, .006)])
# поручни перегородки и шторка на верхнем
Yt, Yb = 2.300, 1.462; px, pz = .372, zp - .012
def rail(P, r=.0160, R_=.06): k.tube("rail", bend(P, R_, 8), r, 18)
def flange(p, n_, m="black"): p, n_ = np.asarray(p, float), unit(n_); k.lathe(m, [(0, 0), (.034, 0), (.034, .005), (.0225, .012), (.0205, .030), (0, .030)], p, n_, 24); u_ = unit(np.cross(n_, [0, 0, 1] if abs(n_[2]) < .9 else [1, 0, 0])); v_ = np.cross(n_, u_); [k.bolt(p + (u_ * np.cos(a) + v_ * np.sin(a)) * .027 + n_ * .0065, n_, .0034, "bright", False, False) for a in (.5, 2.6, 4.7)]
def tee(p, a, b):      # чёрная пластмассовая муфта на стыке труб
    p, a, b = np.asarray(p, float), unit(a), unit(b); k.lathe("black", [(0, -.034), (.0195, -.034), (.0225, -.030), (.0225, .030), (.0195, .034), (0, .034)], p, a, 22); k.lathe("black", [(0, 0), (.0222, 0), (.0222, .050), (.0195, .055), (0, .055)], p, b, 22); k.bolt(p + b * .034 + np.cross(a, b) * .0215, np.cross(a, b), .0036, "bright", False, False)
rail([(px, FL, pz), (px, 2.868, pz)]); flange((px, FL, pz), (0, 1, 0)); flange((px, 2.880, pz), (0, -1, 0))
for y in (Yb, Yt): rail([(px, y, pz), (1.075 if y < 2 else 1.066, y, pz)]); tee((px, y, pz), (0, 1, 0), (1, 0, 0)); flange((1.094 if y < 2 else 1.088, y, pz), (-1, 0, 0))
rng = np.random.default_rng(3)
def curtain(a, b, y0, y1, folds, amp, m="curt", top=.35, seed=0, nrmd=None):      # ткань: складки сходятся к кольцам, книзу расходятся неровно
    a, b = np.array(a, float), np.array(b, float); d = unit(b - a); nd_ = np.cross(d, [0, 1, 0]); r = np.random.default_rng(seed); L = np.linalg.norm(b - a); U_ = np.linspace(0, 1, folds * 14 + 1); Vv = np.linspace(0, 1, 34); f1, f2, p1, p2 = r.uniform(.7, 1.3), r.uniform(2.1, 3.1), *r.uniform(0, 6.28, 2); ph = 2 * np.pi * folds * (U_ + .010 * np.sin(2 * np.pi * f2 * U_ + p1)); P = np.zeros((len(U_), len(Vv), 3))
    for j, v_ in enumerate(Vv):
        A_ = amp * (top + (1 - top) * v_ ** .7) * (1 + .35 * np.sin(2 * np.pi * f1 * U_ * 2 + p2 + 1.2 * v_)); q_ = np.sin(ph + .55 * np.sin(3.1 * v_ + 5 * U_ + p1) * v_); w_ = np.sign(q_) * np.abs(q_) ** .8 * A_ + .010 * v_ * np.sin(2 * np.pi * 1.3 * U_ + p2); s_ = U_ * L + .22 * A_ * np.sin(2 * ph); P[:, j] = a + d * s_[:, None] + nd_ * w_[:, None] + np.array([0, 1., 0]) * (y1 - (y1 - y0) * v_ + (.006 * np.sin(ph * .5 + p1) * v_))[:, None]
    k.surf(m, P); return P
curtain((px + .030, 0, pz), (1.060, 0, pz), Yb - .035, Yt + .024, 13, .020, seed=4)
for i in range(10): k.tube("bright", [np.array([px + .045 + i * .0700, Yt, pz]) + .0195 * np.array([.15 * np.cos(a), np.sin(a), np.cos(a)]) for a in np.linspace(0, 2 * np.pi, 18, endpoint=False)], .0011, 5, True)
# поручни вдоль потолка на чёрных подвесах, стойки у двери
ce = lambda x, z: 2.903 if abs(x) < .55 else 2.88
for x in (.470, -.470):
    rail([(x, 2.850, -3.36), (x, 2.640, -3.30), (x, 2.640, 1.10), (x, 2.850, 1.16)] if x < 0 else [(x, 2.850, -3.36), (x, 2.640, -3.30), (x, 2.640, 1.42), (x, 2.850, 1.48)], .0160, .09); [flange((x, 2.898, z), (0, -1, 0)) for z in (-3.385, 1.175 if x < 0 else 1.495)]
    for z in (-2.75, -2.05, -1.25, -.45, .35): k.sweep("black", bend([(x + np.sign(x) * .085, 2.900, z), (x + np.sign(x) * .030, 2.895, z), (x + np.sign(x) * .021, 2.700, z), (x + np.sign(x) * .021, 2.628, z), (x, 2.619, z), (x - np.sign(x) * .021, 2.628, z), (x - np.sign(x) * .021, 2.655, z)], .018, 5), [(-.017, -.002), (.017, -.002), (.017, .002), (-.017, .002)], np.array([np.sign(x) * .001, .0, 0]) + unit([1, .001, 0]) if False else (1, .02, 0)) if False else (k.rbox("black", (x + np.sign(x) * .0205, 2.770, z), (.0045, .262, .034), .0015), k.rbox("black", (x + np.sign(x) * .050, 2.900, z), (.075, .0045, .040), .0015), k.lathe("black", [(.0162, -.017), (.0205, -.017), (.0205, .017), (.0162, .017)], (x, 2.640, z), (0, 0, 1), 26), k.bolt((x + np.sign(x) * .0245, 2.700, z), (np.sign(x), 0, 0), .0045, "bright", True))
for z in (.090, 1.035):
    rail([(-.540, FL, z), (-.540, 2.880, z)]); flange((-.540, FL, z), (0, 1, 0)); flange((-.540, 2.893, z), (0, -1, 0)); rail([(-.540, 1.700, z), (-1.078, 1.700, z)]); tee((-.540, 1.700, z), (0, 1, 0), (-1, 0, 0)); flange((-1.098, 1.700, z), (1, 0, 0))
    k.plate("grp", rrect(.480, .560, .06), .010, (-.815, FL + .560, z - .005 if z < .5 else z + .005), (-1 if z < .5 else 1, 0, 0), (0, 1, 0), st=.0); k.tube("rail", [(-.545, FL + .27, z), (-1.09, FL + .27, z)], .011, 12)
# багажные полки над окнами: рамка, сетка из прутка, дуги к потолку
for g, za, zb_ in ((1, -3.42, 1.70), (-1, -3.42, -.02)):
    xo, xi, y = g * 1.050, g * .770, 2.668; k.tube("black", bend_loop([(xo, y, za), (xo, y, zb_), (xi, y + .012, zb_), (xi, y + .012, za)], .045), .0075, 12, True)
    for i in range(5): f_ = (i + 1) / 6; k.tube("black", [(xo + (xi - xo) * f_, y + .012 * f_, za), (xo + (xi - xo) * f_, y + .012 * f_, zb_)], .0032, 8)
    m_ = int((zb_ - za) / .075)
    for i in range(1, m_): z = za + (zb_ - za) * i / m_; k.tube("black", [(xo, y - .003, z), (xi, y + .009, z)], .0026, 7)
    for i in range(int((zb_ - za) / .85) + 1): z = za + .10 + i * (zb_ - za - .2) / int((zb_ - za) / .85); k.tube("black", bend([(xi, y + .012, z), (xi - g * .012, y + .075, z), (xi + g * .010, 2.878, z)], .05), .0060, 10); k.rbox("black", (g * 1.048, y, z), (.014, .055, .030), .004)
# отопители под сиденьями: кожух, решётка, крыльчатка, шланги
for x, z, g in ((.830, -1.02, -1), (-.830, -.30, 1)):
    k.rbox("tubes", (x, FL + .125, z), (.270, .245, .200), .012); xf = x + g * .136; k.plate("black", rrect(.176, .200, .010), .004, (xf + g * .003, FL + .125, z), (0, 0, -g), (0, 1, 0), [rrect(.150, .024, .006, 4, 0, -.075 + i * .030) for i in range(6)]); k.plate("black", rrect(.17, .19, .01), .002, (xf - g * .001, FL + .125, z), (0, 0, -g), (0, 1, 0))
    for d in (-.05, .05): k.tube("rubber", bend([(x - g * .10, FL + .19, z + d), (x - g * .215, FL + .19, z + d), (x - g * .215, FL + .055, z + d), (x - g * .215, FL + .055, z + d * 4)], .045), .0115, 12)
# люки: алюминиевая рамка, утопленная крышка с рёбрами, ручка
for zc in (.63, -.4625, -1.555):
    k.plate("alu", rrect(.700, .660, .050), .016, (0, 2.886, zc), (1, 0, 0), (0, 0, 1), [rrect(.590, .550, .030)]); k.plate("grp", rrect(.600, .560, .03), .004, (0, 2.913, zc), (1, 0, 0), (0, 0, 1), back=False); k.tube("alu", [(x, 2.905, z + zc) for x, z in dens(rrect(.545, .505, .05), .03)], .0070, 8, True)
    k.tube("black", bend([(-.075, 2.905, zc + .20), (-.075, 2.872, zc + .20), (.075, 2.872, zc + .20), (.075, 2.905, zc + .20)], .018), .0075, 12); [k.bolt((x * .325, 2.886, zc + z * .305), (0, -1, 0), .0042, "bright", False, False) for x in (-1, -.33, .33, 1) for z in (-1, 1)]; [k.bolt((x * .325, 2.886, zc + z * .305), (0, -1, 0), .0042, "bright", False, False) for x in (-1, 1) for z in (-.33, .33)]
# шторки окон: собраны у стоек на шнуре
WN = ((1, ((.39, 1.59), (-.82, .32), (-2.06, -.90), (-3.28, -2.14))), (-1, ((-1.22, -.03), (-2.52, -1.30), (-3.22, -2.78))))      # окна — paz_body.py WIN
for g, L in WN:      # у каждого окна пара шторок, сдвинутых к стойкам на разную ширину
    x = g * 1.030
    for a, b in ([(-3.28, 1.60)] if g > 0 else [(-3.24, -.02)]): k.tube("bright", [(x, 2.640, a), (x, 2.640, b)], .0022, 6); [k.lathe("bright", [(0, 0), (.009, 0), (.009, .003), (.004, .006), (.004, .020), (0, .020)], (g * 1.052, 2.640, z), (-g, 0, 0), 12) for z in np.linspace(a, b, 6)]
    for i, (a, b) in enumerate(L):
        for q, (z, d_) in enumerate(((a - .02, 1), (b + .02, -1))): w_ = ((.24, .17, .33, .20, .28, .38, .15)[(i * 3 + q * 2 + (g > 0)) % 7]) * min(1., (b - a) / .9); curtain((x, 0, z), (x, 0, z + d_ * w_), 1.800, 2.650, max(4, int(w_ / .034)), .022, seed=20 + i * 4 + q * 2 + (g > 0), top=.55)
k.tube("bright", [(-.98, 2.640, -3.735), (.96, 2.640, -3.728)], .0022, 6); curtain((-.975, 0, -3.722), (-.035, 0, -3.722), 1.80, 2.65, 23, .018, seed=60, top=.55); curtain((.015, 0, -3.722), (.955, 0, -3.722), 1.80, 2.65, 24, .018, seed=61, top=.55)
G_ = k.N["trim"]["quilt"]; O_ = []      # чехол капота обрезан по нише правого переднего колеса (paz_body.py WELL)
for V, N, F in G_:
    ins = (np.hypot(V[:, 2] - 1.797, V[:, 1] - .470) < .562) & (V[:, 0] < -.698); O_.append((V, N, F[~ins[F].all(1)]))
k.N["trim"]["quilt"] = O_; k.export(sys.argv[1])
