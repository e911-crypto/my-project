"""Toyota Hilux: бампер, хромированная рамка, решётка, фары, противотуманки, знак, номер. Места — точки снимка А на форме (hil_ln.py)."""
from hil_body import *
from pcam import load
A_ = load("hil", "A")
def fpx(q, back=0.): return from_px((lambda P: FA(P) + back) if back else FA, A_, np.array(q, float))
c7 = lambda *q: [(30 + x / 4.4, 480 + y / 4.4) for x, y in q]; c8 = lambda *q: [(350 + x / 4.6, 470 + y / 4.6) for x, y in q]
def pos(P): P = np.asarray(P, float); return P[P[:, 0] > 2e-3]
def full(P): P = pos(P); return np.concatenate([(P[::-1] * [-1, 1, 1]), P])      # правая половина и левая одной линией: −x → +x
def dn(P, k=3, d=.008): return smooth(np.asarray(P, float), k, d)
LRP = lambda P: WF(*WF.uv(np.asarray(P, float)).T)
# ---------- бампер
nd("bumper"); lb = dn(L["лампа"][15:23]); lin_ = dn(L["лампа"][22:], 2)      # низ и внутренний край фары
ro = dn(L["рама наруж"][1:], 4); ro = ro[ro[:, 0] > 0]; ro = np.concatenate([ro, [[0, .656, 2.553]]]); i0 = int(np.argmin(np.linalg.norm(ro - lb[-1], axis=1)))
t = np.linspace(a0, -6.5, 40); z = ZF + (AO(t) + .001) * np.cos(np.radians(t)); y = RW + (AO(t) + .001) * np.sin(np.radians(t)); arf = LRP(np.stack([side(FA)(-z, y)[:, 0], y, z], 1))
bt = np.array([(.800, .366, 2.052), (.788, .352, 2.074), (.762, .344, 2.115), (.636, .346, 2.276), (.540, .338, 2.350), (.465, .379, 2.411), (.327, .412, 2.481), (.152, .428, 2.520), (0, .432, 2.53)]); bt = LRP(dn(bt, 3)); arf = arf[arf[:, 1] > .362]
hb = np.concatenate([WF.uv(lb[::-1][1:]), WF.uv(sb), WF.uv(arf), WF.uv(bt)]); hf = np.concatenate([WF.uv(ro[i0:][::-1]), hb]) if False else np.concatenate([hb, WF.uv(ro[i0:])[::-1][:]])
out = np.concatenate([hb, WF.uv(np.array([[0, .432, 2.53]]))]); tp_ = WF.uv(ro[i0:]); half = np.concatenate([out, ]); hh = np.concatenate([tp_[::-1][1:], hb]); hh = hh[hh[:, 0] > 2e-3]; O_ = cl(np.concatenate([hh, (hh * [-1, 1])[::-1]]), 2e-3)
R1, R2 = WF.uv(dn(L["щит ребро"])), WF.uv(dn(L["щит ребро2"])); xr = lambda R, b: np.interp(b, R[::-1, 1], R[::-1, 0])
FG = cl(WF.uv(dn(np.concatenate([L["туман"], L["туман"][:1]]), 2, .006)), 2e-3); FG2 = (FG * [-1, 1])[::-1]
SI = WF.uv(L["сетка низ"]); sx = abs(SI[:, 0]); INT = cl(np.array(rp([(-SI[3][0], SI[3][1]), (-.30, .5415), (.30, .5415), (SI[3][0], SI[3][1]), (SI[2][0], SI[2][1]), (SI[1][0], SI[1][1]), (-SI[1][0], SI[1][1]), (-SI[2][0], SI[2][1])], .006, .010)))
def bmp(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); x = np.abs(a); r1, r2 = xr(R1, b), xr(R2, b); s_ = .016 * step(r1, r2, x) * step(.662, .640, b); d = sdf(ab(np.abs(a), b), FG)
    return s_ - .011 * step(.592, .580, b) * step(r1 + .004, r1 + .030, x) * step(.88, .80, x) * step(.40, .52, b) + .004 * step(-.034, -.004, d) + .003 * step(.03, .0, np.abs(b - .515)) * step(r1, r1 + .05, x) * step(.80, .72, x)
BP = lift(WF, bmp); patch("body", shrink(O_, G), [INT, FG, FG2], BP, st=.0065, fl=.018, flh=.030)
# ---------- нижняя сетка и пластины под бампером
nd("front_trim"); patch("black", shrink(INT, -.012), [], lift(WF, -.095), st=.03, fl=0.)
for yy in (.556, .572): xw = np.interp(yy, [.540, .572, .586], [.40, .365, .33]); s = np.linspace(-xw, xw, 70); sweep("trim", np.stack([s, np.full(70, yy)], 1), box(.0045, .018, .001), lift(WF, -.034), closed=False)
for x in np.arange(-.36, .361, .06): sweep("trim", np.array([(x, .540), (x, .563), (x, .586)]), box(.004, .016, .001), lift(WF, -.040), closed=False)
bu = bt[bt[:, 0] < .70]; P = np.stack([LRP(bu) + d for d in ([0, .004, -.018], [0, -.010, -.06], [0, -.006, -.16], [0, .02, -.30])], 1); P = np.concatenate([P * [-1, 1, 1], P[::-1]]); K.surf("trim", P, sgn=1); K.surf("trim", P, sgn=-1)
for s in (1, -1):
    for i in range(3): K.rbox("black", (s * (.36 + .055 * i), .400 - .012 * i, 2.44 - .035 * i), (.040, .012, .020), .002)
    K.tube("chassis", bend([(s * .30, .40, 2.30), (s * .30, .385, 2.44), (s * .30, .350, 2.44), (s * .30, .350, 2.33)], .03, 8), .009, 14)      # буксирные петли
def tz(x, y): return float(WF.F is None or BP(np.array([WF.uv(np.array([[x, y, 2.5]]))[0, 0]]), np.array([y]))[0, 2])
zp = tz(0, .57) + .010; tl = -.02; kp = lambda q, h: np.stack([q[:, 0], .568 + q[:, 1], zp + h + tl * q[:, 1]], 1)
K.plate("trim", rp([(-.268, -.064), (.268, -.064), (.268, .064), (-.268, .064)], .008, .02), .012, fm=kp); K.plate("plate_f", rp([(-.260, -.056), (.260, -.056), (.260, .056), (-.260, .056)], .008, .02), .002, fm=lambda q, h: kp(q, h + .0025)); K.rbox("trim", (0, .568, zp - .020), (.40, .07, .034), .006)
# ---------- хромированная рамка вокруг решётки
nd("grille"); ri = dn(L["рама нутро"], 4); ri = ri[ri[:, 0] > 0]; ri = np.concatenate([ri, [[0, .700, 2.549]]]); ro2 = dn(np.concatenate([[[.430, 1.018, 2.40]], L["рама наруж"][1:]]), 3); ro2 = np.concatenate([ro2[ro2[:, 0] > 0], [[0, .656, 2.553]]]); ro2 = LRP(ro2 + [0, 0, 0])
top_f = LRP(np.stack([np.linspace(.376, .430, 8), np.linspace(1.010, 1.018, 8), np.full(8, 2.41)], 1)); fr = np.concatenate([WF.uv(ri[::-1]), WF.uv(top_f)[1:-1], WF.uv(ro2)]); fr = fr[fr[:, 0] > 2e-3]; Uf = np.concatenate([WF.uv(ro2)[::-1][1:], WF.uv(top_f)[::-1][1:-1], WF.uv(ri)[:-1]]); Uf = Uf[Uf[:, 0] > 2e-3]
UF = cl(np.concatenate([(WF.uv(ro2)[:-1] * [-1, 1]), WF.uv(ro2)[:-1][::-1], WF.uv(top_f)[::-1][1:-1], WF.uv(ri)[:-1], (WF.uv(ri)[:-1] * [-1, 1])[::-1], WF.uv(top_f)[1:-1] * [-1, 1]]), 2e-3)
ILN = np.concatenate([WF.uv(ri), (WF.uv(ri)[:-1] * [-1, 1])[::-1]])
def strip_(A, B, n=110):      # лента между внутренней и наружной линиями: по длине равномерно, поперёк — выпуклая с буртиком у решётки
    A, B = rs(A, n, 4), rs(B, n, 4); return A, B
Ai, Bo = strip_(ri, ro2); Ai, Bo = np.concatenate([Ai, (Ai[:-1] * [-1, 1, 1])[::-1]]), np.concatenate([Bo, (Bo[:-1] * [-1, 1, 1])[::-1]]); R = []
for u in np.r_[0, .03, .07, np.linspace(.12, .88, 14), .94, .98, 1.]: q = Ai * (1 - u) + Bo * u; q = LRP(q); n_ = WF.n(*WF.uv(q).T); R.append((q, n_, u))
Nn = np.stack([r[1] for r in R]); hh_ = lambda u: -.004 + .013 * np.sin(np.pi * np.clip(u, 0, 1)) ** .55 + .005 * np.exp(-((u - .10) / .07) ** 2); Rm_ = [r[0] + r[1] * hh_(r[2]) for r in R]; Rm_ = [R[0][0] - R[0][1] * .030] + Rm_ + [R[-1][0] - R[-1][1] * .020]
Rm_ = np.stack(Rm_, 1); w_ = np.hanning(9)[1:-1]; w_ /= w_.sum(); Rs = np.stack([np.convolve(np.pad(Rm_[:, j, c], 3, "edge"), w_, "valid") for j in range(Rm_.shape[1]) for c in range(3)], 1).reshape(Rm_.shape); K.surf("chrome", Rs, out=(0, .8, 2.2))
# хром по кромке капота
xs = np.linspace(-xe + .004, xe - .004, 120); P0 = np.stack([xs, hood(xs, fz(xs) + .003), fz(xs) + .003], 1); gy = np.interp(np.abs(xs), [0, .22, .32, .352, .372, .42, .50], [1.0135, 1.0145, 1.0145, 1.0115, 1.0095, 1.021, 1.030]); d_ = unit(np.array([0, .8, .6])); R = []
for u in np.linspace(0, 1, 12): y = P0[:, 1] + (gy - P0[:, 1]) * u; zf = U.front_z(xs, y); q = P0 * (1 - u) + np.stack([xs, gy, U.front_z(xs, gy)], 1) * u; Q = hit(FA, q + d_ * .10, -d_, .3, 200); R.append(Q + d_ * (.0005 + .0065 * np.sin(np.pi * min(max(u, .0), 1.)) ** .6))
R = np.stack([R[0] - [0, .010, 0]] + R + [R[-1] - [0, .002, .010], R[-1] - [0, .0, .035]], 1); K.surf("chrome", R, out=(0, .95, 2.2))
# ---------- верхняя решётка: рамка, планки, перемычки, тёмный фон
BK = lift(WF, -.075); op = np.concatenate([ri[ri[:, 1] < 1.01], ]); GO = cl(np.concatenate([WF.uv(ri)[:-1], (WF.uv(ri)[:-1] * [-1, 1])[::-1]]), 2e-3); patch("black", shrink(GO, -.012), [], BK, st=.03, fl=0.)
p, n, mm, _ = frame(GO, WF); BL.band("black", p + n * .002, -mm, p - n * .076, -mm)
TB = np.concatenate([[(-.0, .8555)], WF.uv(dn(L["планка верх"][1:], 2))]); TB = TB[TB[:, 0] > -1e-6]; LO_ = np.concatenate([[(0, .7805)], WF.uv(dn(L["планка низ"][1:], 2))]); LO_ = LO_[LO_[:, 0] > -1e-6]; uri = WF.uv(ri); ia, ib = int(np.argmin(np.linalg.norm(uri - TB[-1], axis=1))), int(np.argmin(np.linalg.norm(uri - LO_[-1], axis=1)))
PB_ = sym2(np.concatenate([LO_, uri[ia:ib + 1][::-1], TB[::-1]])); bar = lift(WF, lambda a, b: (lambda d: -.018 + .012 * step(0, .012, d) - .010 * step(.846, .800, b) * step(.0, .02, d))(sdf(ab(a, b), PB_))); patch("body", shrink(PB_, .001), [], bar, st=.011, fl=.045)
def hbar(y0, y1, x1, h=.0055, dpt=-.030, m="trim"):      # планка поперёк решётки: y0 — середина, y1 — у края
    x = np.linspace(-x1, x1, 90); sweep(m, np.stack([x, y0 + (y1 - y0) * (np.abs(x) / x1) ** 2], 1), [(-h / 2, -.020), (h / 2, -.020), (h / 2, -.001), (h / 2 - .0012, 0), (-h / 2 + .0012, 0), (-h / 2, -.001)], lift(WF, dpt), closed=False)
for y0, y1, x1 in ((.972, .975, .375), (.955, .957, .385), (.893, .897, .435), (.876, .880, .445)): hbar(y0, y1, x1)
for y0, y1, x1 in ((.757, .752, .385), (.735, .729, .41), (.715, .712, .42)): hbar(y0, y1, x1)
for x in np.arange(-.42, .421, .07):
    for y0, y1 in ((.862, 1.0), (.703, .776)):
        lim = np.interp(y0, uri[::-1, 1][np.argsort(uri[::-1, 1])], uri[::-1, 0][np.argsort(uri[::-1, 1])]) if False else (.47 if y0 > .8 else .40)
        if abs(x) < lim - .05 * (y0 < .8) and not (y0 > .8 and abs(x) > .37): sweep("trim", np.array([(x, y0), (x, (y0 + y1) / 2), (x, y1)]), box(.0040, .018, .001), lift(WF, -.052), closed=False)
oo, oi = WF.uv(dn(L["окантовка"], 1, .006)), WF.uv(dn(L["окантовка нутро"], 1, .006)); kx = oo[:, 0] > .085; oo = oo[kx]; oi = oi[oi[:, 0] > .085]
OT = cl(np.concatenate([oo, oi[::-1]]), 2e-3)
for s in (1, -1): q = OT if s > 0 else (OT * [-1, 1])[::-1]; patch("silver", q, [], lift(WF, lambda a, b, q=q: -.014 + .009 * step(0, .006, sdf(ab(a, b), q))), st=.006, fl=.030)
# ---------- знак
e0 = fpx(c7((595, 360)))[0]; e1, e2 = fpx(c7((595, 203)))[0], fpx(c7((595, 520)))[0]; re = (e1[1] - e2[1]) / 2; e0 = np.array([0., (e1[1] + e2[1]) / 2, float(U.front_z(0., e0[1])) - .016]); print("знак: y %.3f, радиус %.3f" % (e0[1], re)); re = min(max(re, .068), .080)
tl_ = -.12; EM = lambda x, y, h=0.: e0 + np.stack([np.asarray(x), np.asarray(y), tl_ * np.asarray(y) * -1 * -1 + h + 0 * np.asarray(x)], -1); en = unit(np.array([0, -tl_, 1.])); w = np.linspace(0, 2 * np.pi, 96, endpoint=False)
K.lathe("chrome", [(re, -.030), (re, .004), (re * .985, .008), (re * .96, .009), (re * .945, .007)], e0, en, 72); K.lathe("chrome", [(re * .948, .0065), (re * .935, .0095), (re * .90, .0105), (re * .865, .0095), (re * .85, .0065)], e0, en, 72); K.lathe("emblem", [(re * .855, .0068), (re * .5, .0080), (0, .0085)], e0, en, 72)
def oval(cx, cy, rx, ry, wd, h, m="chrome", ph=0.): P = EM(cx + rx * np.cos(w), cy + ry * np.sin(w), h); K.sweep(m, P, [(-wd, -.003), (wd, -.003), (wd, .0010), (wd * .5, .0026), (-wd * .5, .0026), (-wd, .0010)], np.broadcast_to(en, P.shape), closed=True)
oval(0, .0, re * .755, re * .50, re * .055, .0098); oval(0, re * .035, re * .22, re * .455, re * .050, .0108); oval(0, re * .235, re * .52, re * .225, re * .050, .0104)
# ---------- фары
def lampset(s):
    nd("head_l" if s > 0 else "head_r"); mk = lambda P: cl(WF.uv(np.asarray(P, float)) * [s, 1], 1.2e-3); q = cl(WF.uv(LMP) * [s, 1], 2e-3); q = shrink(q, .0025); M = lambda P: np.asarray(P) * [s, 1, 1]
    D = lambda a, b: -(.030 + .055 * step(.45, .62, np.abs(a)) ) + 0 * a; patch("lens", q, [], lift(WF, .0010), st=.010, fl=.004); bk = lift(WF, D); p, n, mm, _ = frame(q, WF); P2 = bk(q[:, 0], q[:, 1]); BL.band("black", p - n * .003, -mm, P2, -mm); patch("lamp_in", q, [], bk, st=.016, fl=0.); BL.band("seal", p + mm * .0024 - n * .003, n, p - n * .0015, n)
    st0 = cl(WF.uv(np.concatenate([dn(L["лампа низ стекла"], 2, .008), dn(L["лампа"][18:23], 2, .008)])) * [s, 1], 1.2e-3)      # чёрная полоса под стеклом
    patch("black", shrink(st0, .001), [], lift(WF, .0018), st=.012, fl=.004)
    def pl(L8, r=.012, d=.006, c=False): P = WF.uv(fpx(c8(*L8))) * [s, 1]; P = np.c_[P, 0 * P[:, 0]]; P = np.array(bend_loop(list(P), r, 6)) if c else np.array(bend(P, r, 6)); return dens(P[:, :2], d, c)
    ch = lambda L8, w_, h_, dp, r=.012, m="chrome", c=False: sweep(m, pl(L8, r, .006, c), [(-w_, -h_), (w_, -h_), (w_, -.0015), (w_ * .6, 0), (-w_ * .6, 0), (-w_, -.0015)], lift(WF, dp), closed=c)
    ch([(955, 178), (690, 222), (440, 262), (165, 292), (120, 298), (150, 360), (205, 450), (235, 482), (500, 482), (860, 482)], .0070, .020, -.010, .010)      # окантовка хода
    ch([(190, 352), (400, 344), (672, 338)], .0052, .010, -.020, .004, "led"); ch([(230, 392), (420, 384), (560, 378)], .0045, .012, -.026, .004)      # дневные огни
    ch([(700, 320), (700, 385), (735, 408), (790, 404), (850, 380), (868, 330), (880, 268)], .0036, .020, -.018, .010); ch([(806, 270), (800, 330), (762, 448)], .0030, .014, -.020, .006)
    ch([(980, 236), (962, 330), (985, 400), (1050, 430)], .0080, .030, -.012, .014); ch([(985, 232), (1180, 188), (1370, 160), (1460, 150)], .0060, .026, -.010, .008); ch([(870, 482), (1000, 445), (1120, 432), (1200, 478), (1235, 492)], .0075, .020, -.012, .010)
    dz = unit(np.array([.10 * s, -.02, 1.])); c = M(fpx(c8((785, 330)), .040)[0]); K.lathe("chrome", [(.040, -.020), (.039, .006), (.036, .010), (.033, .006), (.0325, -.004)], c, dz, 48); K.lathe("glass_bulb", [(.0325, -.004), (.030, .006), (.022, .014), (.011, .018), (0, .019)], c, dz, 40)
    c = M(fpx(c8((1210, 330)), .050)[0]); K.lathe("refl", [(.040, .002), (.036, -.014), (.026, -.030), (.012, -.038), (0, -.040)], c, unit(np.array([.55 * s, 0, 1.])), 40); K.lathe("amber", [(.010, -.036), (.010, -.014), (.006, -.007), (0, -.005)], c, unit(np.array([.55 * s, 0, 1.])), 16)
    c = M(fpx(c8((560, 420)), .030)[0]); K.lathe("refl", [(.022, .004), (.019, -.008), (.010, -.018), (0, -.020)], c, dz, 28)
lampset(1); lampset(-1)
# ---------- противотуманки в L-образной накладке
for s in (1, -1):
    nd("fog_l" if s > 0 else "fog_r"); q = FG if s > 0 else FG2; op_ = cl(dens(WF.uv(L["туман окно"]) * [s, 1], .006)); op_ = cl(np.array(rp(cl(WF.uv(L["туман окно"]) * [s, 1]), .006, .006))); kl = cl(np.array(rp(cl(WF.uv(L["туман клин"]) * [s, 1]), .004, .006)))
    fm = lift(WF, lambda a, b, kl=kl, q=q: -.010 - .010 * step(0, .010, sdf(ab(a, b), kl)) + .006 * step(.012, 0., sdf(ab(a, b), q))); patch("trim", shrink(q, .0015), [op_], fm, st=.0085, fl=.020, flh=.040); patch("black", shrink(op_, -.004), [], lift(WF, -.050), st=.02, fl=0.)
    k_ = np.concatenate([op_, op_[:1]]); sweep("silver", op_, [(-.0042, -.004), (.0022, -.004), (.0022, .0008), (-.001, .0022), (-.0042, .0006)], fm); sweep("silver", kl, [(-.0025, -.002), (.0025, -.002), (.0025, .0006), (0, .0018), (-.0025, .0006)], fm)
    c = fpx(c8((802, 1306)), .030)[0] * [s, 1, 1]; dz = unit(np.array([.12 * s, 0, 1.])); K.lathe("refl", [(.034, .004), (.030, -.012), (.018, -.026), (0, -.030)], c, dz, 36); K.lathe("lens", [(.036, .004), (.030, .009), (.016, .012), (0, .013)], c, dz, 36); K.lathe("chrome", [(.038, -.004), (.038, .006), (.035, .007), (.034, .002)], c, dz, 36); K.lathe("glass_bulb", [(.007, -.026), (.007, -.008), (0, -.003)], c, dz, 12)
