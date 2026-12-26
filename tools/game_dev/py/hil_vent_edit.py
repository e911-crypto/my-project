p="hil_in.py"; L=open(p).read().split("\n")
def at(s):
    i=[k for k,q in enumerate(L) if q.startswith(s)]; assert len(i)==1,(s,i); return i[0]
i=at("hood = lambda x: 1 - step(.165"); L[i]="hood = lambda x: 1 - step(.165, .214, abs(x - .385))"
i=at("XV0, XV1 = "); L[i]="XV0, XV1 = .166, -.202      # края выреза средних дефлекторов: по снимку — слева срез вдоль козырька приборов, справа сход на нет"
i=at("def yt(x)"); L[i]="def yt(x): return float(crvp(np.array([x]), [-.202, -.190, -.176, -.155, -.120, -.066, -.01, .06, .12, .160], [1.2455, 1.2505, 1.2580, 1.2660, 1.2755, 1.2820, 1.2850, 1.2870, 1.2878, 1.2878])[0])      # верх выреза"
i=at("def dsec(x)"); j=at("    A = np.array([(1.300"); a=L[j]; assert "max(t + .026 - .014 * v, 1.286)" in a
L[i+1]="    k = float(hood(x)); z = zf(x); s = float(step(.45, .84, abs(x))); v = e = 0.; t = 1.262"
i=at("K.surf(\"dash\", G_"); L[i]='''# вырез дефлекторов: торпедо цельное, кромка выреза — контур на поверхности с отгибом внутрь (морщин и щелей у концов нет)
from scipy.interpolate import RectBivariateSpline
_i0, _i1 = int(np.searchsorted(xs, -.232)), int(np.searchsorted(xs, .180)); _w = np.arange(260.); _f = (Z_[_i0:_i1] < .80) & (np.arange(260) > 40)
_j0 = int(min(np.argmax((Y_[i] < 1.3005) & (np.arange(260) > 60) & (Z_[i] < zf(xs[i]) + .075)) for i in range(_i0, _i1 + 1))); _j1 = int(max(np.argmax((Y_[i] < 1.2425) & (np.arange(260) > 60)) for i in range(_i0, _i1 + 1))); _h = float(np.linalg.norm(np.diff(G_[(_i0 + _i1) // 2, _j0:_j1], axis=0), axis=1).mean()); print("вырез: столбцы", _i0, _i1, "строки", _j0, _j1, "шаг %.4f" % _h)
_sp = [RectBivariateSpline(xs[_i0 - 6:_i1 + 7], _w[_j0 - 6:_j1 + 7], G_[_i0 - 6:_i1 + 7, _j0 - 6:_j1 + 7, c]) for c in range(3)]
def DV(a, b): a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); return np.stack([q.ev(a, b / _h) for q in _sp], -1)
def tv(x, y): w = np.linspace(_j0 - 2, _j1 + 2, 400); return float(np.interp(-y, -_sp[1].ev(np.full(400, x), w), w)) * _h
_b = np.array([(x, 1.2450) for x in np.linspace(XV1 + .003, .134, 90)]); _l = np.array([(.1395 + (.1610 - .1395) * q, 1.2475 + (1.2835 - 1.2475) * q) for q in np.linspace(0, 1, 14)]); _t = np.array([(x, yt(x)) for x in np.linspace(.157, XV1, 130)])
VO = smooth(np.concatenate([_b, _l, _t]), 1, .0022, True) if "closed" in smooth.__code__.co_varnames else np.concatenate([_b, _l, _t]); VP = np.array([(x, tv(x, y)) for x, y in VO])
_o = np.concatenate([[(xs[i], _j1 * _h) for i in range(_i0, _i1)], [(xs[_i1], j * _h) for j in range(_j1, _j0, -1)], [(xs[i], _j0 * _h) for i in range(_i1, _i0, -1)], [(xs[_i0], j * _h) for j in range(_j0, _j1)]])
def gput(i0, i1, j0, j1): P = G_[i0:i1 + 1, j0:j1 + 1]; a, b = P.shape[:2]; i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij"); q = (i * b + j).ravel(); F_ = np.concatenate([np.stack([q, q + b, q + b + 1], 1), np.stack([q, q + b + 1, q + 1], 1)]); V = P.reshape(-1, 3); N = ND[i0:i1 + 1, j0:j1 + 1].reshape(-1, 3); put("dash", V, N, fix(V, N, F_))
gput(0, len(xs) - 1, 0, _j0); gput(0, len(xs) - 1, _j1, 259); gput(0, _i0, _j0, _j1); gput(_i1, len(xs) - 1, _j0, _j1)
patch("dash", ccw(_o), [ccw(VP)], DV, st=.0055, fl=0., flh=.008, rnd=.0016)
_p, _n, _m, _ = frame(ccw(VP), DV); _q = _p - _n * .0078 + _m * -.0010 * -1; _q = np.concatenate([_q, _q[:1]]); _k = _q.copy(); _k[:, 2] = np.array([zf(x) for x in _k[:, 0]]) + .102; [K.surf("frit", np.stack([_q, _k], 0), sgn=g) for g in (1, -1)]      # канал за вырезом'''
i=at("# средние дефлекторы: ламели"); j=at("c, R = fr((-.004, 1.268, .738), 6)")
L[i:j]='''# средние дефлекторы: по одной широкой ламели с хромированным ползунком, за ней — вертикальные рёбра, посередине блок с часами и аварийной кнопкой
_yl = 1.2625
def xe_(y): return (.1395 + .0215 * (y - 1.2475) / .036, float(np.interp(-y, -np.array([yt(x) for x in np.linspace(XV1, -.05, 80)][::-1]), np.linspace(XV1, -.05, 80)[::-1])))      # края выреза на высоте y
for a, b in ((xe_(_yl)[0] - .0015, .0500), (-.0570, xe_(_yl)[1] + .0015)):
    X = np.linspace(a, b, 40); K.sweep("grille", np.stack([X, np.full(40, _yl), np.array([zf(x) for x in X]) + .070], 1), [(-.0135, -.0010), (-.0125, -.0021), (.012, -.0010), (.0135, 0), (.012, .0010), (-.0125, .0021), (-.0135, .0010)], (0, 1, 0), cr=50.)
for x in np.r_[np.arange(XV1 + .030, -.060, .0165), np.arange(.058, .146, .0165)]: h = yt(x) - .002 - 1.2455; K.rbox("btn", (x, 1.2455 + h / 2, zf(x) + .0925), (.0014, h, .017), .0005)
K.surf("frit", np.stack([np.stack([np.full(2, x), np.array([1.244, yt(x) + .001]), np.full(2, zf(x) + .1015)], 1) for x in np.linspace(XV1, XV0 - .004, 60)]), out=np.array([0, 1.26, 2.]))
for x in (-.108, .100): K.rbox("chrome", (x, _yl, zf(x) + .0565), (.028, .0062, .012), .0028)'''.split("\n")
open(p,"w").write("\n".join(L))
