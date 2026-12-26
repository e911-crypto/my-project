"""Mitsubishi L200: бампер, хром-«бумеранги», решётка, знак, фары, противотуманки, щель, защита, номер. Места — точки снимка А на форме (l2_ln.py) и пересечение лучей двух снимков (l2_front_pt.py)."""
from l2_body import *
import body_lib as BL
from l2_ln import A as PXA, a1
from pcam import load
A_ = load("l2", "A")
def FGR(P):      # лицо решётки: уходит вглубь к капоту (точки l2_front_pt: знак, планки, край фары)
    P = np.asarray(P, float); return FA(P) + .038 * step(.86, 1.04, P[..., 1]) * step(.62, .44, np.abs(P[..., 0]))
WG = wrap(FGR, 1.2, R=1.1, Rm=2.3)
fpx = lambda q, back=0., F=FA: from_px((lambda P: F(P) + back), A_, np.array(q, float))
gl = lambda k: WG.uv(from_px(FGR, A_, np.array(PXA[k], float)))
dn = lambda P, k=3, d=.007: smooth(np.asarray(P, float), k, d)
W_ = lambda P: WF.uv(np.asarray(P, float))
def bars(m, E, fm, w, h):      # прямые рёбра сетки: E — [начало, конец] в плоскости проекции, ширина w, глубина h
    E = np.asarray(E, float); a, b = fm(E[:, 0, 0], E[:, 0, 1]), fm(E[:, 1, 0], E[:, 1, 1]); n = WF.n(*E.mean(1).T); t = b - a; t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); s = np.cross(t, n); s /= np.linalg.norm(s, axis=1, keepdims=True); s = s * w / 2
    for A, B, N in (((a - s), (a + s), n), ((a + s), (a + s - n * h), s * 2 / w), ((a - s - n * h), (a - s), -s * 2 / w)):
        A2, B2 = A + (b - a), B + (b - a); V = np.stack([A, B, B2, A2], 1).reshape(-1, 3); i = np.arange(len(E))[:, None] * 4; F_ = np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]); NN = np.repeat(N, 4, 0); BL.put(m, V, NN, BL.fix(V, NN, F_))
def honey(m, R, fm, cw, ch, w, h, org=(0., 0.), cut=.3):      # соты: шестигранники cw × ch внутри контура R
    lo, hi = R.min(0), R.max(0); E = {}; dx, dy = cw * .75, ch
    for i in range(int((lo[0] - org[0]) / dx) - 1, int((hi[0] - org[0]) / dx) + 2):
        for j in range(int((lo[1] - org[1]) / dy) - 1, int((hi[1] - org[1]) / dy) + 2):
            c = np.array([org[0] + i * dx, org[1] + (j + .5 * (i % 2)) * dy]); v = c + np.array([(cw / 2, 0), (cw / 4, ch / 2), (-cw / 4, ch / 2), (-cw / 2, 0), (-cw / 4, -ch / 2), (cw / 4, -ch / 2)])
            for k in range(6): p, q = v[k], v[(k + 1) % 6]; E[tuple(sorted([tuple(np.round(p, 4)), tuple(np.round(q, 4))]))] = 1
    E = np.array(list(E)); u = np.linspace(0, 1, 9)[None, :, None]; Q = E[:, :1] * (1 - u) + E[:, 1:] * u; k = inside(Q.reshape(-1, 2), R).reshape(len(E), 9); o = []
    for e, kk in zip(Q, k):
        if kk.sum() >= 2: z = np.where(kk)[0]; o.append((e[z[0]], e[z[-1]]))
    bars(m, o, fm, w, h)
# ---------- бампер
nd("bumper"); H_ = L["хром"]; mb = L["зев"][::-1]; mb = np.concatenate([[[0, .616, 2.447]], mb[:-6]])      # низ пасти от середины к хрому
t = np.linspace(a0, 4., 50); z = ZF + (AO(t) + .001) * np.cos(np.radians(t)); y = RW + (AO(t) + .001) * np.sin(np.radians(t)); arf = side(FA)(-z, y); arf = arf[arf[:, 1] > .47]
low = L["бампер низ"]; edge = L["защита край"]; st_ = np.concatenate([[[0, .542, 2.454]], L["щель верх"], L["щель"][:4]])
cr = [W_(dn(mb, 1)), W_(dn(H_[15:22][::-1], 1, .006)), W_(dn(H_[5:15][::-1], 1, .006)), W_(H_[:4][::-1]), W_(dn(L["лицо шов"][::-1], 1)), W_(dn(L["лампа"][10:][::-1], 1)), W_(sb), W_(arf), W_(dn(low[1:], 2)), W_(dn(edge[::-1][1:], 1)), W_(dn(st_[::-1], 2))]
hb = np.concatenate(cr); hb = hb[hb[:, 0] > 2e-3]; BO_ = cl(np.concatenate([hb, (hb * [-1, 1])[::-1]]), 2.5e-3)
FOG = cl(W_(dn(np.concatenate([L["туман"], L["туман"][:1]]), 2, .006)), 2e-3); FOG2 = (FOG * [-1, 1])[::-1]
R1 = W_(dn(L["ребро бампера"][1:], 2)); R2 = W_(dn(np.concatenate([[[0, .597, 2.45]], L["складка"]]), 2)); R3 = W_(dn(L["полка бампера"], 1)); by = lambda R, a: np.interp(a, R[:, 0], R[:, 1])
def bmp(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); x = np.abs(a); d1 = by(R1, x) - b; d2 = b - by(R2, x); d3 = by(R3, x) - b
    s = -.013 * step(.0, .020, d1) * step(R1[0, 0] - .01, R1[0, 0] + .03, x) * step(1.02, .72, x) * step(.32, .10, d1)      # ниша под верхним ребром
    s = s + .012 * np.maximum(1 - np.sqrt((d2 / .075) ** 2 + .004), 0) * step(1.06, .92, x) - .010 * step(.0, -.09, d2)      # нижнее ребро
    s = s - .009 * step(.0, .010, d3) * step(R3[0, 0] - .02, R3[0, 0] + .06, x) * step(.16, .05, d3)      # полка под расширителем
    return s + .004 * step(-.030, -.003, sdf(ab(x, b), FOG))
BP = lift(WF, bmp); patch("body", shrink(BO_, G), [FOG, FOG2], BP, st=.0075, fl=.018, flh=.030)
# датчики парковки
def sensor(P, s, m="body"):
    P = np.asarray(P) * [s, 1, 1]; u = WF.uv(P[None])[0]; p = BP(np.array([u[0]]), np.array([u[1]]))[0]; n = WF.n(np.array([u[0]]), np.array([u[1]]))[0]; K.lathe("black", [(.0125, -.002), (.0125, .0008), (.0110, .0012), (.0098, .0002)], p, n, 40); K.lathe(m, [(.0098, -.001), (.0098, .0022), (.0085, .0030), (0, .0034)], p, n, 40)
for s in (1, -1): sensor(L["датчик"][0], s)
# ---------- хром: верхняя и нижняя части со стыком
nd("front_trim"); Ji, Jo = np.array([.459, .716, 2.364]), np.array([.555, .723, 2.336]); cu = W_(dn(np.concatenate([H_[:4], H_[5:9], [Jo]]), 1, .006)); ci = W_(dn(np.concatenate([[Ji], H_[24:]]), 1, .006))
top_ = cl(np.concatenate([cu, ci]), 2e-3); bot_ = cl(np.concatenate([W_(dn(np.concatenate([[Jo], H_[10:16]]), 1, .006)), W_(dn(np.concatenate([H_[15:24], [Ji]]), 1, .006))]), 2e-3)
for q in (top_, bot_):
    for s in (1, -1):
        o = q if s > 0 else (q * [-1, 1])[::-1]; o = shrink(o, .0008); CH = lift(WF, lambda a, b, o=o: -.003 + .014 * np.sqrt(np.clip(step(.0, .030, sdf(ab(a, b), o)), 0, 1))); patch("chrome", o, [], CH, st=.006, fl=.026)
# ---------- нижняя пасть: соты, рамка, номер
FL = dn(np.concatenate([L["лицо низ"][::-1], [[0, .836, 2.432]]]), 1); m_ = np.concatenate([W_(dn(mb, 1)), W_(dn(H_[20:], 1)), W_(FL)]); MO = sym2(m_[m_[:, 0] > 1e-3]); patch("black", shrink(MO, -.012), [], lift(WF, -.085), st=.03, fl=0.)
p, n, mm, _ = frame(MO, WF); BL.band("black", p + n * .001, -mm, p - n * .088, -mm)
honey("trim", shrink(MO, -.004), lift(WF, -.026), .074, .029, .0042, .022, (0., .612)); 
for yy in (.690, .770): xw = .425; q = np.linspace(-xw, xw, 80); sweep("trim", np.stack([q, np.full(80, yy)], 1), box(.007, .030, .001), lift(WF, -.030), closed=False)
for s in (1, -1):
    c = fpx([(788, 1014)], .022)[0] * [s, 1, 1]; nn = unit(np.array([.18 * s, 0, 1.])); K.rbox("trim", tuple(c - nn * .010), (.040, .038, .030), .004); K.lathe("black", [(.0125, .004), (.0125, .0075), (.0105, .0085), (.0095, .0070), (.0085, .0082), (0, .0088)], c, nn, 32)
zp = 2.440; ky = .806; kp = lambda q, h: np.stack([q[:, 0], ky + q[:, 1], zp + h - .02 * q[:, 1]], 1)
K.plate("trim", rp([(-.272, -.068), (.272, -.068), (.272, .066), (-.272, .066)], .008, .02), .014, fm=kp); K.plate("plate_f", rp([(-.260, -.056), (.260, -.056), (.260, .056), (-.260, .056)], .008, .02), .002, fm=lambda q, h: kp(q, h + .0025)); K.rbox("trim", (0, ky, zp - .030), (.44, .08, .050), .006)
# ---------- щель и защита
sb_ = np.concatenate([[[0, .506, 2.450]], L["щель"][::-1][:3]]); sl = np.concatenate([W_(dn(st_, 2)), W_(dn(sb_[::-1], 1))]); SL = sym2(sl[sl[:, 0] > 1e-3]); patch("black", shrink(SL, -.012), [], lift(WF, -.075), st=.03, fl=0.); p, n, mm, _ = frame(SL, WF); BL.band("black", p + n * .001, -mm, p - n * .078, -mm)
sk = np.concatenate([[[0, .386, 2.40]], fpx(a1([(900, 1246), (1080, 1249), (1220, 1251)]))]); sk = sk[(sk[:, 0] < .575)]; print("низ защиты:", np.round(sk, 3).tolist())
s1 = np.concatenate([W_(dn(np.concatenate([sb_, edge[:1]]), 1)), W_(dn(edge, 1)), W_(sk[::-1])]); SK = cl(sym2(s1[s1[:, 0] > 1e-3]), 2e-3); BX = [(-.205, .435), (-.068, .435), (.068, .435), (.205, .435)]; HS = [cl(np.array(rp([(x - .042, .4035), (x + .042, .4035), (x + .035, .4165), (x - .035, .4165)], .004, .006))) for x in (-.205, -.068, .068, .205)]
def skh(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); x = np.abs(a); w = .330 - .55 * (.468 - b); s = .004 - .012 * step(.472, .462, b) * step(w + .004, w - .006, x)
    for cx, cy in BX: s = s + .008 * step(.040, .030, np.abs(a - cx) + .6 * (b - cy)) * step(.0135, .0095, np.abs(b - cy))
    return s + .020 * step(.42, .385, b) * -1
KP = lift(WF, skh); patch("silver", shrink(SK, .0022), HS, KP, st=.0065, fl=.022, flh=.012)
for h in HS: patch("black", shrink(h, -.004), [], lift(WF, -.045), st=.02, fl=0.)
bu = sk[::-1] if sk[0, 0] > .1 else sk; q = np.concatenate([bu, low[4:-1][::-1]]); q = q[np.argsort(q[:, 0])]; q = np.unique(np.round(q, 5), axis=0); q = dn(q, 1, .03); P = np.stack([WF(*WF.uv(q).T) + d for d in ([0, .006, -.020], [0, -.004, -.07], [0, .000, -.20], [0, .02, -.40])], 1); P = np.concatenate([P[::-1] * [-1, 1, 1], P]); K.surf("trim", P, sgn=1); K.surf("trim", P, sgn=-1)      # пыльник снизу
# ---------- лицо решётки
nd("grille"); b1v, b1n, pn, b2v, b2n = [gl(k) for k in ("планка1 верх", "планка1 низ", "полоса низ", "планка2 верх", "планка2 низ")]; li = WG.uv(from_px(FGR, A_, np.array(PXA["лампа"][:4], float))); fs = WG.uv(from_px(FGR, A_, np.array(PXA["лицо шов"], float))); fb = WG.uv(from_px(FGR, A_, np.array(PXA["лицо низ"], float))); sm = lambda P, k=1, d=.006: smooth(np.c_[P, 0 * P[:, 0]], k, d)[:, :2]
f_ = np.concatenate([[[0, b1v[0, 1]]], sm(b1v), li[::-1] - [.004, 0], sm(fs[1:]), sm(fb[::-1]), [[0, fb[0, 1]]]]); FC = cl(sym2(f_[f_[:, 0] > 1e-3]), 2.2e-3)
sl_ = cl(np.concatenate([[[.085, pn[0, 1]]], sm(pn), sm(b2v[::-1]), [[.100, b2v[0, 1]]]]), 2e-3); SLT = [sl_, (sl_ * [-1, 1])[::-1]]; by_ = lambda R, x: np.interp(x, R[:, 0], R[:, 1])
def fch(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); x = np.abs(a); d = b - by_(b1n, x); e = b - by_(b2n, x)
    return .009 * step(-.0015, .0035, d) - .004 * step(.0035, .012, d) * step(.022, .012, d) + (.007 * step(-.003, .001, e) - .014 * step(-.002, -.030, e) + .010 * step(-.075, -.125, e)) * step(.030, .010, e)
FP = lift(WG, fch); patch("silver", FC, SLT, FP, st=.0048, fl=.016, flh=.030)
patch("black", cl(sym2(np.concatenate([[[1e-2, 1.078]], [[.30, 1.080], [.42, 1.082], [.50, 1.086], [.53, 1.075]], sm(b2n)[::-1] - [0, .012]])), 2e-3), [], lift(WG, -.055), st=.03, fl=0.)
for q in SLT: honey("trim", shrink(q, -.004), lift(WG, -.022), .040, .021, .0030, .018, (0., .934))
for q in SLT: k_ = q; sweep("bright", k_[:len(k_)], [(-.0016, -.003), (.0016, -.003), (.0016, .0006), (-.0016, .0006)], FP)
# ---------- корпус знака и три ромба
tl = np.array([0, 1.053 - .933, 2.346 - 2.412]); ev = tl / np.linalg.norm(tl); en = np.array([0, -ev[2], ev[1]]); s_ = .0485; e0 = np.array([0, 1.053, 2.348]) - ev * s_ * np.sqrt(3); EP = lambda q, h=0.: e0 + np.stack([q[:, 0], 0 * q[:, 0], 0 * q[:, 0]], 1) + q[:, 1:2] * ev + en * (np.asarray(h)[..., None] if np.ndim(h) else h)
ho = cl(np.array(rp([(-.106, -.064), (.106, -.064), (.112, -.050), (.040, .098), (-.040, .098), (-.112, -.050)], .008, .006))); K.plate("trim", ho, .050, fm=lambda q, h: EP(q, h - .052)); rb = np.sqrt(3) / 2
for V in ([(0, .0), (.5, rb), (0, 2 * rb), (-.5, rb)], [(0, 0), (.5, -rb), (1.5, -rb), (1., 0)], [(0, 0), (-1., 0), (-1.5, -rb), (-.5, -rb)]):
    V = ccw(np.array(V, float) * s_); c = V.mean(0); q = c + (V - c) * .955; i = c + (V - c) * .80; j = c + (V - c) * .74; n4 = range(4)
    def tri(A, B, ha, hb):      # грань между двумя ромбами: плоские фаски
        for k in n4: l = (k + 1) % 4; a_, b_, c_, d_ = EP(A[[k, l]], ha)[0], EP(A[[k, l]], ha)[1], EP(B[[k, l]], hb)[1], EP(B[[k, l]], hb)[0]; nn = unit(np.cross(b_ - a_, d_ - a_)); VV = np.array([a_, b_, c_, d_]); NN = np.broadcast_to(nn, (4, 3)); BL.put("chrome", VV, NN, BL.fix(VV, NN, np.array([(0, 1, 2), (0, 2, 3)])))
    tri(q, q, -.004, .007); tri(q, i, .007, .0115); tri(i, j, .0115, .0095); VV = EP(j, .0095); NN = np.broadcast_to(en, (4, 3)); BL.put("chrome", VV, NN, BL.fix(VV, NN, np.array([(0, 1, 2), (0, 2, 3)])))
# ---------- фары
def lampset(s):
    nd("head_l" if s > 0 else "head_r"); q = cl(WF.uv(LMP) * [s, 1], 2e-3); q = shrink(q, .0025); patch("lens", q, [], lift(WF, .0010), st=.010, fl=.004); D = lambda a, b: -(.034 + .030 * step(.52, .75, np.abs(a))); bk = lift(WF, D); p, n, mm, _ = frame(q, WF); P2 = bk(q[:, 0], q[:, 1]); BL.band("black", p - n * .003, -mm, P2, -mm); patch("lamp_in", q, [], bk, st=.016, fl=0.); BL.band("seal", p + mm * .0024 - n * .003, n, p - n * .0015, n)
    ar = lambda Q, back: cl(np.array(rp(cl(WF.uv(fpx(Q, back)) * [s, 1], 1e-3), .003, .005)), 1.2e-3)      # контур внутри фары по точкам снимка
    def slab(m, Q, dp, h=.012, r=.004): o = ar(Q, dp); patch(m, o, [], lift(WF, lambda a, b, o=o: -dp - r + r * step(0, .005, sdf(ab(a, b), o))), st=.005, fl=h)
    slab("led", [(886, 897), (940, 884), (988, 872), (1037, 826), (1019, 828), (978, 861), (940, 870), (906, 878)], .014, .020)
    slab("silver", [(913, 868), (942, 838), (977, 834), (950, 861)], .012); slab("silver", [(958, 859), (985, 833), (1013, 830), (980, 856)], .012)
    slab("refl", [(1130, 849), (1150, 823), (1188, 815), (1172, 845)], .022, .016, .006)
    def ch(Q, w_, h_, dp, r=.008, m="chrome", c=False):
        P = WF.uv(fpx(Q, dp)) * [s, 1]; P = np.c_[P, 0 * P[:, 0]]; P = np.array(bend_loop(list(P), r, 6)) if c else np.array(bend(P, r, 6)); sweep(m, dens(P[:, :2], .006, c), [(-w_, -h_), (w_, -h_), (w_, -.0012), (w_ * .6, 0), (-w_ * .6, 0), (-w_, -.0012)], lift(WF, -dp), closed=c)
    ch([(1001, 876), (1060, 864), (1112, 853), (1124, 845), (1145, 821), (1162, 817), (1193, 811)], .0030, .018, .010); ch([(1040, 846), (1047, 858), (1062, 861), (1096, 854), (1121, 827), (1112, 823), (1068, 827), (1052, 832)], .0026, .022, .018, .006, "chrome", True)
    dz = unit(np.array([.12 * s, -.02, 1.])); c = fpx([(1072, 842)], .034)[0] * [s, 1, 1]; K.lathe("chrome", [(.033, -.020), (.032, .004), (.0295, .008), (.0270, .005), (.0265, -.004)], c, dz, 48); K.lathe("glass_bulb", [(.0265, -.004), (.0245, .005), (.018, .012), (.009, .0155), (0, .0165)], c, dz, 40)
    st0 = W_(dn(L["лампа"][10:], 1)) * [s, 1]; sweep("seal", st0 if s > 0 else st0[::-1], [(-.003, -.004), (.003, -.004), (.003, .0006), (-.003, .0006)], WF, closed=False)
lampset(1); lampset(-1)
# ---------- противотуманный блок: чёрный глянец, верхняя и нижняя секции
for s in (1, -1):
    nd("fog_l" if s > 0 else "fog_r"); q = FOG if s > 0 else FOG2; ar = lambda k, r=.006: cl(np.array(rp(cl(W_(L[k]) * [s, 1], 1e-3), r, .006)), 1.5e-3); u, d = ar("туман верх"), ar("туман низ"); fm = lift(WF, lambda a, b, q=q: -.014 + .006 * step(.012, .0, sdf(ab(a, b), q)))
    patch("gloss", shrink(q, .0015), [u, d], fm, st=.0085, fl=.022, flh=.030)
    for o, m in ((u, "refl"), (d, "refl")): patch("lens", shrink(o, .0008), [], lift(WF, -.012), st=.010, fl=.004); bk = lift(WF, lambda a, b, o=o: -.040 + .012 * np.abs(((a * 55.) % 1.) - .5) * 2 * step(.0, .010, sdf(ab(a, b), o))); patch(m, shrink(o, -.003), [], bk, st=.0035, fl=0.)
    nz = unit(np.array([.45 * s, 0, 1.])); c = d.mean(0); c = lift(WF, -.036)(np.array([c[0]]), np.array([c[1] + .004]))[0]; K.lathe("refl", [(.030, .010), (.026, -.002), (.016, -.012), (0, -.015)], c, nz, 36); K.lathe("glass_bulb", [(.006, -.012), (.006, .004), (0, .008)], c, nz, 14)
    for i in range(3): c = lift(WF, -.030)(np.array([u[:, 0].min() + (i + 1) * np.ptp(u[:, 0]) / 4]), np.array([u[:, 1].mean() + .002]))[0]; K.lathe("amber", [(.007, -.006), (.007, .004), (.004, .008), (0, .009)], c, nz, 16)
    e = np.array([(1050, 990), (1052, 1010), (1058, 1030), (1065, 1046)], float); P = W_(fpx(e)) * [s, 1]; P = smooth(np.c_[P, 0 * P[:, 0]], 1, .006)[:, :2]; sweep("chrome", P, [(-.0028, -.003), (.0028, -.003), (.0028, .001), (0, .0026), (-.0028, .001)], fm, closed=False)
