"""Проверка маршрутов людей столовой (canteen_life.gd) по карте свободного места rm_check: python3 rm_paths.py <dist.npy>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, rm_canteen as C
dt = np.load(sys.argv[1]); st = .05; x0 = C.X0 - .2; z0 = -8.0
T = [[-8.3, -3.5], [-8.3, .9], [-6, -3.5], [-6, .9], [-3.7, -3.5], [-3.7, .9], [-1.4, -3.5], [-1.4, .9], [-8.3, 4.35], [-6, 4.35], [-3.7, 4.35]]
def cl(a, b):
    n = max(2, int(np.hypot(b[0] - a[0], b[1] - a[1]) / .03)); m = (9, None)
    for t in np.linspace(0, 1, n):
        x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; i, j = int((z - z0) / st), int((x - x0) / st)
        if 0 <= i < dt.shape[0] and 0 <= j < dt.shape[1]: m = min(m, (float(dt[i, j]), (round(x, 2), round(z, 2))))
    return m
def way(name, pts, end_free=0):       # end_free — последние отрезки у мебели не считаются (подошёл вплотную)
    r = min(cl(a, b) for a, b in list(zip(pts, pts[1:]))[:len(pts) - 1 - end_free]); return name, r
LX = .34                              # линия очереди и раздачи
R = [way("вход→раздача", [(0, -7.5), (0, -5.4), (LX, -3.6), (LX, 2.25)]), way("очередь", [(LX, -3.6), (LX, -5.1), (LX - 2.25, -5.1)])]
def seat(tx, tz, sx):                 # (x сбоку от стула, z прохода между рядами)
    g = tx + (.82 if sx > 0 else -.82)
    if g < -9: g = -9.14
    return g, (2.62 if tz > 2 or (g < -9 and tz > 0) else -1.3)
SKIP = {(-8.3, .9, -.3, -1), (-8.3, 4.35, -.3, 1)}      # рядом стоит растение: посетители эти два места не занимают
for tx, tz in T:
    for sx in (-.3, .3):
        for cs in (-1, 1):
            if (tx, tz, sx, cs) in SKIP: continue
            g, az = seat(tx, tz, sx); pz = tz + cs * .62; n = "стол %.1f/%.1f место %+.1f/%+d" % (tx, tz, sx, cs); R.append(way("к: " + n, [(LX, 2.25), (LX - .25, az), (g, az), (g, pz)])); R.append(way("от: " + n, [(g, pz), (g, az), (-.1, az), (-.1, 2.62), (1.1, 3.4)]))
R.append(way("мойка→выход", [(1.1, 3.4), (-.1, 2.62), (-.2, -1.3), (0, -5.4), (0, -7.5)]))
K = {"плита1": (3.3, -1.6), "плита2": (5.1, -1.6), "плита3": (7, -1.6), "стол": (4.6, -4.9)}
def kw(a, b):
    p = [a]
    if a[1] > 0: p.append((3.2, -1.3)); a = p[-1]
    if (a[1] > -3.2) != (b[1] > -3.2): u = a[1] > -3.2; p += [(8.2, -1.4 if u else -4.9), (8.2, -4.9 if u else -1.4)]
    return p + [b]
R += [way("повар %s→%s" % (i, j), kw(a, b)) for i, a in {**K, "вход": (3.2, 1.6)}.items() for j, b in K.items() if i != j] + [way("Булбул", [(2.5, -1), (4.2, -1.6)]), way("Булбул вдоль раздачи", [(2.52, -3.4), (2.52, 1.4)]), way("Булбул плита→раздача", [(4.2, -1.6), (2.52, -1.45), (2.52, 1.2)]), way("Булбул плита→раздача", [(4.2, -1.6), (2.52, -1.45), (2.52, -3.0)])]
R.sort(key=lambda r: r[1][0]); print("маршрутов", len(R), "| ближе 0,20 м к мебели:", sum(r[1][0] < .2 for r in R), "| ближе 0,25 м:", sum(r[1][0] < .25 for r in R)); [print("  %.2f м  %s у %s" % (r[1][0], r[0], r[1][1])) for r in R[:14]]
