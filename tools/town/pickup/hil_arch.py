import numpy as np
from hil_tri import *
def onx(c, uv, x): o, d = ray_px(c, np.array(uv, float)); t = (x - o[0]) / d[:, 0]; return o + d * t[:, None]
fl = lambda q: [(1920 - x, y) for x, y in q]
for k, z0, xs in (("арка перёд", 1.5425, lambda t: np.interp(t, [0, 25, 60, 110, 150, 180], [.90, .905, .930, .940, .925, .905])), ("арка зад", -1.5425, lambda t: np.interp(t, [0, 30, 70, 110, 150, 180], [.905, .940, .965, .960, .93, .90]))):
    for n, c, q in (("A", A, L[k][0]), ("B", B, fl(L[k][1]))):
        x = np.full(len(q), .93)
        for _ in range(4): P = np.concatenate([onx(c, [q[i]], x[i]) for i in range(len(q))]); t = np.degrees(np.arctan2(P[:, 1] - .376, P[:, 2] - z0)); x = xs(np.clip(t, 0, 180))
        r = np.hypot(P[:, 1] - .376, P[:, 2] - z0); i = np.argsort(t); print(k, n, " ".join("%.0f:%.3f" % (t[j], r[j]) for j in i))
from scipy.optimize import least_squares
from pcam import proj
def pair(n, cam, l, r, x0):
    s = least_squares(lambda v: np.concatenate([proj(cam, [v[0], v[1], v[2]]) - l, proj(cam, [-v[0], v[1], v[2]]) - r]), x0); print("%-22s x %.3f y %.3f z %.3f нев %.1f" % (n, *s.x, np.abs(s.fun).max()))
p1 = lambda x, y: np.array([x / 2.6, 440 + y / 2.6]); q2 = lambda x, y: np.array([400 + x / 2.4, 140 + y / 2.4]); f = lambda x, y: np.array([1920 - x, y])
g = [.4, .9, 2.4]
for n, a, b in (("решётка верх угол", (823, 235), (205, 188)), ("нижняя сетка угол", (790, 640), (130, 575)), ("нижняя сетка верх", (715, 540), (145, 490)), ("клык верх", (950, 215), (150, 178)), ("щель бампера", (768, 850), (110, 775)), ("щель бампера верх", (690, 785), (125, 730)), ("губа низ", (735, 865), (100, 800)), ("бампер ребро верх", (755, 712), (125, 645)), ("верх. сетка низ", (800, 340), (165, 290)), ("перемычка угол", (785, 435), (125, 380))): pair(n, A, p1(*a), p1(*b), g)
pair("стекло верх", A, q2(1447, 178), q2(615, 160), [.6, 1.7, .5]); pair("стекло низ", A, q2(1060, 605), q2(95, 545), [.7, 1.3, 1.1]); pair("капот задний угол", A, q2(1043, 615), q2(10, 572), [.75, 1.27, 1.3])
pair("заднее стекло верх", B, f(944, 107), f(690, 126), [.6, 1.7, -1.]); pair("заднее стекло низ", B, f(973, 231), f(649, 244), [.6, 1.4, -1.]); pair("борт откидной верх", B, f(437, 262), f(106, 278), [.65, 1.3, -2.65]); pair("стоп", B, f(303, 292), f(214, 300), [.2, 1.3, -2.65])
