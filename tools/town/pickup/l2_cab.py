"""Mitsubishi L200: двери со стёклами, чёрные накладки стоек, ручки, зеркала, лобовое стекло, панель у стекла, задняя стенка кабины, антенна.
Места сняты с двух фото (l2_tri.py, l2_mir.py), неснятое помечено ОЦЕНКА."""
from l2_body import *
WIN = {"f": zy([(-.047, 1.266), (.07, 1.258), (.25, 1.249), (.45, 1.239), (.72, 1.222), (.862, 1.217), (.892, 1.240), (.868, 1.300), (.804, 1.358), (.717, 1.416), (.638, 1.474), (.559, 1.527), (.476, 1.577), (.384, 1.617), (.277, 1.651), (.172, 1.673), (.087, 1.685), (-.098, 1.697)], [.018, .4, .4, .4, .3, .022, .030, .06, .3, .4, .4, .4, .4, .4, .4, .4, .3, .014]),
       "r": zy([(-.273, 1.276), (-.270, 1.360), (-.272, 1.470), (-.276, 1.570), (-.290, 1.692), (-.450, 1.692), (-.776, 1.687), (-.947, 1.681), (-1.004, 1.670), (-1.029, 1.604), (-1.016, 1.532), (-.991, 1.451), (-.963, 1.402), (-.898, 1.386), (-.819, 1.361), (-.743, 1.339), (-.665, 1.320), (-.590, 1.307), (-.504, 1.295), (-.441, 1.289), (-.340, 1.280)], [.016, .4, .4, .4, .014, .4, .4, .2, .030, .045, .2, .2, .035, .10, .3, .3, .3, .3, .3, .3, .3])}
zM = float(dM[0][2]); zF = float(dF[0][2])
OUT = {"f": cl(poly(SD, lin(zM, zF), dF, dA, dM[::-1])), "r": cl(poly(SD, lin(-.600, zM), dM, dT, dR[::-1], dC[::-1]))}
HND = {"f": (.179, -.093, 1.079), "r": (-.743, -1.016, 1.128)}
BELT = {"f": smooth(np.array([(.905, 1.206), (.718, 1.2125), (.451, 1.2295), (.254, 1.2395), (.070, 1.2485), (-.152, 1.2590)]), 4), "r": smooth(np.array([(-.164, 1.2600), (-.295, 1.2680), (-.441, 1.2790), (-.590, 1.2970), (-.665, 1.3100), (-.743, 1.3295), (-.819, 1.3520), (-.898, 1.3770), (-.966, 1.3960)]), 4)}
# чёрные накладки стойки между окнами: от шва дверей до кромки стекла
PIL = {"f": [(-.153, 1.268), (-.043, 1.262), (-.095, 1.700), (-.186, 1.703)], "r": [(-.163, 1.269), (-.277, 1.276), (-.293, 1.694), (-.196, 1.703)]}
for k in "fr":
    nd("door_" + k + "l"); o = shrink(OUT[k], G); h = WIN[k]; z0, z1, yh = HND[k]; zc_ = (z0 + z1) / 2 + .005
    cup = cl(np.array([(-zc_ + .050 * np.cos(a), yh + .004 + .037 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 72, endpoint=False)]))
    patch("body", o, [h, cup], SD, st=.013, fl=.030, flh=[.016, .0])
    u_ = np.linspace(1, 0.001, 18)[:, None]; Ca, Cb = -zc_ + (cup[None, :, 0] + zc_) * u_, yh + .004 + (cup[None, :, 1] - yh - .004) * u_; Cp = SD(Ca.ravel(), Cb.ravel()) - SD.n(Ca.ravel(), Cb.ravel()) * (.020 * step(.0, .75, 1 - u_ ** 1.6) * np.ones((1, 72))).ravel()[:, None]; K.surf("body", Cp.reshape(18, 72, 3), False, True, out=SD.n(np.array([-zc_]), np.array([yh]))[0])
    patch("body", shrink(o, .001), [shrink(h, .004)], lift(SD, -.030), st=.04, fl=.0, back=True)
    if k == "f": gh = np.array([p for p in h]); GL = clip(cl(gh), np.array([(-.735, 1.0), (.3, 1.0), (.3, 2.), (-.700, 2.)])); SAIL = clip(cl(gh), np.array([(-1.2, 1.0), (-.739, 1.0), (-.704, 2.), (-1.2, 2.)]))
    else: GL = clip(cl(h), np.array([(-.3, 1.0), (.874, 1.0), (.882, 2.), (-.3, 2.)])); SAIL = clip(cl(h), np.array([(.890, 1.0), (1.3, 1.), (1.3, 2.), (.898, 2.)]))
    patch("glass", cl(dens(shrink(cl(GL), -.004 if k == "f" else .0), .012)), [], lift(SD, -.013), st=.03, fl=0.)
    if k == "r": patch("glass", cl(dens(cl(SAIL), .012)), [], lift(SD, -.013), st=.03, fl=0.); q = SD(np.array([.8848, .8872]), np.array([1.388, 1.683])); K.sweep("frit", np.linspace(q[0], q[1], 24), [(-.011, -.016), (.011, -.016), (.011, -.003), (.008, -.0008), (-.008, -.0008), (-.011, -.003)], SD.n(np.array([.886]), np.array([1.53]))[0])      # стойка форточки
    else:
        sail = cl(dens(shrink(cl(SAIL), .0015), .010)); patch("trim", sail, [], lift(SD, -.0025), st=.016, fl=.012); q = SD(np.array([-.7435, -.7235]), np.array([1.226, 1.410])); K.sweep("seal", np.linspace(q[0], q[1], 16), [(-.005, -.016), (.005, -.016), (.005, -.002), (-.005, -.002)], SD.n(np.array([-.733]), np.array([1.32]))[0])
    sweep("seal", h, [(-.012, -.022), (.003, -.022), (.003, .0008), (.001, .0020), (-.009, -.0060), (-.012, -.0085)], SD)
    pl = cl(np.array(rp(PIL[k], [.004] * 4, .010)) * [-1, 1]); patch("frit", pl, [], lift(SD, .0007), st=.02, fl=.002)
    b_ = BELT[k] * [-1, 1]; sweep("trim", b_, [(-.0085, -.002), (.0085, -.002), (.0085, .0035), (.0055, .0062), (-.0055, .0062), (-.0085, .0035)], SD, closed=False)
    sweep("seal", shrink(o, .012), [(-.006, .0), (.006, .0), (.004, .008), (-.004, .008)], lift(SD, lambda a, b: -.0385 + 0 * a))
    # ручка-скоба: дуга от заднего основания к переднему, спереди — отдельная накладка с личинкой
    a = np.linspace(0, 1, 34); zz = z0 + (z1 - z0) * a; yy = np.full(34, yh) + (.004 if k == "f" else .006) * (a - .5) * 2; S_ = SD(-zz, yy); n = SD.n(-zz, yy); hgt = .008 + .026 * np.sin(np.pi * np.clip(a, 0, 1)) ** .5
    hw = (.0125 + .0075 * step(.05, .62, a)) * np.clip(1 - np.abs(2 * a - 1) ** 9, .02, 1) ** .5      # спереди тоньше, к личинке шире
    pr = [(-1, -.004), (-.55, -.0085), (.55, -.0085), (1, -.004), (1.03, .001), (.88, .0062), (.45, .0092), (-.45, .0092), (-.88, .0062), (-1.03, .001)]; P = S_ + n * hgt[:, None]; t_ = unit(np.gradient(P, axis=0)); s_ = unit(np.cross(n, t_)); nn = unit(np.cross(t_, s_)); kk = np.clip(hw / .0125, .25, 1)
    pr = np.concatenate([np.array([np.array(pr[q]) * (1 - w) + np.array(pr[(q + 1) % 10]) * w for w in (0, .34, .67)]) for q in range(10)]); R = np.stack([P + s_ * (hw * u)[:, None] + nn * (v * kk)[:, None] for u, v in pr], 1); K.surf("chrome", R, False, True, out=P[17] - n[17] * .001)
    for e, l_ in ((1, .034), (-3, .052)): c = S_[e] + n[e] * .004; K.rbox("chrome", c, (.020, hw[e] * 1.7, l_), .0085)
    if k == "f": K.lathe("black", [(.0062, .0), (.0062, .0012), (.0048, .0016), (.0020, .0016), (.0018, .0004), (0, .0004)], P[-5] + nn[-5] * .0088, nn[-5], 24)
# ---------- зеркало на чёрном треугольнике
nd("door_fl"); mc = np.array([.938, 1.318, .672]); w_, h_, d_ = .250, .176, .125; m0 = SD(np.array([-.818]), np.array([1.262]))[0]
ax = bend([m0 - [.012, 0, 0], m0 + [.022, .002, .002], mc + [-.080, -.045, .045]], .022, 7); K.tube("trim", ax, np.linspace(.040, .030, len(ax)), 24); K.rbox("trim", m0 + [.004, .002, 0], (.022, .062, .100), .010)
sq = lambda a, e: np.sign(a) * np.abs(a) ** e
def shell_(t, U_, g=0.):      # корпус зеркала: снаружи острее, у двери тупее; спереди обтекаемый
    R = []
    for u in U_:
        s_ = (1 - u ** 2.5) ** .5 * .999 + .001; e = .50 + .50 * u ** 3; cx, sy = sq(np.cos(t), e), sq(np.sin(t), e); tp_ = 1 - .20 * np.clip(cx, 0, 1) ** 2
        R.append(np.stack([mc[0] + (w_ / 2 + g) * s_ * cx - .016 * u, mc[1] + (h_ / 2 + g) * s_ * sy * tp_ + .006 * u, mc[2] - .012 + (d_ + g) * u * (1 - .16 * s_ * np.cos(t))], 1))
    return np.array(R)
U_ = 1 - np.linspace(1, 0, 26) ** 1.7; ta = np.linspace(np.radians(-14), np.radians(194), 60); tb = np.linspace(np.radians(194), np.radians(346), 44); K.surf("chrome", shell_(ta, U_), out=mc + [0, 0, .03]); K.surf("trim", shell_(tb, U_, -.0012), out=mc + [0, 0, .03])
tt = np.concatenate([np.radians(np.linspace(-14, 8, 10))]); R = shell_(tt, np.linspace(.10, .80, 14), .0012); K.surf("clear", R, out=mc + [0, 0, .03])      # указатель поворота на корпусе
t = np.linspace(0, 2 * np.pi, 84, endpoint=False); R0 = shell_(t, [0.])[0]; E_ = lambda k_, z_: np.stack([mc[0] + (R0[:, 0] - mc[0]) * k_, mc[1] + (R0[:, 1] - mc[1]) * k_, R0[:, 2] + z_], 1); NZ = lambda r: np.broadcast_to([0, 0, -1.], (r, 84, 3))
K.surf("trim", np.array([E_(1., 0), E_(.988, -.006), E_(.945, -.006), E_(.930, .004)]), False, True, N=NZ(4)); K.surf("mirror", np.array([E_(.931, .003), E_(.001, .003)]), False, True, N=NZ(2))
mirror("door_fl", "door_fr"); mirror("door_rl", "door_rr")
# ---------- лобовое стекло
nd("glass_f"); FWG = front(U.cab);      # стекло — по полю кабины: по общему полю его низ «стелился» по капоту
hc = float(hood(np.array(0.), np.array(1.236))); yc_ = hc - .006; xb = np.linspace(0, .743, 40); base_ = np.stack([xb, 1.296 + (yc_ - 1.296) * np.cos(xb / .743 * np.pi / 2) ** 1.0], 1); print("низ лобового по оси: y %.3f z %.3f" % (yc_, FWG(np.array([0.]), np.array([yc_]))[0][2]))
g2 = np.concatenate([base_[1:], ws[1:, :2]]); g2 = g2[g2[:, 0] > 2e-3]; gw = cl(np.concatenate([g2, (g2 * [-1, 1])[::-1]]))
patch("glass", shrink(gw, .004), [], lift(FWG, -.003), st=.03, fl=0.); fri = cl(shrink(gw, .032)); _yl = np.array([min(q[1] for q in gw if abs(q[0] - v) < .05) for v in fri[:, 0]]); fri = np.stack([fri[:, 0], fri[:, 1] + .034 * np.clip(1 - (fri[:, 1] - _yl - .020) / .16, 0, 1) ** 2], 1)      # широкая чёрная полоса внизу стекла закрывает из салона оси щёток и решётку (IMG_2842)
patch("frit", shrink(gw, .004), [fri], lift(FWG, -.0085), st=.05, fl=0.); sweep("seal", gw, [(-.008, -.012), (.005, -.012), (.005, .0004), (.002, .0022), (-.005, .0018), (-.008, .0)], FWG)
# панель воздухозабора под стеклом
nd("cowl"); xs = np.linspace(-.752, .752, 110); za = zr(xs) - .004; A1 = np.stack([xs, hood(xs, za) - .016, za], 1); B1 = FWG(np.clip(xs, -.743, .743), np.interp(np.abs(xs), base_[:, 0], base_[:, 1]) - .002) + [0, -.004, .004]; B1[:, 0] = xs; v = np.linspace(0, 1, 9)[:, None, None]; Pc = A1 * (1 - v) + B1 * v; Pc[..., 1] -= .012 * np.sin(v[..., 0] * np.pi); K.surf("trim", Pc, out=(0, 0, 0)); K.surf("black", np.stack([A1, A1 - [0, .10, .02]], 0), sgn=1); K.surf("black", np.stack([A1, A1 - [0, .10, .02]], 0), sgn=-1)
# чёрный лоток под низом стекла: закрывает из кабины просвет между торпедо и моторным отсеком
_b = B1 + [0, -.004, -.012]; _t = np.stack([_b, _b + [0, -.075, -.015], _b + [0, -.125, -.135]]); K.surf("black", _t, sgn=1); K.surf("black", _t, sgn=-1)
for x0 in np.r_[np.arange(-.58, -.08, .020), np.arange(.10, .60, .020)]: q = np.array([[np.interp(x0, xs, Pc[int(round(j)), :, c]) for c in range(3)] for j in (2, 3, 4, 5, 6)]) + [0, .0015, 0]; K.sweep("black", q, [(-.0055, -.001), (.0055, -.001), (.0055, .0006), (-.0055, .0006)], (0, 1, .2))
# ---------- задняя стенка кабины с окном
nd("cab_rear"); C2_ = CR[:, :2]; t_ = unit(np.gradient(C2_, axis=0)); ni = np.stack([-t_[:, 1], t_[:, 0]], 1); ni[ni[:, 0] > 0] *= 1.; ni *= np.sign((ni * (np.array([0, 1.12]) - C2_)).sum(1))[:, None]      # внутрь стенки
d_ = np.interp(C2_[:, 1], [1.30, 1.50, 1.63, 1.68], [.075, .060, .036, .009]); ci = C2_ + ni * d_[:, None]; ci = np.stack([np.convolve(np.pad(ci[:, k], 6, "edge"), np.ones(13) / 13, "valid") for k in (0, 1)], 1); ci[:, 0] = np.maximum(ci[:, 0], 0); ci[-1, 0] = 0
IN_ = RC(-ci[:, 0], ci[:, 1]); n0 = unit(np.stack([np.where(CR[:, 1] < 1.645, 1., 0), np.where(CR[:, 1] < 1.645, 0, 1.), np.full(len(CR), -.35)], 1)); n0 = np.stack([np.convolve(np.pad(n0[:, k], 5, "edge"), np.ones(11) / 11, "valid") for k in range(3)], 1); R = [CR]
for w in np.linspace(0, 1, 13)[1:-1]:      # угол от боковины к задней стенке: лучи веером
    n = unit(n0 * (1 - w) + np.array([0, 0, -1.]) * w); c = CR * (1 - w) + IN_ * w; R.append(hit(Fc, c + n * .10, -n, .3, 200))
R.append(IN_); K.surf("body", np.stack(R, 1), out=(0, 1.2, -.6)); m_ = np.stack(R, 1) * [-1, 1, 1]; K.surf("body", m_, out=(0, 1.2, -.6))
cr = ci[ci[:, 0] > .02]; lowr = np.stack([np.linspace(.0, cr[0][0], 40), np.full(40, cr[0][1])], 1)[1:-1]
hf = np.concatenate([lowr, cr]); q = cl(np.concatenate([hf, (hf * [-1, 1])[::-1]])); wr = cl(np.array(rp([(-.600, 1.405), (.600, 1.405), (.500, 1.652), (-.500, 1.652)], [.045, .045, .055, .055], .012)))
patch("body", q, [wr], RC, st=.022, fl=0., flh=.012); patch("glass", shrink(wr, -.004), [], lift(RC, -.008), st=.04, fl=0.); sweep("seal", wr, [(-.014, -.018), (.008, -.018), (.008, .0010), (.003, .0045), (-.008, .0040), (-.014, .0)], RC); fr2 = cl(shrink(wr, .030)); patch("frit", shrink(wr, .004), [fr2], lift(RC, -.0125), st=.05, fl=0.)
# ---------- антенна: резиновое основание, наклонный прут с навивкой (место — снимки А и Б, l2_top_pt.py)
nd("fin"); a0_ = on_axis(np.array([[0., 1.7, .395]]))[0]; ad = unit(np.array([0, .62, -.78])); K.lathe("seal", [(0, -.004), (.024, -.004), (.024, .004), (.019, .012), (.012, .020), (.0075, .028), (0, .028)], a0_, unit(np.array([0, .93, -.37])), 28); K.lathe("black", [(0, .015), (.0062, .015), (.0056, .050), (.0044, .056), (.0030, .062), (.0026, .400), (.0040, .402), (.0040, .410), (0, .412)], a0_, ad, 16)
q_ = np.linspace(0, 1, 420); sd_ = unit(np.cross(ad, [1., 0, 0])); K.tube("black", a0_ + ad * (.066 + .330 * q_)[:, None] + (np.array([1., 0, 0]) * np.cos(q_ * 2 * np.pi * 24)[:, None] + sd_ * np.sin(q_ * 2 * np.pi * 24)[:, None]) * .0030, .0011, 6)

# ------------------------------------------------------------ тёмный уплотнитель в щели между дверями
def _edge(o, y, s): z = -o[:, 0]; return np.array([(lambda q: q.min() if s < 0 else q.max())(z[np.abs(o[:, 1] - v) < .030]) for v in y])
_y = np.linspace(.545, 1.695, 50); _m = (_edge(OUT["f"], _y, -1) + _edge(OUT["r"], _y, 1)) / 2; _m = np.convolve(np.pad(_m, 3, mode="edge"), np.ones(7) / 7, "valid")
for nm, s in (("shell_l", 1), ("shell", -1)):
    K.node(nm); P = [SD(-_m + d, _y) - SD.n(-_m + d, _y) * .0065 if hasattr(SD, "n") else SD(-_m + d, _y) - [.0065, 0, 0] for d in (-.012, .012)]; print("щель дверей: z", _m[[0, 25, -1]].round(3)); K.surf("seal", np.stack(P, 1) * [s, 1, 1], out=np.array([0, 1., .0]))
