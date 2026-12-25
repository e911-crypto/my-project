"""Общие детали помещений (вынесены из rm_canteen.py): таблички, ёмкости, смесители, розетки, окна, спецодежда, огнетушители.
Перед построением этажа задать уровень чистого пола: L.FL = …; таблички — L.SG (разметка атласа) и L.SM (имя материала атласа)."""
import math, random
import numpy as np
from rlib import *
PI = math.pi
FL = 0.0; SG = {}; SM = "sign"; rnd = random.Random(7)

def sign(R, key, pos, ry, frame="alu", lit=False, t=0.006, w=None):
    """Табличка из атласа: pos — центр на стене, ry — куда смотрит (0 → +z)."""
    u0, v0, u1, v1, W, H = SG[key]; k = (w or W) / W; W, H = W * k, H * k
    O = rot(0, ry); f = lambda x, y, z: O @ V(x, y, z) + V(*pos)
    if frame:
        R.box(frame, (W + 0.02, H + 0.02, t * 1.5), f(0, 0, t * 0.75), (0, ry, 0), 0.0015)
    z = (t * 1.5 if frame else 0.0) + 0.0012
    R.quad(SM + ("_lit" if lit else ""), f(-W / 2, -H / 2, z), f(W / 2, -H / 2, z), f(W / 2, H / 2, z), f(-W / 2, H / 2, z), ((u0, v1), (u1, v1), (u1, v0), (u0, v0)))

def sheet(R, mat, x0, x1, z0, z1, y0, y1, holes=(), b=0.002):
    """Плита с прямоугольными вырезами (столешница с мойкой, стеклом, гастроёмкостями)."""
    xs = sorted({x0, x1} | {q for h in holes for q in h[:2]})
    for a, c in zip(xs[:-1], xs[1:]):
        m = (a + c) / 2; z = z0
        for h0, h1 in sorted((h[2], h[3]) for h in holes if h[0] < m < h[1]) + [(z1, z1)]:
            if h0 > z + 1e-6: R.e(mat, a, c, y0, y1, z, h0, b if not holes else 0.0)
            z = max(z, h1)

def tub(R, mat, x0, x1, y0, y1, z0, z1, t=0.003, r=0.0):
    """Чаша/лоток открытым верхом."""
    R.e(mat, x0, x1, y0, y0 + t, z0, z1, 0); R.e(mat, x0, x0 + t, y0, y1, z0, z1, 0); R.e(mat, x1 - t, x1, y0, y1, z0, z1, 0); R.e(mat, x0, x1, y0, y1, z0, z0 + t, 0); R.e(mat, x0, x1, y0, y1, z1 - t, z1, 0)

def legs(R, x0, x1, z0, z1, y0, y1, w=0.04, mat="steel", foot=True):
    for x in (x0 + w / 2, x1 - w / 2):
        for z in (z0 + w / 2, z1 - w / 2):
            R.box(mat, (w, y1 - y0 - 0.03, w), (x, (y0 + y1 + 0.03) / 2, z), b=0.004)
            if foot: R.cyl("plastic_black", (x, y0, z), (x, y0 + 0.032, z), w * 0.42, 14)

def tap(R, x, y, z, ry, h=0.28, L=0.17, mat="chrome"):
    """Смеситель-гусак: стойка, излив, рычаг."""
    O = rot(0, ry); f = lambda a, b, c: tuple(O @ V(a, b, c) + V(x, y, z))
    R.cyl(mat, f(0, 0, 0), f(0, 0.012, 0), 0.027, 20); R.cyl(mat, f(0, 0.01, 0), f(0, 0.09, 0), 0.02, 20)
    R.tube(mat, [f(0, 0.08, 0), f(0, h, 0), f(0, h, L), f(0, h - 0.07, L)], 0.0105, 12, bend=0.075, bs=8); R.tube(mat, [f(0.018, 0.06, 0), f(0.05, 0.075, 0), f(0.095, 0.095, 0)], 0.006, 8)

def socket(R, pos, ry, n=2, sw=False):
    O = rot(0, ry); f = lambda a, b, c: O @ V(a, b, c) + V(*pos); w = 0.071 * n + 0.012
    R.box("plastic_white", (w, 0.083, 0.009), f(0, 0, 0.0045), (0, ry, 0), 0.003)
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.071
        if sw: R.box("plastic_white", (0.058, 0.06, 0.008), f(x, 0, 0.011), (0.045, ry, 0), 0.002)
        else:
            R.outs.append((R.stack[-1][0] @ f(x, 0, 0.004) + R.stack[-1][1], R.stack[-1][0] @ O @ V(0, 0, 1.0)))      # гнездо — для проводки (rm_wire)
            q = rot(0, ry) @ rot(PI / 2); R.stack.append((R.stack[-1][0] @ q, R.stack[-1][0] @ f(x, 0, 0.0095) + R.stack[-1][1]))
            R.lathe("plastic_white", [(0.027, 0.0), (0.027, 0.003), (0.0215, 0.003), (0.0205, -0.006), (0, -0.006)], seg=24)
            R.stack.pop()
            for s in (-1, 1): R.cyl("rubber", f(x + s * 0.0095, 0, 0.003), f(x + s * 0.0095, 0, 0.0042), 0.0026, 8)

def pot(R, x, y, z, r, h, lid=True, mat="steel_pot", a=0.0, liquid=None):
    t = 0.003; R.lathe(mat, [(0, 0), (r - 0.012, 0), (r - 0.003, 0.004), (r, 0.014), (r, h - 0.004), (r + 0.006, h), (r + 0.004, h + 0.003), (r - t, h), (r - t, 0.006), (0, 0.006)], (x, y, z), 40, uvk=None)
    for s in (0, PI):
        c, q = math.cos(a + s), math.sin(a + s); X, Zz = c, q; u, w = -q, c; d = min(0.05, r * 0.35); yy = y + h - 0.045
        P = [(x + X * r + u * d, yy, z + Zz * r + w * d), (x + X * (r + 0.035) + u * d, yy + 0.012, z + Zz * (r + 0.035) + w * d), (x + X * (r + 0.035) - u * d, yy + 0.012, z + Zz * (r + 0.035) - w * d), (x + X * r - u * d, yy, z + Zz * r - w * d)]
        R.tube(mat, P, 0.005, 8, bend=0.02)
    if lid:
        R.lathe(mat, [(r + 0.004, h + 0.003), (r + 0.007, h + 0.006), (r + 0.004, h + 0.009), (r * 0.9, h + 0.012), (r * 0.5, h + 0.024), (0, h + 0.03)], (x, y, z), 40); d = min(0.045, r * 0.3)
        R.tube(mat, [(x - d, y + h + 0.026, z), (x - d, y + h + 0.052, z), (x + d, y + h + 0.052, z), (x + d, y + h + 0.026, z)], 0.0055, 8, bend=0.014)
    elif liquid: R.lathe(liquid, [(r - 0.004, h * 0.8), (0, h * 0.8 + 0.0005)], (x, y, z), 40)

def plate(R, x, y, z, r=0.115, mat="ceramic", deep=0.022): R.lathe(mat, [(0, 0.002), (r * 0.5, 0.002), (r * 0.52, 0), (r * 0.6, 0), (r * 0.62, 0.003), (r * 0.8, deep * 0.55), (r, deep), (r, deep + 0.003), (r * 0.78, deep * 0.6 + 0.004), (r * 0.6, 0.0065), (0, 0.006)], (x, y, z), 36)

def bowl(R, x, y, z, r=0.085, h=0.05, mat="ceramic"): R.lathe(mat, [(0, 0.003), (r * 0.45, 0.003), (r * 0.47, 0), (r * 0.55, 0), (r * 0.6, 0.006), (r * 0.88, h * 0.5), (r, h), (r - 0.003, h + 0.002), (r * 0.83, h * 0.5), (r * 0.5, 0.009), (0, 0.007)], (x, y, z), 32)

def glass(R, x, y, z, r=0.034, h=0.1, fill=None, k=0.8):
    R.lathe("glass_ware", [(0, 0), (r * 0.82, 0), (r * 0.86, 0.003), (r, h), (r - 0.002, h), (r * 0.8, 0.008), (0, 0.007)], (x, y, z), 24)
    if fill: q = r * (0.8 + 0.18 * k) - 0.0015; R.lathe(fill, [(0, 0.008), (r * 0.79, 0.009), (q, h * k), (0, h * k)], (x, y, z), 20)

def win(R, ax, wall, sg, o, sill, blind=None, conv=False, rad=0):
    """Откосы, подоконник, рулонная штора, прибор отопления под окном; sg — куда смотрит комната по нормали."""
    u0, u1, v0, v1 = o; f = wall - sg * 0.05
    def W(m, a0, a1, y0, y1, n0, n1, b=0.002): (R.e(m, a0, a1, y0, y1, n0, n1, b) if ax == 'x' else R.e(m, n0, n1, y0, y1, a0, a1, b))
    R.item("откосы и подоконник окна", "wall")
    for a0, a1, y0, y1 in ((u0 - 0.045, u0 + 0.004, v0 - 0.02, v1 + 0.045), (u1 - 0.004, u1 + 0.045, v0 - 0.02, v1 + 0.045), (u0 + 0.004, u1 - 0.004, v1 - 0.004, v1 + 0.045)): W("pvc", a0, a1, y0, y1, f, wall + sg * 0.008)
    W("pvc", u0 - 0.06, u1 + 0.06, v0 - 0.02, v0 + 0.008, f, wall + sg * sill, 0.006)
    if blind:
        n = len(blind); w = (u1 - u0) / n
        for i, d in enumerate(blind):
            a0, a1 = u0 + i * w + 0.012, u0 + (i + 1) * w - 0.012; R.item("штора рулонная", "wall", False); W("powder_white", a0, a1, v1 - 0.075, v1 - 0.008, wall + sg * 0.0085, wall + sg * 0.075, 0.008); [W("powder_white", q, q + 0.03, v1 - 0.06, v1 + 0.03, wall + sg * 0.007, wall + sg * 0.02, 0.001) for q in (a0 + 0.05, a1 - 0.08)]; W("blind", a0 + 0.02, a1 - 0.02, v1 - d, v1 - 0.07, wall + sg * 0.04, wall + sg * 0.0406, 0); W("powder_white", a0 + 0.02, a1 - 0.02, v1 - d - 0.018, v1 - d, wall + sg * 0.035, wall + sg * 0.0456, 0.003)
            c = a1 - 0.012; P = lambda y, n_: (c, y, n_) if ax == 'x' else (n_, y, c); R.tube("plastic_white", [P(v1 - 0.06, wall + sg * 0.082), P(v1 - 0.95, wall + sg * 0.082), P(v1 - 0.95, wall + sg * 0.09), P(v1 - 0.06, wall + sg * 0.09)], 0.0016, 5)
    if conv:
        n = 2; w = (u1 - u0 - 0.3) / n
        for i in range(n):
            R.item("конвектор под окном", "wall"); a0, a1 = u0 + 0.12 + i * (w + 0.06), u0 + 0.12 + i * (w + 0.06) + w; y0, y1 = FL + 0.09, FL + 0.325; W("powder_white", a0, a1, y0, y1, wall + sg * 0.03, wall + sg * 0.115, 0.006)
            for k in range(int((a1 - a0) / 0.05) - 1): q = a0 + 0.04 + k * 0.05; W("plastic_grey", q, q + 0.034, y1 - 0.0012, y1 + 0.0006, wall + sg * 0.05, wall + sg * 0.095, 0.0004); W("plastic_grey", q, q + 0.034, y0 + 0.02, y0 + 0.045, wall + sg * 0.1145, wall + sg * 0.1156, 0.0004)
            for q in (a0 + 0.2, a1 - 0.2): W("powder_white", q - 0.015, q + 0.015, FL, y0 + 0.02, wall + sg * 0.055, wall + sg * 0.085)
    if rad: radiator(R, ax, wall, sg, (u0 + u1) / 2, rad)

def radiator(R, ax, wall, sg, c, rad, hh=0.57):
    """Секционный радиатор на стене: c — середина вдоль стены, rad — число секций."""
    def W(m, a0, a1, y0, y1, n0, n1, b=0.002): (R.e(m, a0, a1, y0, y1, n0, n1, b) if ax == 'x' else R.e(m, n0, n1, y0, y1, a0, a1, b))
    R.item("радиатор секционный", "wall"); w = 0.08; y0, y1 = FL + 0.12, FL + 0.12 + hh
    for i in range(rad):
        q = c + (i - (rad - 1) / 2) * w; W("powder_white", q - 0.036, q + 0.036, y0, y1, wall + sg * 0.035, wall + sg * 0.115, 0.014); W("powder_white", q - 0.026, q + 0.026, y0 + 0.05, y1 - 0.05, wall + sg * 0.112, wall + sg * 0.122, 0.006)
    for y in (y0 + 0.035, y1 - 0.035): P = [(c - rad * w / 2 - 0.16, y, wall + sg * 0.075), (c + rad * w / 2 + 0.02, y, wall + sg * 0.075)]; R.cyl("powder_white", *(P if ax == 'x' else [(p[2], p[1], p[0]) for p in P]), 0.0135, 12)
    for y in (y0 + 0.035, y1 - 0.035):
        q = c - rad * w / 2 - 0.16; P = [(q, y, wall + sg * 0.075), (q - 0.03 * (1 if y < (y0 + y1) / 2 else 2.2), y, wall + sg * 0.075), (q - 0.03 * (1 if y < (y0 + y1) / 2 else 2.2), FL, wall + sg * 0.075)]; R.tube("powder_white", P if ax == 'x' else [(p[2], p[1], p[0]) for p in P], 0.0125, 12, bend=0.03)
    q = c - rad * w / 2 - 0.09; W("chrome", q - 0.02, q + 0.02, y1 - 0.055, y1 - 0.015, wall + sg * 0.055, wall + sg * 0.095, 0.006); P = [(q, y1 - 0.035, wall + sg * 0.09), (q, y1 - 0.035, wall + sg * 0.15)]; R.cyl("plastic_white", *(P if ax == 'x' else [(p[2], p[1], p[0]) for p in P]), 0.021, 20)

def helmet(R, x, y, z, m, ry):
    P = [(0.0, 0.135), (0.05, 0.13), (0.09, 0.108), (0.113, 0.07), (0.12, 0.02), (0.122, 0.0)][::-1]; O = rot(0, ry)
    R.stack.append((R.stack[-1][0] @ O @ np.diag([1.18, 1, 0.95]), R.stack[-1][0] @ V(x, y, z) + R.stack[-1][1])); R.lathe(m, P, seg=36); R.lathe(m, [(0.121, 0.004), (0.136, -0.002), (0.137, 0.001), (0.121, 0.0085)], seg=36); R.lathe("plastic_black", [(0.117, 0.0), (0.115, 0.05), (0.0, 0.1)][::-1], seg=24)
    R.tube(m, [(-0.115, 0.055, 0), (-0.07, 0.127, 0), (0, 0.142, 0), (0.07, 0.127, 0), (0.115, 0.055, 0)], 0.011, 8, bend=0.05); R.stack.pop()
    R.box(m, (0.075, 0.006, 0.13), O @ V(0.158, 0.002, 0) + V(x, y, z), (0, ry, -0.12), 0.0028)

def jacket(R, x, y, z, ry, m, st=True, k=1.0):
    """Куртка на крючке/плечиках: верх — y; складки, рукава, световозвращающие полосы."""
    O = rot(0, ry); rings = [(0.0, 0.07, 0.045), (0.03, 0.1, 0.055), (0.055, 0.17, 0.06), (0.085, 0.215, 0.066), (0.16, 0.225, 0.08), (0.3, 0.222, 0.092), (0.45, 0.225, 0.1), (0.6, 0.235, 0.105), (0.72, 0.24, 0.108)]; n = 44; a = np.arange(n) / n * 2 * PI; ph = rnd.uniform(0, 6); ys = np.linspace(0, 0.72, 41); P = []
    w = np.interp(ys, [r[0] for r in rings], [r[1] for r in rings]); d = np.interp(ys, [r[0] for r in rings], [r[2] for r in rings])
    for i, yy in enumerate(ys): g = min(1, max(0, (yy - 0.08) * 3)); fo = 1 + g * (0.05 * np.sin(5 * a + ph + yy * 2) + 0.05 * np.sin(9 * a - ph * 2 + yy * 5) + 0.02 * np.sin(17 * a + yy * 23)); P.append(np.stack([w[i] * np.cos(a) * fo, np.full(n, -yy), d[i] * np.sin(a) * fo], 1))
    P = np.concatenate(P) * k; F = []; M = []
    for i in range(40): q = np.arange(n); j = (q + 1) % n; F.append(np.concatenate([np.stack([i * n + q, i * n + j, (i + 1) * n + q], 1), np.stack([i * n + j, (i + 1) * n + j, (i + 1) * n + q], 1)])); M.append(st and (0.36 < ys[i] < 0.405 or 0.52 < ys[i] < 0.565))
    A = np.concatenate(F); g = np.cross(P[A[:, 1]] - P[A[:, 0]], P[A[:, 2]] - P[A[:, 0]]); N = np.zeros_like(P); [np.add.at(N, A[:, q], g) for q in range(3)]; s = 1 if (N * P * V(1, 0, 1)).sum() > 0 else -1
    for fl, mm in ((False, m), (True, "reflective")):
        f = [F[i] for i in range(40) if M[i] == fl]
        if f: f = np.concatenate(f); R.add(mm, P @ O.T + V(x, y, z), N * s @ O.T, f if s > 0 else f[:, ::-1], P[:, [0, 1]] * 3)
    for sx in (-1, 1):
        q = [(sx * 0.2, -0.085, 0.0), (sx * 0.245, -0.17, 0.012), (sx * 0.262, -0.34, 0.03), (sx * 0.255, -0.5, 0.05), (sx * 0.25, -0.62, 0.062)]; Q = [tuple(O @ (V(*p) * k) + V(x, y, z)) for p in q]; R.tube(m, Q, 0.052 * k, 14, bend=0.06)
        if st: c = O @ (V(sx * 0.2575, -0.44, 0.042) * k) + V(x, y, z); e = O @ (V(sx * 0.255, -0.48, 0.047) * k) + V(x, y, z); R.cyl("reflective", tuple(c), tuple(e), 0.0535 * k, 14)

def ext(R, x, z, ry, name="огнетушитель ОП-5 на подставке"):
    R.item(name); O = rot(0, ry); f = lambda a, b, c: tuple(O @ V(a, b, c) + V(x, FL, z)); R.box("paint_red", (0.2, 0.012, 0.2), f(0, 0.006, 0), (0, ry, 0), 0.004)
    for s in (-1, 1): R.box("paint_red", (0.012, 0.13, 0.19), f(s * 0.094, 0.07, 0), (0, ry, 0), 0.004)
    R.lathe("paint_red", [(0, 0.014), (0.07, 0.014), (0.077, 0.022), (0.078, 0.36), (0.07, 0.4), (0.045, 0.425), (0.02, 0.432), (0.02, 0.445)], f(0, 0, 0), 32); R.cyl("chrome", f(0, 0.44, 0), f(0, 0.475, 0), 0.018, 16); R.box("chrome", (0.03, 0.028, 0.05), f(0, 0.48, 0), (0, ry, 0), 0.005); R.box("plastic_black", (0.022, 0.012, 0.13), f(0, 0.488, 0.05), (0, ry, 0), 0.004); R.box("plastic_black", (0.022, 0.012, 0.14), f(0, 0.515, 0.05), (-0.18, ry, 0), 0.004)
    R.cyl("chrome", f(0.018, 0.47, 0), f(0.036, 0.47, 0), 0.016, 16); R.tube("rubber", [f(-0.015, 0.47, 0), f(-0.09, 0.45, 0), f(-0.098, 0.3, 0.01), f(-0.096, 0.16, 0.02)], 0.0085, 10, bend=0.05); R.cyl("plastic_black", f(-0.096, 0.17, 0.02), f(-0.096, 0.09, 0.02), 0.011, 12, 0.015)
    u0, v0, u1, v1, W, H = SG["ext_label"]; n = 9; A = np.linspace(-1.05, 1.05, n); P = []; N = []; U = []
    for y, vv in ((0.14, v1), (0.33, v0)):
        for a in A: d = V(math.sin(a), 0, math.cos(a)); P.append(O @ (d * 0.0787 + V(0, y, 0)) + V(x, FL, z)); N.append(O @ d); U.append((u0 + (u1 - u0) * (a / 2.1 + 0.5), vv))
    R.add(SM, P, N, [q for i in range(n - 1) for q in ((i, i + 1, i + n), (i + 1, i + n + 1, i + n))], U)


# ---- потолок: светильник 600×600, кассетный кондиционер, решётка, извещатель, громкоговоритель, камера; y — низ подвесного потолка
def grid_ceil(R, x0, x1, z0, z1, y, gx, gz, name):
    """Подвесной потолок 600×600: плиты и направляющие; gx, gz — начало сетки."""
    R.item("потолок " + name, "arch"); R.e("ceil_tile", x0, x1, y, y + 0.015, z0, z1, 0); R.item("каркас потолка " + name, "arch")
    for i in range(int((x1 - gx) / 0.6) + 1):
        if gx + i * 0.6 > x0 + 0.03 and gx + i * 0.6 < x1 - 0.03: R.e("tbar", gx + i * 0.6 - 0.012, gx + i * 0.6 + 0.012, y - 0.003, y + 0.001, z0, z1, 0)
    for j in range(int((z1 - gz) / 0.6) + 1):
        if gz + j * 0.6 > z0 + 0.03 and gz + j * 0.6 < z1 - 0.03: R.e("tbar", x0, x1, y - 0.0027, y + 0.001, gz + j * 0.6 - 0.012, gz + j * 0.6 + 0.012, 0)
    for (a, b, c, d) in ((x0, x1, z0, z0 + 0.022), (x0, x1, z1 - 0.022, z1), (x0, x0 + 0.022, z0, z1), (x1 - 0.022, x1, z0, z1)): R.e("tbar", a, b, y - 0.004, y + 0.001, c, d, 0)
def lamp600(R, x, z, y, LAMPS):
    R.item("светильник %.1f %.1f %.1f" % (x, y, z), "ceil", False); sheet(R, "powder_white", x - 0.2975, x + 0.2975, z - 0.2975, z + 0.2975, y - 0.009, y - 0.0005, [(x - 0.279, x + 0.279, z - 0.279, z + 0.279)])
    R.e("lamp", x - 0.279, x + 0.279, y - 0.006, y - 0.0015, z - 0.279, z + 0.279, 0); LAMPS.append((x, y - 0.02, z))
def cassette(R, x, z, y):
    R.item("кондиционер кассетный", "ceil", False); y -= 0.004; R.box("plastic_white", (0.95, 0.03, 0.95), (x, y - 0.015, z), b=0.012); R.box("plastic_white", (0.5, 0.012, 0.5), (x, y - 0.036, z), b=0.004)
    for k in range(14): R.box("plastic_grey", (0.44, 0.004, 0.012), (x, y - 0.043, z - 0.2 + k * 0.031), b=0.001)
    for a in range(4): O = rot(0, a * PI / 2); R.box("plastic_black", (0.6, 0.004, 0.05), O @ V(0, 0, 0.36) + V(x, y - 0.0305, z), (0, a * PI / 2, 0), 0.001); R.box("plastic_white", (0.6, 0.004, 0.048), O @ V(0, 0, 0.352) + V(x, y - 0.043, z), (0.55, a * PI / 2, 0), 0.0015)
def diffuser(R, x, z, y, name="решётка вентиляции"):
    R.item(name, "ceil", False); y -= 0.0045; sheet(R, "powder_white", x - 0.295, x + 0.295, z - 0.295, z + 0.295, y - 0.004, y + 0.001, [(x - 0.24, x + 0.24, z - 0.24, z + 0.24)]); R.e("plastic_black", x - 0.24, x + 0.24, y - 0.001, y, z - 0.24, z + 0.24, 0)
    for k in range(4):
        h = 0.225 - k * 0.055
        for a in range(4): R.box("powder_white", (h * 2, 0.002, 0.042), rot(0, a * PI / 2) @ V(0, 0, h - 0.012) + V(x, y - 0.012, z), (0.6, a * PI / 2, 0), 0.0008)
def detector(R, x, z, y):
    R.item("извещатель дымовой", "ceil", False); R.lathe("plastic_white", [(0, -0.048), (0.026, -0.047), (0.03, -0.034), (0.046, -0.03), (0.05, -0.014), (0.052, -0.002), (0.052, 0)], (x, y, z), 28); R.cyl("led_red", (x + 0.036, y - 0.0335, z), (x + 0.036, y - 0.031, z), 0.0022, 8)
def speaker(R, x, z, y):
    R.item("громкоговоритель оповещения", "ceil", False); R.lathe("powder_white", [(0, -0.012), (0.08, -0.01), (0.098, -0.004), (0.1, 0)], (x, y, z), 32); [R.lathe("plastic_grey", [(0.074 - q * 0.015, -0.0118), (0.0705 - q * 0.015, -0.0123)], (x, y - 0.0003, z), 28) for q in range(5)]
def dome(R, x, z, y):
    R.item("камера купольная", "ceil", False); R.lathe("plastic_white", [(0.03, -0.045), (0.052, -0.035), (0.058, -0.012), (0.06, 0)], (x, y - 0.0035, z), 28); R.lathe("plastic_black", [(0, -0.075), (0.02, -0.07), (0.036, -0.055), (0.04, -0.04)], (x, y - 0.0035, z), 24)

# ---- перегородка из двух слоёв (разная отделка сторон), наличники, плинтус с разрывами
def part(R, ax, n0, n1, a0, a1, y0, y1, mA, mB, ops=()):
    m = (n0 + n1) / 2; R.wall(mA, ax, n0, m, a0, a1, y0, y1, ops); R.wall(mB, ax, m, n1, a0, a1, y0, y1, ops)
def casing(R, ax, faces, u0, u1, v0, v1, mat="pvc", w=0.06, t=0.012):
    """Наличники: faces — [(плоскость стены, направление наружу)…]."""
    R.item("наличники двери", "wall")
    for n, sg in faces:
        a, b = sorted((n, n + sg * t)); W = lambda p, q, y0, y1: (R.e(mat, p, q, y0, y1, a, b, 0.003) if ax == 'x' else R.e(mat, a, b, y0, y1, p, q, 0.003)); W(u0 - w, u0, v0, v1); W(u1, u1 + w, v0, v1); W(u0 - w, u1 + w, v1, v1 + w)
def skirt(R, mat, ax, n, sg, a0, a1, y, gaps=(), h=0.08, t=0.011):
    seg = [(a0, a1)]
    for g0, g1 in gaps: seg = [q for (p, r) in seg for q in ((p, min(r, g0)), (max(p, g1), r)) if q[1] - q[0] > 0.01]
    n0, n1 = sorted((n, n + sg * t))
    for p, r in seg: (R.e(mat, p, r, y, y + h, n0, n1, 0.002) if ax == 'x' else R.e(mat, n0, n1, y, y + h, p, r, 0.002))
class at:
    """Своя система координат внутри предмета: with at(R, точка, матрица или угол)."""
    def __init__(s, R, p, M=0.0): s.R = R; s.p = V(*p); s.M = M if isinstance(M, np.ndarray) else rot(0, M)
    def __enter__(s): A, t = s.R.stack[-1]; s.R.stack.append((A @ s.M, A @ s.p + t)); return s
    def __exit__(s, *a): s.R.stack.pop()
def folded(R, m, w, d, h, y=0.0, a=0.0, n=3, seed=0):
    """Сложенная ткань (полотенце, простыня) w × d, высота h, низ на y: n слоёв, спереди и сзади округлые сгибы, верх чуть прогнут."""
    r = np.random.default_rng(seed); th = h / n; k = 7; nx = 9; ca, sa = math.cos(a), math.sin(a)
    for i in range(n):
        dd = d * (1 - 0.012 * i) * r.uniform(0.985, 1.0); ww = w * r.uniform(0.985, 1.0); z0 = r.uniform(-1, 1) * 0.003; rr = th * 0.485; t = np.linspace(-math.pi / 2, math.pi / 2, k); zf = dd / 2 - rr
        mid = np.linspace(-1, 1, 7)[1:-1]; pz = np.concatenate([zf + rr * np.cos(t), zf * -mid, -zf - rr * np.cos(t), zf * mid]); py = np.concatenate([rr * np.sin(t), np.full(5, rr), -rr * np.sin(t), np.full(5, -rr)]); nz = np.concatenate([np.cos(t), np.zeros(5), -np.cos(t), np.zeros(5)]); ny = np.concatenate([np.sin(t), np.ones(5), -np.sin(t), -np.ones(5)]); c = len(pz)
        x = np.linspace(-1, 1, nx); P = np.zeros((nx, c, 3)); sag = 0.05 * th * np.cos(x * 1.4) * (1 if i == n - 1 else 0); P[..., 0] = (x * ww / 2)[:, None]; P[..., 1] = y + th * (i + 0.5) + py[None] - sag[:, None] * (py > 0)[None]; P[..., 2] = z0 + pz[None] + 0.0012 * np.sin(x * 5 + i * 2)[:, None]; N = np.zeros_like(P); N[..., 1] = ny; N[..., 2] = nz
        P = P.reshape(-1, 3); N = N.reshape(-1, 3); O = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]); g, j = np.meshgrid(np.arange(nx - 1), np.arange(c), indexing='ij'); g = g.ravel(); j = j.ravel(); q = (j + 1) % c; A, B, C_, D = g * c + j, g * c + q, (g + 1) * c + j, (g + 1) * c + q; F = np.concatenate([np.stack([A, B, C_], 1), np.stack([B, D, C_], 1)])
        f0 = F[0]; cr = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if (cr * N[F[:, 0]]).sum() > 0 else F[:, ::-1]; UV = np.stack([P[:, 0], P[:, 2] + P[:, 1]], 1); R.add(m, P @ O.T, N @ O.T, F, UV)
        for e, s in ((0, -1), (nx - 1, 1)):                                     # торцы слоёв
            q0 = P[e * c:(e + 1) * c]; cc = np.vstack([q0, q0.mean(0)]); idx = np.arange(c); f = np.stack([idx, (idx + 1) % c, np.full(c, c)], 1); cr = np.cross(cc[f[:, 1]] - cc[f[:, 0]], cc[f[:, 2]] - cc[f[:, 0]]); f = f if cr[:, 0].sum() * s > 0 else f[:, ::-1]; R.add(m, cc @ O.T, np.tile([[s, 0, 0]], (c + 1, 1)) @ O.T, f, np.stack([cc[:, 2], cc[:, 1]], 1))
