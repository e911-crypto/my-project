"""УАЗ Пикап: двери со стёклами, ручками и зеркалами, лобовое стекло, задняя стенка кабины. Линии — uaz_ln.py (снимки А и Б), неснятое помечено ОЦЕНКА."""
from uaz_body import *
def ccw(q): return q if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) > 0 else q[::-1]
def cl(q): return ccw(q[np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 1.5e-3])
def zy(P, r, d=.012): return cl(np.array(rp(P, r, d)) * [-1, 1])      # точки (z, y) → контур проекции борта
SEAL = [(-.006, -.010), (.006, -.010), (.006, .0005), (.0035, .0032), (-.0035, .0032), (-.006, .0005)]
WIN = {"f": zy([(-.050, 1.342), (.722, 1.352), (.690, 1.402), (.600, 1.505), (.490, 1.615), (.385, 1.715), (.305, 1.776), (.190, 1.793), (-.110, 1.794), (-.092, 1.594)], [.020, .012, .10, .2, .2, .2, .06, .2, .022, .3]),
       "r": zy([(-.170, 1.342), (-.225, 1.794), (-.935, 1.794), (-.957, 1.60), (-.968, 1.338)][::-1], [.022, .3, .022, .022, .022])}
tl_ = lin(.05, -.165, 1.826, 30); OUT = {"f": cl(poly(SD, lin(-.083, .808, .592), dF, dA, tl_, dM[::-1])), "r": cl(poly(SD, lin(-.778, -.083, .592), dM, lin(-.165, -.984, 1.826, 60), dR[::-1]))}
HND = {"f": (.193, -.063), "r": (-.743, -1.000)}
for k in "fr":
    nd("door_" + k + "l"); o = shrink(OUT[k], G * 2); h = WIN[k]; z0, z1 = HND[k]; zc_ = (z0 + z1) / 2 + .035
    cup = cl(np.array([(-zc_ + .056 * np.cos(a), 1.243 + .036 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 72, endpoint=False)]))      # выемка под пальцы за ручкой: гладкая чаша своей сеткой
    patch("body", o, [h, cup], SD, st=.013, fl=.030, flh=[.014, .0])
    u_ = np.linspace(1, 0.001, 18)[:, None]; Ca, Cb = -zc_ + (cup[None, :, 0] + zc_) * u_, 1.243 + (cup[None, :, 1] - 1.243) * u_; Cp = SD(Ca.ravel(), Cb.ravel()) - SD.n(Ca.ravel(), Cb.ravel()) * (.019 * step(.0, .75, 1 - u_ ** 1.6) * np.ones((1, 72))).ravel()[:, None]; K.surf("body", Cp.reshape(18, 72, 3), False, True, out=SD.n(np.array([-zc_]), np.array([1.243]))[0])
    patch("body", shrink(o, .001), [shrink(h, .004)], lift(SD, -.030), st=.04, fl=.0, back=True); patch("glass", shrink(h, -.004), [], lift(SD, -.012), st=.03, fl=0.)
    hc = np.concatenate([h, h[:1]]); sweep("seal", h, [(-.013, -.022), (.004, -.022), (.004, .0008), (.001, .0022), (-.010, -.0060), (-.013, -.0085)], SD)      # уплотнитель вокруг стекла
    b_ = h[(h[:, 1] < 1.356)]; b_ = b_[np.argsort(b_[:, 0])]; sweep("trim", b_, [(-.011, -.004), (.011, -.004), (.011, .004), (.006, .0068), (-.006, .0068), (-.011, .004)], SD, closed=False)
    sweep("seal", shrink(o, .012), [(-.006, .0), (.006, .0), (.004, .008), (-.004, .008)], lift(SD, lambda a, b: -.0385 + 0 * a))      # уплотнитель проёма
    # ручка: чёрная дуга с клавишей
    a = np.linspace(0, 1, 26); zz = z0 + (z1 - z0) * a; yy = 1.252 - .013 * a; S_ = SD(-zz, yy); n = SD.n(-zz, yy); hgt = .010 + .022 * np.sin(np.pi * np.clip(a, 0, 1)) ** .45; Pn = S_ + n * hgt[:, None]
    K.sweep("trim", Pn, [(-.0155, -.006), (.0155, -.006), (.0165, .001), (.012, .0075), (-.012, .0075), (-.0165, .001)], n, cr=60.)
    for e in (1, -2): K.rbox("trim", S_[e] + n[e] * .006, (.022, .030, .024), .006)
    if k == "f": c = SD(np.array([-.003]), np.array([1.090]))[0]; n0 = SD.n(np.array([-.003]), np.array([1.090]))[0]; K.lathe("chrome", [(0, .0), (.0125, 0), (.0125, .003), (.0105, .0045), (.004, .0045), (.0035, .0025), (0, .0025)][1:], c, n0, 32)
    # направляющая и треугольник зеркала
    if k == "f":
        sail = cl(np.array(rp([(.548, 1.350), (.716, 1.354), (.688, 1.402), (.600, 1.503), (.548, 1.556)], [.004, .012, .1, .1, .006], .010)) * [-1, 1]); patch("trim", shrink(sail, .001), [], lift(SD, -.002), st=.016, fl=.012); K.rbox("seal", SD(np.array([-.541]), np.array([1.455]))[0] - [.010, 0, 0], (.016, .215, .012), .003)
        # зеркало: кронштейн, корпус, стекло
        m0 = SD(np.array([-.640]), np.array([1.392]))[0]; mc = np.array([.985, 1.452, .672]); w_, h_, d_ = .196, .218, .105
        K.tube("trim", bend([m0 - [.01, 0, 0], m0 + [.035, .004, .008], mc + [-.085, -.052, .012]], .02, 6), np.linspace(.030, .024, len(bend([m0 - [.01, 0, 0], m0 + [.035, .004, .008], mc + [-.085, -.052, .012]], .02, 6))), 20)
        t = np.linspace(0, 2 * np.pi, 72, endpoint=False); sq = lambda a, e: np.sign(a) * np.abs(a) ** e; R = []
        for u in 1 - np.linspace(1, 0, 22) ** 1.7: s_ = (1 - u ** 2.6) ** .5; R.append(np.stack([mc[0] + w_ / 2 * (s_ * .999 + .001) * sq(np.cos(t), .42 + .58 * u ** 3) + .012 * u * -1, mc[1] + h_ / 2 * (s_ * .999 + .001) * sq(np.sin(t), .42 + .58 * u ** 3) + .004 * u, mc[2] - .010 + d_ * u * (1 - .10 * s_ * np.cos(t)) + 0 * t], 1))
        R = np.array(R); K.surf("body", R, False, True, out=mc + [0, 0, .03])
        E_ = lambda k_, z_: np.stack([mc[0] + w_ / 2 * k_ * sq(np.cos(t), .42), mc[1] + h_ / 2 * k_ * sq(np.sin(t), .42), mc[2] + z_ + 0 * t], 1)
        K.surf("trim", np.array([E_(1., -.010), E_(.985, -.016), E_(.94, -.016), E_(.925, -.008)]), False, True, N=np.broadcast_to([0, 0, -1.], (4, 72, 3))); K.surf("mirror", np.array([E_(.926, -.008), E_(.001, -.008)]), False, True, N=np.broadcast_to([0, 0, -1.], (2, 72, 3)))
mirror("door_fl", "door_fr"); mirror("door_rl", "door_rr")
# ---------- лобовое стекло
nd("glass_f"); FWG = front(U.cab); fc = lift(FWG, -.003); base = np.stack([np.linspace(0, .688, 40), np.full(40, 0.)], 1); _h = hood(base[:, 0], zr(base[:, 0])) - .014 - 1.371; base[:, 1] = 1.371 + (_h + np.hypot(_h, .008)) / 2 * step(.690, .600, base[:, 0]);      # низ стекла — у кромки капота: ниже неё стекло «стелилось» по капоту на 0,3 м вперёд
g2 = np.concatenate([base[1:], ws[1:, :2]]); g2 = g2[g2[:, 0] > 2e-3]; gw = np.concatenate([g2, (g2 * [-1, 1])[::-1]]); gw = cl(gw)
patch("glass", shrink(gw, .004), [], fc, st=.03, fl=0.); fri = cl(shrink(gw, .030)); _yl = np.array([min(q[1] for q in gw if abs(q[0] - v) < .05) for v in fri[:, 0]]); fri = np.stack([fri[:, 0], fri[:, 1] + .034 * np.clip(1 - (fri[:, 1] - _yl - .020) / .16, 0, 1) ** 2], 1)      # широкая чёрная полоса внизу стекла закрывает из салона оси щёток и решётку (IMG_2842)
patch("frit", shrink(gw, .004), [fri], lift(FWG, -.0085), st=.05, fl=0.); sweep("seal", gw, [(-.010, -.012), (.007, -.012), (.007, .0005), (.003, .0028), (-.006, .0022), (-.010, .0)], FWG)
# панель у стекла (решётка воздухозабора)
nd("cowl"); xs = np.linspace(-.715, .715, 110); za = zr(xs) - .003; A1 = np.stack([xs, hood(xs, za) - .016, za], 1); B1 = FWG(np.clip(xs, -.688, .688), np.interp(np.abs(xs), base[:, 0], base[:, 1]) - .002) + [0, -.004, .004]; B1[:, 0] = xs; v = np.linspace(0, 1, 9)[:, None, None]; Pc = A1 * (1 - v) + B1 * v; Pc[..., 1] -= .010 * np.sin(v[..., 0] * np.pi); K.surf("trim", Pc, out=(0, 0, 0)); K.surf("black", np.stack([A1 - [0, .0, 0], A1 - [0, .06, -.02]]), sgn=1); K.surf("black", np.stack([A1 - [0, .0, 0], A1 - [0, .06, -.02]]), sgn=-1)
# чёрный лоток под низом стекла: закрывает из кабины просвет между торпедо и моторным отсеком
_b = B1 + [0, -.004, -.012]; _t = np.stack([_b, _b + [0, -.075, -.015], _b + [0, -.125, -.135]]); K.surf("black", _t, sgn=1); K.surf("black", _t, sgn=-1)
for x0 in np.r_[np.arange(-.56, -.10, .022), np.arange(.12, .58, .022)]: q = np.array([[np.interp(x0, xs, Pc[int(round(j)), :, c]) for c in range(3)] for j in (2, 3, 4, 5, 6)]) + [0, .0015, 0]; K.sweep("black", q, [(-.006, -.001), (.006, -.001), (.006, .0006), (-.006, .0006)], (0, 1, .2))
# ---------- задняя стенка кабины с окном
nd("cab_rear"); cr = np.stack([CR[:, 0], CR[:, 1]], 1); cr = cr[cr[:, 0] > .02]; lowr = np.stack([np.linspace(.0, .87, 40), np.full(40, .60)], 1)[1:]; sdr = np.stack([np.linspace(.87, cr[0][0], 14), np.linspace(.60, cr[0][1], 14)], 1)[1:-1]
hf = np.concatenate([lowr, sdr, cr]); q = cl(np.concatenate([hf, (hf * [-1, 1])[::-1]])); wr = rr(-.560, 1.385, .560, 1.770, .060, .012)
RCr = lift(RC, lambda a, b: -.006 * step(.0, .02, sdf(st_(a, b), rib)) if False else 0 * a); patch("body", q, [wr], RC, st=.022, fl=.012, flh=.012)
patch("glass", shrink(wr, -.004), [], lift(RC, -.008), st=.04, fl=0.); sweep("seal", wr, [(-.014, -.018), (.008, -.018), (.008, .0010), (.003, .0045), (-.008, .0040), (-.014, .0)], RC)
for x in (-.19, .19): c = RC(np.array([x]), np.array([1.578]))[0]; K.rbox("seal", c + [0, 0, .004], (.016, .385, .012), .003)      # средняя сдвижная секция окна
