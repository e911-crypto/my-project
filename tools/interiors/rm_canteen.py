"""Столовая 20×12: обстановка зала, линии раздачи и кухни (rlib). Размеры — метры, оси модели здания; пол y = 0,315.
Поток: вход → крючки и полка для касок → умывальники → подносы → раздача → касса → столы → приём посуды → бак → гардероб → выход."""
import math, sys, os, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rlib import *
PI = math.pi
FL, CE = 0.315, 3.40
X0, X1, Z0, Z1 = -9.84, 1.985, -5.84, 5.84      # зал (в чистоте)
K0, K1 = 2.135, 9.84                            # кухня
VF = [(-9.4, -5.8, 0.7, 3.3), (-5.4, -1.8, 0.7, 3.3)]; KF = [(3.2, 4.8, 1.4, 2.8), (6.2, 7.8, 1.4, 2.8)]
VE = [(-4.8, -0.6, 0.7, 3.3), (0.6, 4.8, 0.7, 3.3)]; WB = [(-8.5, -6.5, 1.2, 2.8), (-4.5, -2.5, 1.2, 2.8)]; KB = [(7.8, 9.0, 1.6, 2.6)]
KE = [(-3.5, -2.0, 1.4, 2.8), (1.0, 2.5, 1.4, 2.8)]
SERV = (-3.6, 2.6, 1.2, 2.3); DISH = (2.9, 3.85, 1.2, 2.05); KDOOR = (4.0, 5.0, FL, 2.4); ENT = (-0.9, 0.9, 0.3, 2.5); SDOOR = (5.4, 6.6, 0.3, 2.4)
TABLES = [(tx, tz) for tx in (-8.3, -6.0, -3.7, -1.4) for tz in (-3.5, 0.9)] + [(tx, 4.35) for tx in (-8.3, -6.0, -3.7)]
SCANS = ["SchoolChair_01", "wall_clock", "plastic_crate_02", "plastic_container", "cardboard_box_01", "russian_food_cans_01", "potted_plant_02", "pachira_aquatica_01", "all_purpose_cleaner",
         "multi_cleaner_5_litre", "plastic_broom", "dustpan", "yellow_onion", "food_apple_01", "sweet_potato", "lemon", "wooden_spoon", "wooden_cutting_board", "wicker_basket_01", "WetFloorSign_01"]
LAMPS = []; GRID = (X0 + 0.2125, Z0 + 0.24); KGRID = (K0 + 0.2525, Z0 + 0.24)
SG = {}                                           # таблички: имя → (u0, v0, u1, v1, ш, в) — заполняет signs

def sign(R, key, pos, ry, frame="alu", lit=False, t=0.006, w=None):
    """Табличка из атласа: pos — центр на стене, ry — куда смотрит (0 → +z)."""
    u0, v0, u1, v1, W, H = SG[key]; k = (w or W) / W; W, H = W * k, H * k
    O = rot(0, ry); f = lambda x, y, z: O @ V(x, y, z) + V(*pos)
    if frame:
        R.box(frame, (W + 0.02, H + 0.02, t * 1.5), f(0, 0, t * 0.75), (0, ry, 0), 0.0015)
    z = t * 1.5 + 0.0012
    R.quad("sign_lit" if lit else "sign", f(-W / 2, -H / 2, z), f(W / 2, -H / 2, z), f(W / 2, H / 2, z), f(-W / 2, H / 2, z), ((u0, v1), (u1, v1), (u1, v0), (u0, v0)))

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

def chair(R, S, x, z, ry, tint=None): R.scan(S, "SchoolChair_01", (x, FL + 0.0016, z), ry, 0.9, tint=tint)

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

def ladle(R, x, y, z, ry, mat="steel_pot", L=0.36):
    O = rot(0, ry); f = lambda a, b, c: tuple(O @ V(a, b, c) + V(x, y, z)); R.lathe(mat, [(0, 0), (0.03, 0.006), (0.045, 0.028), (0.047, 0.04), (0.044, 0.04), (0.028, 0.009), (0, 0.003)], (x, y, z), 20)
    R.tube(mat, [f(0.046, 0.036, 0), f(0.055, 0.12, 0), f(0.055 + L * 0.35, 0.12 + L * 0.8, 0), f(0.02 + L * 0.35, 0.14 + L * 0.8, 0)], 0.0045, 6, bend=0.02)

def plate(R, x, y, z, r=0.115, mat="ceramic", deep=0.022): R.lathe(mat, [(0, 0.002), (r * 0.5, 0.002), (r * 0.52, 0), (r * 0.6, 0), (r * 0.62, 0.003), (r * 0.8, deep * 0.55), (r, deep), (r, deep + 0.003), (r * 0.78, deep * 0.6 + 0.004), (r * 0.6, 0.0065), (0, 0.006)], (x, y, z), 36)
def bowl(R, x, y, z, r=0.085, h=0.05, mat="ceramic"): R.lathe(mat, [(0, 0.003), (r * 0.45, 0.003), (r * 0.47, 0), (r * 0.55, 0), (r * 0.6, 0.006), (r * 0.88, h * 0.5), (r, h), (r - 0.003, h + 0.002), (r * 0.83, h * 0.5), (r * 0.5, 0.009), (0, 0.007)], (x, y, z), 32)
def glass(R, x, y, z, r=0.034, h=0.1, fill=None, k=0.8):
    R.lathe("glass_ware", [(0, 0), (r * 0.82, 0), (r * 0.86, 0.003), (r, h), (r - 0.002, h), (r * 0.8, 0.008), (0, 0.007)], (x, y, z), 24)
    if fill: q = r * (0.8 + 0.18 * k) - 0.0015; R.lathe(fill, [(0, 0.008), (r * 0.79, 0.009), (q, h * k), (0, h * k)], (x, y, z), 20)

# ------------------------------------------------------------------ еда
def heap(rnd, x0, x1, z0, z1, y, amp, a=22, b=14, edge=0.25):
    """Горка: высоты по сетке, к краям ёмкости ниже."""
    u = np.linspace(-1, 1, a); v = np.linspace(-1, 1, b); U, W = np.meshgrid(u, v, indexing='ij'); H = (1 - np.abs(U) ** 3) * (1 - np.abs(W) ** 3)
    n = sum(np.sin(U * f + rnd.uniform(0, 6)) * np.cos(W * g + rnd.uniform(0, 6)) for f, g in ((3, 2), (7, 5), (11, 9), (5, 13))) * 0.08; return y + amp * (edge + (1 - edge) * H + n)
def scatter(R, rnd, mat, x0, x1, z0, z1, H, n, shape, size, tilt=0.5, var=0.25, lift=0.0):
    a, b = H.shape; u = rnd.rand(n); v = rnd.rand(n); i = np.minimum((u * (a - 1)).astype(int), a - 2); j = np.minimum((v * (b - 1)).astype(int), b - 2); y = H[i, j] + rnd.rand(n) * lift
    P, N, F = shape; k = np.array(size)[None] * (1 + (rnd.rand(n, 3) - 0.5) * 2 * var); pos = np.stack([x0 + (x1 - x0) * u, y, z0 + (z1 - z0) * v], 1); s0 = R.cur["n"]
    R.soup(mat, P, N, F, pos, rrot(rnd, n, tilt), k); R.cur["UV"][-1] = np.repeat(np.stack([rnd.rand(n), rnd.rand(n)], 1), len(P), 0)
I0, I1, I2 = ico(0), ico(1), ico(2)
CB = (BV * 0.999, np.sign(BV) / math.sqrt(3) * 0.35 + BN * 0.65, BF)
def gn(R, x0, x1, z0, z1, y, d=0.065): 
    """Гастроёмкость с бортиком (верх бортика — y)."""
    tub(R, "steel_pot", x0, x1, y - d, y, z0, z1, 0.0015); sheet(R, "steel_pot", x0 - 0.012, x1 + 0.012, z0 - 0.012, z1 + 0.012, y, y + 0.0022, [(x0 + 0.001, x1 - 0.001, z0 + 0.001, z1 - 0.001)])
def food(R, rnd, kind, x0, x1, z0, z1, y):
    A = (x0, x1, z0, z1); q = 0.02; B = (x0 + q, x1 - q, z0 + q, z1 - q)
    if kind in ("rice", "buck", "pea"):
        H = heap(rnd, *A, y - 0.03, 0.035); R.grid("food_" + kind, H - 0.004, x0 + 0.002, x1 - 0.002, z0 + 0.002, z1 - 0.002)
        n, sh, sz = {"rice": (2600, I0, (0.0036, 0.0013, 0.0014)), "buck": (2400, I0, (0.0024, 0.002, 0.0021)), "pea": (900, I1, (0.0042,) * 3)}[kind]; scatter(R, rnd, "food_" + kind, *B, H, n, sh, sz, 3, 0.2, 0.003)
    elif kind == "puree":
        a, b = 60, 40; H = heap(rnd, *A, y - 0.03, 0.035, a, b); u = np.arange(a)[:, None]; v = np.arange(b)[None]; H = H + 0.0035 * np.abs(np.sin(u * 0.33 + 1.6 * np.sin(v * 0.2))) ** 0.6; R.grid("food_puree", H, x0 + 0.002, x1 - 0.002, z0 + 0.002, z1 - 0.002); scatter(R, rnd, "food_herb", *B, H, 60, I0, (0.003, 0.0006, 0.0014), 0.4, 0.4, 0.001)
    elif kind == "pasta":
        H = heap(rnd, *A, y - 0.035, 0.035); R.grid("food_pasta", H - 0.01, x0 + 0.002, x1 - 0.002, z0 + 0.002, z1 - 0.002); P, N, F = I1; T = Room().item("t"); T.tube("a", [(-1, 0, 0), (-0.4, 0.05, 0.02), (0.4, 0.05, 0.02), (1, 0, 0)], 0.17, 8); c = T.cur
        scatter(R, rnd, "food_pasta", *B, H, 330, (c["P"][0], c["N"][0], c["F"][0]), (0.021, 0.021, 0.021), 0.6, 0.12, 0.008)
    elif kind in ("cutlet", "chicken"):
        P, N, F = ico(3); nx, nz = (4, 3) if kind == "cutlet" else (4, 2); R.e("food_sauce", x0 + 0.002, x1 - 0.002, y - 0.055, y - 0.048, z0 + 0.002, z1 - 0.002, 0)
        for i in range(nx):
            for j in range(nz):
                w = rnd.rand(6) * 6; Q = P * (1 + 0.05 * np.sin(P[:, :1] * 9 + w[0]) * np.sin(P[:, 1:2] * 8 + w[1]) + 0.045 * np.sin(P[:, 2:3] * 21 + w[2]) * np.sin(P[:, :1] * 19 + w[3]))
                s = np.array((0.05, 0.017, 0.031) if kind == "cutlet" else (0.056, 0.026, 0.05)) * rnd.uniform(0.92, 1.08)
                if kind == "chicken": Q = Q * np.stack([1 + 0 * Q[:, 0], 1 + 0 * Q[:, 0], 1 - 0.38 * Q[:, 0]], 1)
                Q = Q * s; O = rot(rnd.uniform(-0.12, 0.12), rnd.uniform(-0.3, 0.3), rnd.uniform(-0.25, 0.25)); Q = Q @ O.T; fn = np.zeros_like(Q); g = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); [np.add.at(fn, F[:, k], g) for k in range(3)]
                R.add("food_" + kind, Q + V(x0 + (x1 - x0) * (i + 0.5) / nx, y - 0.034, z0 + (z1 - z0) * (j + 0.5) / nz), fn, F, np.full((len(Q), 2), rnd.rand()))
        scatter(R, rnd, "food_herb", *B, np.full((8, 8), y - 0.013), 40, I0, (0.003, 0.0006, 0.0014), 0.4, 0.4, 0.002)
    elif kind in ("salad", "vinegret", "cabbage"):
        H = heap(rnd, *A, y - 0.03, 0.03); mix = {"salad": [("food_tomato", 60, I1, (0.012, 0.007, 0.01)), ("food_cucumber", 110, CB, (0.009, 0.002, 0.009)), ("food_leaf", 130, CB, (0.013, 0.0009, 0.009)), ("food_onionw", 60, CB, (0.012, 0.0012, 0.0016))],
            "vinegret": [("food_beet", 260, CB, (0.005,) * 3), ("food_potato", 90, CB, (0.005,) * 3), ("food_carrot", 80, CB, (0.0045,) * 3), ("food_pea", 90, I1, (0.004,) * 3)], "cabbage": [("food_cabbage", 520, CB, (0.02, 0.0012, 0.0018)), ("food_carrot", 160, CB, (0.013, 0.001, 0.0011)), ("food_herb", 30, I0, (0.003, 0.0006, 0.0014))]}[kind]
        R.grid(mix[0][0], H - 0.008, x0 + 0.002, x1 - 0.002, z0 + 0.002, z1 - 0.002)
        for m, n, sh, sz in mix: scatter(R, rnd, m, *B, H, int(n * (x1 - x0) * (z1 - z0) / 0.045), sh, sz, 0.7, 0.25, 0.008)
def soup_top(R, rnd, x, y, z, r, kind):
    R.lathe("food_" + kind, [(r, 0), (0, 0.0004)], (x, y, z), 40); n = 70; a = rnd.rand(n) * 6.283; q = r * 0.93 * np.sqrt(rnd.rand(n)); pos = np.stack([x + q * np.cos(a), np.full(n, y - 0.001), z + q * np.sin(a)], 1)
    for m, k, sh, sz in (("food_potato", 24, CB, (0.007,) * 3), ("food_carrot", 22, CB, (0.006, 0.004, 0.006)), ("food_herb", 24, I0, (0.0035, 0.0006, 0.0018))):
        R.soup(m, *sh, pos[:k], rrot(rnd, k, 0.3), np.tile(np.array(sz), (k, 1)) * (0.8 + 0.4 * rnd.rand(k, 1))); pos = pos[k:]
def bread(R, rnd, x, y, z, ry, dark=False, w=0.1, t=0.011):
    """Ломоть хлеба: мякиш и корка по контуру."""
    a = np.linspace(0, PI, 13); pts = [(-w / 2 * 0.94, 0), *[(-w / 2 * math.cos(q) * (1.0 + 0.06 * math.sin(2 * q) ** 2), 0.055 + 0.042 * math.sin(q)) for q in a], (w / 2 * 0.94, 0)]; O = rot(rnd.uniform(-0.05, 0.05), ry, 0); m = "food_rye" if dark else "food_bread"
    P = np.array([(p[0], 0, p[1] - 0.045) for p in pts]); n = len(P)
    for h, s in ((t, 1), (0, -1)):
        Q = np.vstack([P, P.mean(0)]) + V(0, h, 0); k = np.arange(n); f = np.stack([k, (k + 1) % n, np.full(n, n)], 1); fn = np.cross(Q[f[0, 1]] - Q[f[0, 0]], Q[f[0, 2]] - Q[f[0, 0]])[1]; R.add(m, Q @ O.T + V(x, y, z), np.tile(V(0, s, 0), (n + 1, 1)) @ O.T, f if fn * s > 0 else f[:, ::-1], Q[:, [0, 2]] * 8)
    A = np.vstack([P, P + V(0, t, 0)]); c = P.mean(0); N = A - c; N[:, 1] = 0; k = np.arange(n); j = (k + 1) % n; f = np.concatenate([np.stack([k, j, k + n], 1), np.stack([j, j + n, k + n], 1)]); g = np.cross(A[f[0, 1]] - A[f[0, 0]], A[f[0, 2]] - A[f[0, 0]]) @ N[0]; R.add("food_crust", A @ O.T + V(x, y, z), N @ O.T, f if g > 0 else f[:, ::-1])

def tray(R, x, y, z, ry=0.0, mat="plastic_tray", L=0.46, W=0.34):
    """Поднос: дно, скруглённый бортик."""
    O = rot(0, ry); rr = 0.045
    def ring(l, w, r, h):
        out = []
        for (sx, sz, a0) in ((1, 1, 0), (-1, 1, PI / 2), (-1, -1, PI), (1, -1, 1.5 * PI)):
            for q in np.linspace(0, PI / 2, 6): out.append((sx * (l / 2 - r) + r * math.cos(a0 + q), h, sz * (w / 2 - r) + r * math.sin(a0 + q)))
        return np.array(out)
    rs = [ring(L - 0.05, W - 0.05, rr, 0.0), ring(L - 0.012, W - 0.012, rr, 0.018), ring(L, W, rr, 0.02), ring(L, W, rr, 0.0225), ring(L - 0.014, W - 0.014, rr, 0.0205), ring(L - 0.053, W - 0.053, rr, 0.003)]; n = len(rs[0]); P = np.vstack(rs + [[V(0, 0.0, 0)], [V(0, 0.003, 0)]]); k = np.arange(n); j = (k + 1) % n; F = []
    for i in range(5): F += [np.stack([i * n + k, (i + 1) * n + k, i * n + j], 1), np.stack([i * n + j, (i + 1) * n + k, (i + 1) * n + j], 1)]
    F += [np.stack([k, j, np.full(n, 6 * n)], 1), np.stack([5 * n + j, 5 * n + k, np.full(n, 6 * n + 1)], 1)]; F = np.concatenate(F); g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.zeros_like(P); [np.add.at(N, F[:, q], g) for q in range(3)]
    R.add(mat, P @ O.T + V(x, y, z), N @ O.T, F)
def fork(R, x, y, z, ry, spoon=False):
    O = rot(0, ry); f = lambda a, b, c: tuple(O @ V(a, b, c) + V(x, y, z))
    if spoon: P, N, F = I2; Q = P * V(0.021, 0.0035, 0.015); R.add("chrome", (Q + V(0.075, 0.004, 0)) @ O.T + V(x, y, z), (N / V(0.021, 0.0035, 0.015)) @ O.T, F)
    else:
        R.box("chrome", (0.026, 0.0016, 0.022), f(0.062, 0.003, 0), (0, ry, 0), 0.0006)
        for i in range(4): R.box("chrome", (0.035, 0.0015, 0.003), f(0.09, 0.003, (i - 1.5) * 0.0062), (0, ry, 0), 0.0005)
    R.box("chrome", (0.13, 0.0017, 0.008), f(-0.01, 0.0025, 0), (0, ry, 0.012), 0.0007); R.box("chrome", (0.05, 0.0019, 0.014), f(-0.075, 0.0018, 0), (0, ry, 0), 0.0008)

# ------------------------------------------------------------------ отделка
def shell(R):
    b = 0
    R.item("пол зала", "arch"); R.e("floor_hall", X0, 2.06, 0.295, FL, Z0, Z1, b); R.e("floor_hall", -1.48, 1.48, 0.295, FL, -7.88, Z0, b)
    R.item("пол кухни", "arch"); R.e("floor_kit", 2.06, K1, 0.295, FL, Z0, Z1, b)
    R.item("потолок зала", "arch"); R.e("ceil_tile", X0, X1, CE, CE + 0.015, Z0, Z1, b); R.item("потолок кухни", "arch"); R.e("ceil_tile", K0, K1, CE, CE + 0.015, Z0, Z1, b)
    R.item("тамбур: стены и потолок", "arch"); R.e("paint_white", -1.48, 1.48, 2.8, 2.815, -7.88, -6.0, b)
    for s in (-1, 1): R.wall("paint_white", 'z', s * 1.47, s * 1.48, -7.88, -6.0, FL, 2.8, [(-7.75, -6.25, 0.9, 2.6)])
    R.wall("paint_white", 'x', -7.88, -7.87, -1.47, 1.47, FL, 2.8, [ENT]); R.wall("paint_white", 'x', -6.01, -6.0, -1.47, 1.47, FL, 2.8, [ENT])
    R.item("стены зала", "arch"); R.wall("paint_white", 'x', Z0 - 0.01, Z0, X0, X1, FL, CE, VF + [ENT]); R.wall("paint_sage", 'x', Z1, Z1 + 0.01, X0, X1, FL, CE, WB); R.wall("paint_white", 'z', X0 - 0.01, X0, Z0, Z1, FL, CE, VE)
    R.wall("paint_white", 'z', X1, 2.06, Z0, Z1, FL, CE, [SERV, DISH, KDOOR])
    R.item("стены кухни", "arch"); ye = 2.115
    for (m, y0, y1) in (("tile_white", FL, ye), ("paint_kit", ye, CE)):
        R.wall(m, 'x', Z0 - 0.01, Z0, K0, K1, y0, y1, KF); R.wall(m, 'x', Z1, Z1 + 0.01, K0, K1, y0, y1, KB + [SDOOR]); R.wall(m, 'z', K1, K1 + 0.01, Z0, Z1, y0, y1, KE); R.wall(m, 'z', 2.06, K0, Z0, Z1, y0, y1, [SERV, DISH, KDOOR])
    # плинтусы: зал — той же плиткой 80 мм, кухня — плиткой 80 мм
    R.item("плинтусы", "arch"); h = FL + 0.08
    for a, c in ((X0, -0.96), (0.96, X1)): R.e("skirt", a, c, FL, h, Z0, Z0 + 0.009, 0.002)
    R.e("skirt", X0, X1, FL, h, Z1 - 0.009, Z1, 0.002); R.e("skirt", X0, X0 + 0.009, FL, h, Z0 + 0.009, Z1 - 0.009, 0.002)
    for a, c in ((Z0 + 0.009, KDOOR[0] - 0.06), (KDOOR[1] + 0.06, Z1 - 0.009)): R.e("skirt", X1 - 0.009, X1, FL, h, a, c, 0.002); R.e("skirt_kit", K0, K0 + 0.009, FL, h, a, c, 0.002)
    R.e("skirt_kit", K0 + .009, K1, FL, h, Z0, Z0 + 0.009, 0.002); R.e("skirt_kit", K1 - 0.009, K1, FL, h, Z0 + .009, Z1 - .009, 0.002)
    for a, c in ((K0 + .009, SDOOR[0] - 0.06), (SDOOR[1] + 0.06, K1)): R.e("skirt_kit", a, c, FL, h, Z1 - 0.009, Z1, 0.002)
    # подвесной потолок 600×600: направляющие и пристенный уголок
    R.item("каркас потолка", "arch")
    for (gx, gz, a0, a1) in ((*GRID, X0, X1), (*KGRID, K0, K1)):
        n = int((a1 - gx) / 0.6) + 1
        for i in range(n): R.e("tbar", gx + i * 0.6 - 0.012, gx + i * 0.6 + 0.012, CE - 0.003, CE + 0.001, Z0, Z1, 0)
        for j in range(int((Z1 - gz) / 0.6) + 1): R.e("tbar", a0, a1, CE - 0.0027, CE + 0.001, gz + j * 0.6 - 0.012, gz + j * 0.6 + 0.012, 0)
        for (x0, x1, z0, z1) in ((a0, a1, Z0, Z0 + 0.022), (a0, a1, Z1 - 0.022, Z1), (a0, a0 + 0.022, Z0, Z1), (a1 - 0.022, a1, Z0, Z1)): R.e("tbar", x0, x1, CE - 0.004, CE + 0.001, z0, z1, 0)

def cell(g, i, j): return g[0] + (i + 0.5) * 0.6, g[1] + (j + 0.5) * 0.6
def ceiling(R):
    def lamp(g, i, j):
        x, z = cell(g, i, j); R.item("светильник %.1f %.1f" % (x, z), "ceil", False)
        sheet(R, "powder_white", x - 0.2975, x + 0.2975, z - 0.2975, z + 0.2975, CE - 0.009, CE - 0.0005, [(x - 0.279, x + 0.279, z - 0.279, z + 0.279)]); R.e("lamp", x - 0.279, x + 0.279, CE - 0.006, CE - 0.0015, z - 0.279, z + 0.279, 0); LAMPS.append((x, CE - 0.02, z))
    for i in (1, 5, 9, 13, 17):
        for j in (2, 7, 12, 17): lamp(GRID, i, j)
    for i in (1, 6, 10):
        for j in (1, 9, 13, 17): lamp(KGRID, i, j)
    lamp(KGRID, 10, 5)
    def cas(g, i, j):                      # кассетный кондиционер 950×950
        x, z = g[0] + i * 0.6, g[1] + j * 0.6; R.item("кондиционер кассетный", "ceil", False); y = CE - 0.004; R.box("plastic_white", (0.95, 0.03, 0.95), (x, y - 0.015, z), b=0.012); R.box("plastic_white", (0.5, 0.012, 0.5), (x, y - 0.036, z), b=0.004)
        for k in range(14): R.box("plastic_grey", (0.44, 0.004, 0.012), (x, y - 0.043, z - 0.2 + k * 0.031), b=0.001)
        for a in range(4): O = rot(0, a * PI / 2); R.box("plastic_black", (0.6, 0.004, 0.05), O @ V(0, 0, 0.36) + V(x, y - 0.0305, z), (0, a * PI / 2, 0), 0.001); R.box("plastic_white", (0.6, 0.004, 0.048), O @ V(0, 0, 0.352) + V(x, y - 0.043, z), (0.55, a * PI / 2, 0), 0.0015)
    cas(GRID, 7, 10); cas(GRID, 16, 10)
    def diff(g, i, j, name="решётка вентиляции"):
        x, z = cell(g, i, j); R.item(name, "ceil", False); y = CE - 0.0045; sheet(R, "powder_white", x - 0.295, x + 0.295, z - 0.295, z + 0.295, y - 0.004, y + 0.001, [(x - 0.24, x + 0.24, z - 0.24, z + 0.24)]); R.e("plastic_black", x - 0.24, x + 0.24, y - 0.001, y, z - 0.24, z + 0.24, 0)
        for k in range(4):
            h = 0.225 - k * 0.055
            for a in range(4): R.box("powder_white", (h * 2, 0.002, 0.042), rot(0, a * PI / 2) @ V(0, 0, h - 0.012) + V(x, y - 0.012, z), (0.6, a * PI / 2, 0), 0.0008)
    for i, j in ((3, 4), (11, 4), (3, 15), (11, 15)): diff(GRID, i, j)
    for i, j in ((3, 11), (8, 16)): diff(KGRID, i, j)
    def det(g, i, j):
        x, z = cell(g, i, j); R.item("извещатель дымовой", "ceil", False); y = CE; R.lathe("plastic_white", [(0, -0.048), (0.026, -0.047), (0.03, -0.034), (0.046, -0.03), (0.05, -0.014), (0.052, -0.002), (0.052, 0)], (x, y, z), 28)
        R.cyl("led_red", (x + 0.036, y - 0.0335, z), (x + 0.036, y - 0.031, z), 0.0022, 8)
    for i, j in ((3, 9), (11, 9), (18, 9), (7, 2), (15, 2), (7, 17), (15, 17)): det(GRID, i, j)
    for i, j in ((3, 14), (9, 11)): det(KGRID, i, j)
    for i, j in ((9, 4), (9, 15)):
        x, z = cell(GRID, i, j); R.item("громкоговоритель оповещения", "ceil", False); R.lathe("powder_white", [(0, -0.012), (0.08, -0.01), (0.098, -0.004), (0.1, 0)], (x, CE, z), 32)
        for q in range(5): R.lathe("plastic_grey", [(0.074 - q * 0.015, -0.0118), (0.0705 - q * 0.015, -0.0123)], (x, CE - 0.0003, z), 28)
    for x, z in ((1.3, 5.2), (-9.3, -1.2)):
        R.item("камера купольная", "ceil", False); R.lathe("plastic_white", [(0.03, -0.045), (0.052, -0.035), (0.058, -0.012), (0.06, 0)], (x, CE - 0.004, z), 28); R.lathe("plastic_black", [(0, -0.075), (0.02, -0.07), (0.036, -0.055), (0.04, -0.04)], (x, CE - 0.004, z), 24)

def windows(R):
    def win(ax, wall, sg, o, sill, blind=None, conv=False, rad=0):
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
        if rad:
            R.item("радиатор секционный", "wall"); c = (u0 + u1) / 2; w = 0.08; y0, y1 = FL + 0.12, FL + 0.69
            for i in range(rad):
                q = c + (i - (rad - 1) / 2) * w; W("powder_white", q - 0.036, q + 0.036, y0, y1, wall + sg * 0.035, wall + sg * 0.115, 0.014); W("powder_white", q - 0.026, q + 0.026, y0 + 0.05, y1 - 0.05, wall + sg * 0.112, wall + sg * 0.122, 0.006)
            for y in (y0 + 0.035, y1 - 0.035): P = [(c - rad * w / 2 - 0.16, y, wall + sg * 0.075), (c + rad * w / 2 + 0.02, y, wall + sg * 0.075)]; R.cyl("powder_white", *(P if ax == 'x' else [(p[2], p[1], p[0]) for p in P]), 0.0135, 12)
            for y in (y0 + 0.035, y1 - 0.035):
                q = c - rad * w / 2 - 0.16; P = [(q, y, wall + sg * 0.075), (q - 0.03 * (1 if y < 1 else 2.2), y, wall + sg * 0.075), (q - 0.03 * (1 if y < 1 else 2.2), FL, wall + sg * 0.075)]; R.tube("powder_white", P, 0.0125, 12, bend=0.03)
            q = c - rad * w / 2 - 0.09; W("chrome", q - 0.02, q + 0.02, y1 - 0.055, y1 - 0.015, wall + sg * 0.055, wall + sg * 0.095, 0.006); P = [(q, y1 - 0.035, wall + sg * 0.09), (q, y1 - 0.035, wall + sg * 0.15)]; R.cyl("plastic_white", *P, 0.021, 20)
    win('x', Z0, 1, VF[0], 0.2, (0.55, 0.95, 0.4), True); win('x', Z0, 1, VF[1], 0.2, (0.4, 0.4, 0.75), True); win('z', X0, 1, VE[0], 0.2, (0.62, 0.62, 1.05), True); win('z', X0, 1, VE[1], 0.2, (0.5, 0.85, 0.5), True)
    win('x', Z1, -1, WB[0], 0.22, None, False, 14); win('x', Z1, -1, WB[1], 0.22, None, False, 14)
    for o in KF: win('x', Z0, 1, o, 0.03, (0.35,))
    for o in KB: win('x', Z1, -1, o, 0.03, (0.3,))
    for o in KE: win('z', K1, -1, o, 0.03, (0.35,))

def trims(R):
    """Наличники, обрамление окон раздачи и приёма посуды, угловые накладки, отбойная доска."""
    R.item("обрамление проёмов перегородки", "wall")
    for (u0, u1, y0, y1) in (SERV, DISH):
        for x0, x1 in ((X1 - 0.012, X1), (K0, K0 + 0.012)):
            R.e("steel", x0, x1, y1, y1 + 0.05, u0 - 0.05, u1 + 0.05); R.e("steel", x0, x1, y0 - (0 if u0 < 0 else 0.05), y1, u0 - 0.05, u0); R.e("steel", x0, x1, y0 - (0 if u0 < 0 else 0.05), y1, u1, u1 + 0.05)
        R.e("steel", X1, K0, y1 - 0.003, y1, u0, u1, 0); R.e("steel", X1, K0, y0, y1 - 0.003, u0, u0 + 0.003, 0); R.e("steel", X1, K0, y0, y1 - 0.003, u1 - 0.003, u1, 0)
    for (u0, u1, y0, y1) in (SERV, DISH): R.e("steel", X1 - 0.006, K0 + 0.004, y0, y0 + 0.003, u0, u1, 0.001)      # сплошной лист поверх кладки проёма
    R.item("наличники двери на кухню", "wall")
    for x0, x1 in ((X1 - 0.014, X1), (K0, K0 + 0.014)):
        for a, c in ((3.94, 4.0), (5.0, 5.06)): R.e("pvc", x0, x1, FL, 2.4, a, c, 0.004)
        R.e("pvc", x0, x1, 2.4, 2.46, 3.94, 5.06, 0.004)
    R.item("наличники выходов", "wall")
    for a, c in ((-0.96, -0.9), (0.9, 0.96)): R.e("alu_dark", a, c, FL, 2.5, Z0, Z0 + 0.012)
    R.e("alu_dark", -0.96, 0.96, 2.5, 2.56, Z0, Z0 + 0.012)
    for a, c in ((5.34, 5.4), (6.6, 6.66)): R.e("alu_dark", a, c, FL, 2.4, Z1 - 0.012, Z1)
    R.e("alu_dark", 5.34, 6.66, 2.4, 2.46, Z1 - 0.012, Z1)
    R.item("отбойная доска", "wall"); y0, y1 = FL + 0.74, FL + 0.88
    for a, c in ((X0, -8.62), (-6.38, -4.62), (-2.38, X1)): R.e("oak_x", a, c, y0, y1, Z1 - 0.018, Z1, 0.004)
    R.item("уголки защитные", "wall")
    for z in (KDOOR[1] + 0.06,): pass
    # разметка электрики: выключатели у входов, розетки
    R.item("выключатели и розетки", "wall", False)
    socket(R, (-1.06, 1.25, Z0), 0, 3, True); socket(R, (X1, 1.25, 5.24), -PI / 2, 2, True); socket(R, (K0, 1.25, 3.62 + 1.6), PI / 2, 2, True); socket(R, (6.78, 1.52, Z1), PI, 2, True)
    for x in (-9.4, -5.4, -1.2, 1.55): socket(R, (x, FL + 0.32, Z1), PI, 2)
    socket(R, (X0, FL + 0.32, 0.1), PI / 2, 2); socket(R, (X0, FL + 0.9, -5.35), PI / 2, 1); socket(R, (1.2, 2.62, Z1), PI, 2)
    for x in (2.8, 5.0, 5.9, 8.2): socket(R, (x, 1.36, Z0), 0, 2)
    for z in (-1.22, -0.47, 0.42): socket(R, (K1, 2.45, z), -PI / 2, 1)

def tables(R, S, rnd):
    for i, (tx, tz) in enumerate(TABLES):
        R.item("стол обеденный %d" % (i + 1)); yt = FL + 0.75; dz = 0.0
        R.box("oak_x", (1.2, 0.026, 0.8), (tx, yt - 0.013, tz), b=0.004); R.box("plastic_black", (1.2025, 0.02, 0.8025), (tx, yt - 0.0135, tz), b=0.002)
        for sx in (-1, 1):
            x = tx + sx * 0.5
            for sz in (-1, 1): R.box("powder_black", (0.04, 0.7, 0.04), (x, FL + 0.362, tz + sz * 0.295), b=0.004); R.cyl("plastic_black", (x, FL, tz + sz * 0.295), (x, FL + 0.014, tz + sz * 0.295), 0.018, 14)
            R.box("powder_black", (0.04, 0.03, 0.55), (x, yt - 0.041, tz), b=0.003)
        for sz in (-1, 1): R.box("powder_black", (0.96, 0.03, 0.025), (tx, yt - 0.041, tz + sz * 0.295), b=0.003)
        a = rnd.uniform(-0.25, 0.25); R.item("салфетница и специи %d" % (i + 1), "furn", False); O = rot(0, a); f = lambda x, y, z: O @ V(x, y, z) + V(tx, yt, tz)
        for s in (-1, 1): R.box("chrome", (0.11, 0.075, 0.0016), f(-0.03, 0.0385, s * 0.022), (0, a, 0), 0.0006)
        R.box("chrome", (0.11, 0.0016, 0.05), f(-0.03, 0.0008, 0), (0, a, 0), 0.0006)
        for k in range(9): R.box("paper", (0.1 + rnd.uniform(-0.004, 0.004), 0.092 + rnd.uniform(-0.003, 0.006), 0.0024), f(-0.03 + rnd.uniform(-0.002, 0.002), 0.048, -0.016 + k * 0.004), (0, a, 0), 0.0005)
        for k, (dx, m) in enumerate(((0.075, "food_salt"), (0.125, "food_pepper"))):
            p = f(dx, 0, 0.012 * (k * 2 - 1)); R.lathe("glass_ware", [(0, 0), (0.02, 0), (0.0215, 0.003), (0.018, 0.05), (0.0165, 0.055)], p, 18); R.lathe("chrome", [(0.0178, 0.053), (0.0182, 0.056), (0.0178, 0.066), (0.012, 0.074), (0, 0.0755)], p, 18); R.lathe(m, [(0, 0.002), (0.0185, 0.003), (0.0172, 0.036), (0, 0.037)], p, 14)
    k = 0
    for (tx, tz) in TABLES:
        for cx in (-0.3, 0.3):
            for cs in (-1, 1):
                k += 1; R.item("стул %d" % k); j = lambda q: rnd.uniform(-q, q); chair(R, S, tx + cx + j(0.012), tz + cs * (0.62 + rnd.uniform(0, 0.02)), (0 if cs < 0 else PI) + j(0.05), ["", "b", "c"][rnd.randrange(3)] or None)

def entry(R, S, rnd):
    R.item("придверный грязезащитный ковёр (тамбур)", "furn", False)
    for i in range(46): R.box("alu" if i % 2 else "rubber_mat", (1.6, 0.003 if i % 2 else 0.004, 0.0335), (0, FL + (0.0015 if i % 2 else 0.002), -7.72 + i * 0.0342), b=0.0008)
    R.item("ковёр у входа", "furn", False); R.box("carpet", (1.7, 0.004, 1.0), (0, FL + 0.002, -5.18), b=0.001)
    # крючки и полка для касок у входа: простенок слева, угол справа
    for (x0, x1, n) in ((-1.76, -1.14, 5), (1.08, 1.92, 6)):
        R.item("вешалка настенная с полкой для касок", "wall"); R.e("oak_x", x0, x1, 1.86, 1.98, Z0, Z0 + 0.02, 0.003)
        for i in range(n):
            x = x0 + (i + 0.5) * (x1 - x0) / n; R.tube("chrome", [(x, 1.93, Z0 + 0.018), (x, 1.93, Z0 + 0.06), (x, 1.965, Z0 + 0.085)], 0.0055, 8, bend=0.02); R.tube("chrome", [(x, 1.9, Z0 + 0.018), (x, 1.885, Z0 + 0.045), (x, 1.91, Z0 + 0.06)], 0.005, 8, bend=0.015); R.cyl("chrome", (x, 1.965, Z0 + 0.085), (x, 1.972, Z0 + 0.088), 0.009, 12)
        for z in (0.03, 0.1, 0.17, 0.24, 0.3): R.cyl("chrome", (x0, 2.12, Z0 + z), (x1, 2.12, Z0 + z), 0.006, 10)
        for x in (x0 + 0.05, x1 - 0.05): R.box("powder_black", (0.016, 0.02, 0.31), (x, 2.104, Z0 + 0.155), b=0.002); R.box("powder_black", (0.016, 0.16, 0.012), (x, 2.04, Z0 + 0.006), b=0.002)
    def helmet(x, y, z, m, ry):
        P = [(0.0, 0.135), (0.05, 0.13), (0.09, 0.108), (0.113, 0.07), (0.12, 0.02), (0.122, 0.0)][::-1]; O = rot(0, ry)
        R.stack.append((R.stack[-1][0] @ O @ np.diag([1.18, 1, 0.95]), R.stack[-1][0] @ V(x, y, z) + R.stack[-1][1])); R.lathe(m, P, seg=36); R.lathe(m, [(0.121, 0.004), (0.136, -0.002), (0.137, 0.001), (0.121, 0.0085)], seg=36); R.lathe("plastic_black", [(0.117, 0.0), (0.115, 0.05), (0.0, 0.1)][::-1], seg=24)
        R.tube(m, [(-0.115, 0.055, 0), (-0.07, 0.127, 0), (0, 0.142, 0), (0.07, 0.127, 0), (0.115, 0.055, 0)], 0.011, 8, bend=0.05); R.stack.pop()
        R.box(m, (0.075, 0.006, 0.13), O @ V(0.158, 0.002, 0) + V(x, y, z), (0, ry, -0.12), 0.0028)
    R.item("каски на полке", "wall", False); helmet(-1.6, 2.1285, Z0 + 0.165, "plastic_orange", PI / 2 * -1); helmet(-1.31, 2.1285, Z0 + 0.165, "plastic_white", -1.4); helmet(1.28, 2.1285, Z0 + 0.165, "plastic_orange", -1.7); helmet(1.72, 2.1285, Z0 + 0.165, "plastic_orange", -1.5)
    def jacket(x, y, z, ry, m, st=True, k=1.0):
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
    R.item("куртки у входа", "wall", False); jacket(-1.45, 1.945, Z0 + 0.12, 0, "fabric_orange"); jacket(1.5, 1.945, Z0 + 0.12, 0, "fabric_navy")
    # гардероб: напольная вешалка у дальней стены прямо напротив входа
    R.item("гардероб: стойка-вешалка"); x0, x1, z = -2.3, -0.3, 5.52
    for x in (x0, x1):
        R.box("powder_black", (0.035, 0.03, 0.5), (x, FL + 0.03, z), b=0.004); R.box("powder_black", (0.035, 1.78, 0.035), (x, FL + 0.92, z), b=0.004)
        for s in (-1, 1): R.cyl("plastic_black", (x, FL, z + s * 0.23), (x, FL + 0.018, z + s * 0.23), 0.017, 12)
    R.cyl("chrome", (x0, FL + 1.62, z), (x1, FL + 1.62, z), 0.0145, 16)
    for s in (-0.16, -0.055, 0.055, 0.16): R.cyl("chrome", (x0 - 0.01, FL + 1.8, z + s), (x1 + 0.01, FL + 1.8, z + s), 0.008, 10)
    for x in (x0, x1): R.box("powder_black", (0.03, 0.02, 0.36), (x, FL + 1.79, z), b=0.003)
    for s in (-0.1, 0.1): R.cyl("powder_black", (x0, FL + 0.16, z + s), (x1, FL + 0.16, z + s), 0.009, 10)
    R.item("одежда в гардеробе", "furn", False); cols = ["fabric_navy", "fabric_orange", "fabric_navy", "fabric_grey", "fabric_orange", "fabric_green", "fabric_navy"]
    for i in range(12):
        x = x0 + 0.13 + i * 0.158; y = FL + 1.62; R.tube("chrome", [(x, y - 0.002, z + 0.018), (x, y + 0.019, z + 0.0), (x, y - 0.002, z - 0.018), (x, y - 0.04, z)], 0.0018, 6, bend=0.012); a = PI / 2 + rnd.uniform(-0.12, 0.12)
        O = rot(0, a); R.tube("plastic_black", [tuple(O @ V(-0.2, -0.095, 0) + V(x, y, z)), tuple(O @ V(0, -0.038, 0) + V(x, y, z)), tuple(O @ V(0.2, -0.095, 0) + V(x, y, z))], 0.0055, 8, bend=0.05)
        if i in (1, 2, 4, 5, 8, 9, 11): jacket(x, y - 0.045, z, a, cols[i % 7], cols[i % 7] in ("fabric_orange", "fabric_navy"), 0.93)
    R.item("каски в гардеробе", "furn", False)
    for x, m in ((-2.05, "plastic_orange"), (-1.66, "plastic_white"), (-0.95, "plastic_orange"), (-0.6, "plastic_orange")): helmet(x, FL + 1.8085, z, m, rnd.uniform(-0.6, 0.6) - PI / 2)
    # умывальники у входа, на перегородке: столешница, две чаши, смесители, сифоны, зеркало, мыло, полотенца, урна
    R.item("умывальники", "wall"); xb, xf, z0, z1, yt = X1, X1 - 0.5, -5.5, -4.0, FL + 0.86; hs = [(xf + 0.1, xb - 0.12, c - 0.2, c + 0.2) for c in (-5.12, -4.38)]
    sheet(R, "stone_white", xf, xb, z0, z1, yt - 0.03, yt, hs); R.e("stone_white", xf, xf + 0.02, yt - 0.13, yt - 0.03, z0, z1); [R.e("stone_white", xf + 0.02, xb, yt - 0.13, yt - 0.03, a, a + 0.02) for a in (z0, z1 - 0.02)]; R.e("stone_white", xb - 0.015, xb, yt, yt + 0.07, z0, z1)
    for h in hs:
        tub(R, "ceramic", h[0] - 0.006, h[1] + 0.006, yt - 0.145, yt - 0.002, h[2] - 0.006, h[3] + 0.006, 0.006); cx, cz = (h[0] + h[1]) / 2, (h[2] + h[3]) / 2; R.lathe("chrome", [(0.024, 0.0), (0.024, 0.002), (0.017, 0.003), (0, 0.0012)], (cx, yt - 0.139, cz), 20); tap(R, xb - 0.055, yt, cz, -PI / 2, 0.15, 0.15)
        R.cyl("chrome", (cx, yt - 0.29, cz), (cx, yt - 0.14, cz), 0.016, 14); R.cyl("chrome", (cx, yt - 0.39, cz), (cx, yt - 0.27, cz), 0.032, 20); R.tube("chrome", [(cx + 0.02, yt - 0.3, cz), (xb - 0.004, yt - 0.3, cz)], 0.0155, 12); R.cyl("chrome", (xb - 0.008, yt - 0.3, cz), (xb, yt - 0.3, cz), 0.032, 20)
        for s in (-1, 1): R.tube("steel_pot", [(xb - 0.055, yt - 0.03, cz + s * 0.012), (xb - 0.055, yt - 0.2, cz + s * 0.03), (xb - 0.03, yt - 0.34, cz + s * 0.09), (xb - 0.01, yt - 0.34, cz + s * 0.09)], 0.0055, 8, bend=0.05); R.cyl("chrome", (xb - 0.04, yt - 0.34, cz + s * 0.09), (xb, yt - 0.34, cz + s * 0.09), 0.011, 12)
    for z in (z0 + 0.12, z1 - 0.12): R.box("powder_black", (0.42, 0.025, 0.025), (xb - 0.21, yt - 0.142, z), b=0.003); R.tube("powder_black", [(xb - 0.38, yt - 0.15, z), (xb - 0.01, yt - 0.42, z)], 0.0095, 8)
    R.item("зеркало", "wall", False); R.e("mirror", xb - 0.008, xb - 0.004, 1.42, 2.1, z0 + 0.03, z1 - 0.03, 0.0015); R.e("alu", xb - 0.0045, xb, 1.44, 2.08, z0 + 0.05, z1 - 0.05)
    for cz in (-4.75,):
        R.item("дозатор мыла", "wall", False); R.box("plastic_white", (0.085, 0.2, 0.1), (xb - 0.055, 1.33 + 0.0, cz), b=0.016); R.box("plastic_grey", (0.012, 0.05, 0.05), (xb - 0.1, 1.27, cz), b=0.004)
    R.item("диспенсер бумажных полотенец", "wall", False); R.box("plastic_white", (0.12, 0.34, 0.26), (xb - 0.06, 1.62, -3.83 + 0.0), b=0.022); R.box("paper", (0.004, 0.07, 0.2), (xb - 0.07, 1.43, -3.83), b=0.001)
    R.item("урна у умывальников"); x, z = 1.68, -3.92 + 0.0; x, z = 1.75, -4.75; R.lathe("steel_pot", [(0, 0), (0.12, 0), (0.125, 0.006), (0.135, 0.36), (0.132, 0.365), (0.12, 0.36), (0.112, 0.02), (0, 0.018)], (x, FL, z), 32); R.lathe("bin_bag", [(0.137, 0.33), (0.1385, 0.362), (0.13, 0.368), (0.116, 0.35), (0.108, 0.1), (0, 0.06)], (x, FL, z), 30)
    # пожарная безопасность у входа (простенок слева), план эвакуации, указатель выхода
    def ext(x, z, ry):
        R.item("огнетушитель ОП-5 на подставке"); O = rot(0, ry); f = lambda a, b, c: tuple(O @ V(a, b, c) + V(x, FL, z)); R.box("paint_red", (0.2, 0.012, 0.2), f(0, 0.006, 0), (0, ry, 0), 0.004)
        for s in (-1, 1): R.box("paint_red", (0.012, 0.13, 0.19), f(s * 0.094, 0.07, 0), (0, ry, 0), 0.004)
        R.lathe("paint_red", [(0, 0.014), (0.07, 0.014), (0.077, 0.022), (0.078, 0.36), (0.07, 0.4), (0.045, 0.425), (0.02, 0.432), (0.02, 0.445)], f(0, 0, 0), 32); R.cyl("chrome", f(0, 0.44, 0), f(0, 0.475, 0), 0.018, 16); R.box("chrome", (0.03, 0.028, 0.05), f(0, 0.48, 0), (0, ry, 0), 0.005); R.box("plastic_black", (0.022, 0.012, 0.13), f(0, 0.488, 0.05), (0, ry, 0), 0.004); R.box("plastic_black", (0.022, 0.012, 0.14), f(0, 0.515, 0.05), (-0.18, ry, 0), 0.004)
        R.cyl("chrome", f(0.018, 0.47, 0), f(0.036, 0.47, 0), 0.016, 16); R.tube("rubber", [f(-0.015, 0.47, 0), f(-0.09, 0.45, 0), f(-0.098, 0.3, 0.01), f(-0.096, 0.16, 0.02)], 0.0085, 10, bend=0.05); R.cyl("plastic_black", f(-0.096, 0.17, 0.02), f(-0.096, 0.09, 0.02), 0.011, 12, 0.015)
        u0, v0, u1, v1, W, H = SG["ext_label"]; n = 9; A = np.linspace(-1.05, 1.05, n); P = []; N = []; U = []
        for y, vv in ((0.14, v1), (0.33, v0)):
            for a in A: d = V(math.sin(a), 0, math.cos(a)); P.append(O @ (d * 0.0787 + V(0, y, 0)) + V(x, FL, z)); N.append(O @ d); U.append((u0 + (u1 - u0) * (a / 2.1 + 0.5), vv))
        R.add("sign", P, N, [q for i in range(n - 1) for q in ((i, i + 1, i + n), (i + 1, i + n + 1, i + n))], U)
    ext(-1.68, Z0 + 0.13, 0.0); ext(1.8, 5.68, PI); ext(2.29, -4.55, PI / 2)
    R.item("таблички зала", "wall", False)
    sign(R, "exit", (0, 2.74, Z0), 0, "plastic_white", True, 0.03); sign(R, "f04", (-1.68, 1.05 + 0.2, Z0), 0, None); sign(R, "evac", (-1.4, 1.62 - 0.0, Z0), 0, "alu") if False else None
    sign(R, "wash", (X1, 2.28, -4.75), -PI / 2, None); sign(R, "f04", (1.8, 1.62, Z1), PI, None); sign(R, "f04", (K0, 1.62, -4.55), PI / 2, None)
    sign(R, "menu1", (X1, 2.85, -2.55), -PI / 2, "powder_black", True, 0.025); sign(R, "menu2", (X1, 2.85, -0.5), -PI / 2, "powder_black", True, 0.025); sign(R, "menu3", (X1, 2.85, 1.55), -PI / 2, "powder_black", True, 0.025)
    sign(R, "dish", (X1, 2.25, 3.375), -PI / 2, None); sign(R, "staff", (X1, 2.58, 4.5), -PI / 2, None); sign(R, "kassa", (X1, 2.62 - 0.27 + 0.05, 2.35), -PI / 2, None) if False else None
    sign(R, "ward", (-1.3, 2.5, Z1), PI, None); sign(R, "corner", (0.42, 1.92, Z1), PI, "alu"); sign(R, "evac", (X1, 1.72, 5.42), -PI / 2, "alu"); sign(R, "bon", (-7.5, 3.08, Z1), PI, None)
    R.item("извещатель пожарный ручной", "wall", False); R.box("paint_red", (0.09, 0.09, 0.045), (-1.06, 1.82, Z0 + 0.0225), b=0.006); R.box("plastic_white", (0.05, 0.035, 0.004), (-1.06, 1.815, Z0 + 0.0465), b=0.001)
    R.item("телевизор", "wall", False); x, y, z = -5.5 + 0.0, 2.3, Z1; R.box("plastic_black", (1.24, 0.71, 0.035), (x, y, z - 0.075), b=0.005); R.box("powder_black", (0.4, 0.4, 0.055), (x, y, z - 0.03), b=0.004)
    u0, v0, u1, v1, W, H = SG["tv"]; R.quad("sign_tv", (x + 0.61, y - 0.343, z - 0.0935), (x - 0.61, y - 0.343, z - 0.0935), (x - 0.61, y + 0.343, z - 0.0935), (x + 0.61, y + 0.343, z - 0.0935), ((u0, v1), (u1, v1), (u1, v0), (u0, v0)))
    R.item("часы настенные", "wall", False); R.scan(S, "wall_clock", (1.35, 2.95, Z1 - 0.0005), PI, 1.0)
    # баки для отходов у приёма посуды и вдоль дальней стены
    for i, (m, key) in enumerate((("plastic_green", "bin1"), ("plastic_yellow", "bin2"), ("plastic_blue", "bin3"))):
        x = 0.02 + i * 0.44; z = 5.6; R.item("бак для раздельного сбора %d" % (i + 1)); R.box("powder_grey", (0.4, 0.78, 0.36), (x, FL + 0.41, z), b=0.012); R.box("plastic_black", (0.36, 0.02, 0.32), (x, FL + 0.01, z), b=0.003); R.box(m, (0.41, 0.09, 0.37), (x, FL + 0.845, z), b=0.02); R.box("plastic_black", (0.25, 0.004, 0.14), (x, FL + 0.8905, z), b=0.0015); R.box(m, (0.235, 0.006, 0.125), (x, FL + 0.893, z - 0.004), (0.1, 0, 0), 0.002); sign(R, key, (x, FL + 0.55, z - 0.18), PI, None)
    # кулер, растения
    R.item("кулер для воды"); x, z = -9.655, -5.42; [R.cyl("plastic_black", (x + q * 0.12, FL, z + w * 0.13), (x + q * 0.12, FL + 0.018, z + w * 0.13), 0.018, 14) for q in (-1, 1) for w in (-1, 1)]; R.box("plastic_white", (0.31, 0.94, 0.33), (x, FL + 0.485, z), b=0.018); R.box("plastic_grey", (0.004, 0.24, 0.26), (x + 0.1555, FL + 0.72, z), b=0.0015); R.box("plastic_grey", (0.09, 0.02, 0.24), (x + 0.185, FL + 0.56, z), b=0.005)
    for s, m in ((-0.055, "plastic_red"), (0.055, "plastic_blue")): R.cyl("plastic_white", (x + 0.155, FL + 0.73, z + s), (x + 0.2, FL + 0.725, z + s), 0.013, 14); R.cyl("plastic_white", (x + 0.193, FL + 0.695, z + s), (x + 0.193, FL + 0.745, z + s), 0.009, 12); R.box(m, (0.03, 0.007, 0.022), (x + 0.2, FL + 0.752, z + s), b=0.002)
    R.lathe("water_bottle", [(0.03, 0.955), (0.035, 0.97), (0.1, 1.0), (0.134, 1.03), (0.134, 1.09), (0.129, 1.1), (0.134, 1.11), (0.134, 1.2), (0.129, 1.21), (0.134, 1.22), (0.134, 1.33), (0.12, 1.345), (0, 1.35)], (x, FL, z), 40)
    for (x, z, i, k) in ((-9.45, 5.42, "d", 1.05), (-9.42, 0.0, "c", 1.15)):
        R.item("растение в кашпо"); R.lathe("planter", [(0, 0), (0.13, 0), (0.138, 0.006), (0.172, 0.33), (0.172, 0.345), (0.16, 0.345), (0.156, 0.3)], (x, FL, z), 40); R.lathe("soil", [(0.157, 0.3), (0.08, 0.312), (0, 0.306)], (x, FL, z), 28); ox = {"d": 4.0, "c": 1.98}[i]; O = rot(0, 1.2 if i == "d" else 0.4); q = -O @ V(ox * k, 0, 0); R.scan(S, "pachira_aquatica_01", (x + q[0], FL + 0.3, z + q[2]), 1.2 if i == "d" else 0.4, k, nodes=["bark_" + i, "leaves_" + i])
    for (x, z, a) in ((-7.0, 5.735, 0.5), (-4.2, 5.735, 2.1)):
        R.item("цветок на подоконнике", "furn", False); R.scan(S, "potted_plant_02", (x, 1.2081, z), a, 0.34, nodes=["pot", "leaves"]); R.lathe("soil", [(0.056, 0.1), (0, 0.104)], (x, 1.2081, z), 20)
    R.item("знак «Мокрый пол»") if False else None

def serving(R, S, rnd, nr):
    x0, xb, yt = 0.95, X1, FL + 0.885; z0, z1 = -3.8, 2.75; ST = "steel"
    R.item("линия раздачи: корпус"); wells = [(1.2, 1.73, -1.13 + i * 0.35, -1.13 + i * 0.35 + 0.325) for i in range(5)]; sk = [(1.29, 1.65, c - 0.18, c + 0.18) for c in (-1.92, -1.46)]
    sheet(R, ST, x0, K0, SERV[0], SERV[1], yt - 0.03, yt, [w for w in wells] + sk); sheet(R, ST, x0, xb, z0, SERV[0], yt - 0.03, yt); sheet(R, ST, x0, xb, SERV[1], z1, yt - 0.03, yt); R.e(ST, K0, 2.27, yt - 0.03, yt, SERV[0] - 0.05, SERV[1] + 0.05, 0.004)
    for z in (-3.2, -1.6, 0.0, 1.6): R.box(ST, (0.13, 0.16, 0.03), (K0 + 0.066, yt - 0.11, z), b=0.003)
    n = 11; w = (z1 - z0) / n
    for i in range(n): R.e("oak_z", x0 + 0.03, x0 + 0.048, FL + 0.12, yt - 0.05, z0 + i * w + 0.0015, z0 + (i + 1) * w - 0.0015, 0.0015)
    R.e(ST, x0 + 0.05, x0 + 0.065, FL, FL + 0.12, z0 + 0.03, z1 - 0.03); R.e(ST, x0 + 0.02, x0 + 0.05, yt - 0.05, yt - 0.03, z0, z1)
    for z in (z0, z1 - 0.02): R.e("hpl_grey", x0 + 0.03, xb, FL + 0.02, yt - 0.03, z, z + 0.02)
    R.item("направляющие для подносов", "wall")
    for x in (0.62, 0.7, 0.78, 0.86): R.cyl("chrome", (x, FL + 0.785, z0), (x, FL + 0.785, z1), 0.0125, 16)
    for z in np.linspace(z0 + 0.12, z1 - 0.12, 7): R.box(ST, (0.37, 0.012, 0.035), (0.795, FL + 0.767, z), b=0.003); R.tube(ST, [(0.68, FL + 0.76, z), (0.97, FL + 0.55, z)], 0.0095, 8)
    # стеклянный экран с полкой
    R.item("защитное стекло раздачи", "furn", False); a, c = -2.95, 1.55
    for z in np.linspace(a + 0.02, c - 0.02, 5):
        R.tube("chrome", [(1.86, yt, z), (1.86, yt + 0.62, z), (1.2, yt + 0.62, z)], 0.0125, 12, bend=0.05); R.cyl("chrome", (1.86, yt, z), (1.86, yt + 0.008, z), 0.032, 20)
    def pane(p, q, t=0.006):                      # стекло 6 мм между линиями p и q (x, y) по длине a…c
        P = [V(p[0], p[1], a), V(q[0], q[1], a), V(q[0], q[1], c), V(p[0], p[1], c)]; n_ = np.cross(P[1] - P[0], P[3] - P[0]); n_ = n_ / np.linalg.norm(n_) * t / 2
        R.quad("glass_pane", *(k + n_ for k in P)); R.quad("glass_pane", *(k - n_ for k in P[::-1]))
        for i in range(4): u, w_ = P[i], P[(i + 1) % 4]; R.quad("glass_edge", u - n_, w_ - n_, w_ + n_, u + n_)
    pane((1.84, yt + 0.636), (1.2, yt + 0.636), 0.008); pane((1.19, yt + 0.63), (1.02, yt + 0.33))
    for z in np.linspace(a + 0.02, c - 0.02, 5): R.tube("chrome", [(1.2, yt + 0.618, z), (1.035, yt + 0.327, z)], 0.006, 8)
    R.item("подсветка раздачи", "furn", False); R.box("alu", (0.05, 0.022, c - a - 0.1), (1.55, yt + 0.6, (a + c) / 2), b=0.004); R.box("lamp_warm", (0.036, 0.003, c - a - 0.14), (1.55, yt + 0.588, (a + c) / 2), b=0.0005)
    # подносы, приборы, хлеб
    for q, x in enumerate((1.2, 1.7)):
        R.item("стопка подносов %d" % (q + 1), "furn", False)
        for i in range(16 - q * 5): tray(R, x + rnd.uniform(-0.003, 0.003), yt + i * 0.0088, -3.56 + rnd.uniform(-0.003, 0.003), rnd.uniform(-0.012, 0.012) + PI / 2 * 0, "plastic_tray" if (i + q) % 5 else "plastic_tray2", 0.46, 0.34)
    R.item("приборы", "furn", False); yb = yt
    for i in range(4):
        x, z = 1.12 + (i % 2) * 0.13, -3.17 + (i // 2) * 0.13; R.lathe("steel_pot", [(0, 0), (0.047, 0), (0.05, 0.004), (0.052, 0.13), (0.054, 0.133), (0.05, 0.133), (0.047, 0.006), (0, 0.005)], (x, yb, z), 26)
        for k in range(12):
            t = rnd.uniform(0, 6.28); r = rnd.uniform(0.008, 0.03); h = rnd.uniform(0.17, 0.19); q = rot(0, t); R.box("chrome", (0.013, h, 0.0018), V(x, yb + h / 2 + 0.005, z) + q @ V(r + 0.004, 0, 0), (0, t, -0.1), 0.0006)
    R.item("хлеб в корзинах", "furn", False)
    for i, z in enumerate((-3.18, -2.82)):
        R.scan(S, "wicker_basket_01", (1.62, yt, z), PI / 2 * 0, 0.92)
        for k in range(16): bread(R, rnd, 1.62 - 0.13 + k * 0.0165, yt + 0.055, z + rnd.uniform(-0.008, 0.008), 0, i == 1) if False else None
        for k in range(15):
            s0 = len(R.cur["P"]); bread(R, rnd, 0, 0, 0, 0, i == 1); O = rot(0, PI / 2) @ rot(PI / 2 - 0.35)
            for j in range(s0, len(R.cur["P"])): R.cur["P"][j] = R.cur["P"][j] @ O.T + V(1.62 - 0.125 + k * 0.0172, yt + 0.066, z + 0.004 * math.sin(k * 7)); R.cur["N"][j] = R.cur["N"][j] @ O.T
    # холодная секция: салаты и компот/десерт на лотках
    R.item("салаты", "furn", False); kinds = ("salad", "vinegret", "cabbage")
    tub(R, "steel_pot", 1.12, 1.8, yt, yt + 0.03, -2.62, -2.14, 0.003); R.e("ice", 1.125, 1.795, yt + 0.004, yt + 0.016, -2.615, -2.145, 0.004)
    for i in range(6):
        for j in range(4):
            x, z = 1.18 + i * 0.112, -2.56 + j * 0.12; bowl(R, x, yt + 0.016, z, 0.052, 0.034); r = 0.034; food(R, nr, kinds[(j + (i // 3)) % 3], x - r, x + r, z - r, z + r, yt + 0.016 + 0.043)
    # супы: два котла-мармита
    for i, c in enumerate((-1.92, -1.46)):
        R.item("мармит первых блюд %d" % (i + 1), "furn", False); R.lathe("steel_pot", [(0.172, 0.012), (0.186, 0.012), (0.19, 0.006), (0.19, 0.0), (0.178, -0.004)][::-1], (1.47, yt, c), 48); R.lathe("steel_pot", [(0.172, 0.012), (0.17, -0.25), (0, -0.255)], (1.47, yt, c), 48); soup_top(R, nr, 1.47, yt - 0.045, c, 0.1695, ("borsch", "pea_soup")[i]); ladle(R, 1.5, yt - 0.085, c + 0.03, 2.6 + i, L=0.3)
        R.sc = None; x = 1.78; R.stack.append((rot(0, 0, 1.15), V(1.7, yt + 0.012, c))); R.lathe("steel_pot", [(0.176, 0.0), (0.18, 0.004), (0.172, 0.01), (0.1, 0.03), (0, 0.036)], (0.18, 0, 0), 40); R.stack.pop()
    # вторые блюда: гастроёмкости в водяном мармите
    R.item("вторые блюда и гарниры", "furn", False)
    for w_, k in zip(wells, ("cutlet", "puree", "buck", "chicken", "pasta")): h = (w_[0] + 0.004, w_[1] - 0.004, w_[2] + 0.004, w_[3] - 0.004); gn(R, *h, yt + 0.001); food(R, nr, k, h[0] + 0.002, h[1] - 0.002, h[2] + 0.002, h[3] - 0.002, yt - 0.004)
    for i in (0, 1, 2, 4): w_ = wells[i]; x, z = w_[1] - 0.09, (w_[2] + w_[3]) / 2; O = rot(0, 0.3 * i); R.box("steel_pot", (0.09, 0.0016, 0.065), V(x - 0.06, yt - 0.006, z), (0, 0.1, 0.45), 0.0007); R.tube("steel_pot", [(x - 0.02, yt + 0.013, z), (x + 0.05, yt + 0.045, z + 0.004), (x + 0.24, yt + 0.115, z + 0.012)], 0.0048, 8, bend=0.02)
    R.item("тарелки на раздаче", "furn", False)
    for k, (x, z, n_) in enumerate(((2.19, -2.2, 14), (2.19, -1.96, 11), (2.19, 0.72, 13), (2.19, 0.98, 9))):
        for i in range(n_): (bowl(R, x, yt + i * 0.0125, z, 0.078, 0.045) if k < 2 else plate(R, x, yt + i * 0.0088, z, 0.078 if k == 9 else 0.079))
    # напитки: чайник-термопот, стаканы, компот, сахар
    R.item("водонагреватель для чая", "furn", False); x, z = 1.72, 0.92; R.lathe("steel_pot", [(0, 0), (0.12, 0), (0.125, 0.01), (0.125, 0.36), (0.12, 0.372), (0.06, 0.385), (0, 0.39)], (x, yt, z), 40); R.lathe("plastic_black", [(0.127, 0), (0.13, 0.004), (0.13, 0.035), (0.126, 0.04)], (x, yt, z), 40); R.cyl("chrome", (x - 0.12, yt + 0.075, z), (x - 0.18, yt + 0.075, z), 0.011, 12); R.cyl("chrome", (x - 0.17, yt + 0.05, z), (x - 0.17, yt + 0.1, z), 0.009, 12); R.box("plastic_black", (0.05, 0.01, 0.014), (x - 0.17, yt + 0.108, z), b=0.004); R.box("steel_pot", (0.13, 0.02, 0.16), (x - 0.2, yt + 0.01, z), b=0.004)
    R.item("компот и чай", "furn", False)
    for i in range(3):
        for j in range(4): glass(R, 1.12 + i * 0.082, yt, 0.72 + j * 0.085, fill=("drink_kompot", "drink_tea", "drink_kompot")[i])
    R.item("чистые стаканы", "furn", False); tray(R, 1.33, yt, 1.3, PI / 2, "steel_pot", 0.44, 0.34)
    for i in range(4):
        for j in range(5): glass(R, 1.21 + i * 0.079, yt + 0.0031, 1.14 + j * 0.079)
    # касса
    R.item("касса", "furn", False); z = 2.12; R.box("plastic_black", (0.22, 0.02, 0.24), (1.62, yt + 0.01, z), b=0.005); R.box("plastic_black", (0.045, 0.16, 0.06), (1.62, yt + 0.09, z), (0, 0, 0.12), 0.006); R.box("plastic_black", (0.026, 0.25, 0.36), (1.62, yt + 0.27, z), (0, 0, 0.2), 0.005)
    u0, v0, u1, v1, W, H = SG["pos"]; O = rot(0, 0, 0.2); f = lambda y, q: O @ V(0.0138, y, q) + V(1.62, yt + 0.27, z); R.quad("sign_tv", f(-0.11, 0.165), f(-0.11, -0.165), f(0.11, -0.165), f(0.11, 0.165), ((u0, v1), (u1, v1), (u1, v0), (u0, v0)))
    R.box("plastic_black", (0.02, 0.07, 0.17), (1.565, yt + 0.33, z), (0, 0, 0.2), 0.003); R.box("plastic_black", (0.085, 0.05, 0.16), (1.2, yt + 0.03, z + 0.02), (0, 0, 0.3), 0.012); R.box("plastic_grey", (0.055, 0.004, 0.1), (1.198, yt + 0.0575, z + 0.02), (0, 0, 0.3), 0.001); R.box("plastic_white", (0.16, 0.13, 0.14), (1.72, yt + 0.065, z + 0.33), b=0.014); R.box("paper", (0.004, 0.06, 0.08), (1.66, yt + 0.15, z + 0.33), (0, 0, 0.25), 0.0005)
    R.item("табличка «Касса»", "furn", False); sign(R, "kassa", (1.12, yt + 0.06, 2.52), -PI / 2, "plastic_white", False, 0.012)
    # приём грязной посуды
    R.item("полка приёма посуды", "wall"); R.e(ST, X1 - 0.33, K0 + 0.012, 1.17, 1.2, DISH[0] - 0.02, DISH[1] + 0.02, 0.004)
    for z in (DISH[0] + 0.12, DISH[1] - 0.12): R.tube(ST, [(X1 - 0.3, 1.168, z), (X1 - 0.005, 0.9, z)], 0.0095, 8)

def bodyb(R, x0, x1, z0, z1, h, mat="steel", y=0.1):
    """Корпус теплового оборудования: тумба на регулируемых ножках."""
    R.e(mat, x0, x1, FL + y, FL + h, z0, z1, 0.006)
    for x in (x0 + 0.06, x1 - 0.06):
        for z in (z0 + 0.06, z1 - 0.06): R.cyl("steel_pot", (x, FL, z), (x, FL + y + 0.01, z), 0.02, 14)
def ptable(R, x0, x1, z0, z1, name="стол производственный", h=0.86, board=None, holes=(), shelf=True):
    R.item(name); y = FL + h; sheet(R, "steel", x0, x1, z0, z1, y - 0.035, y, holes); legs(R, x0 + 0.01, x1 - 0.01, z0 + 0.01, z1 - 0.01, FL, y - 0.035)
    if shelf: R.e("steel", x0 + 0.02, x1 - 0.02, FL + 0.16, FL + 0.185, z0 + 0.02, z1 - 0.02, 0.003)
    if board == "z-": R.e("steel", x0, x1, y, y + 0.05, z0, z0 + 0.012)
    if board == "z+": R.e("steel", x0, x1, y, y + 0.05, z1 - 0.012, z1)
    if board == "x+": R.e("steel", x1 - 0.012, x1, y, y + 0.05, z0, z1)
    return y

def kitchen(R, S, rnd, nr):
    ST = "steel"; BK = "plastic_black"; zc0, zc1 = -2.95, -2.05; H = 0.85
    # ---- горячий цех: остров под вытяжкой
    def knobs(xs, y, z=None):
        for x in xs: R.cyl(BK, (x, y, zc1 + 0.0), (x, y, zc1 + 0.022), 0.022, 24, 0.019); R.box("plastic_white", (0.003, 0.016, 0.002), (x, y + 0.008, zc1 + 0.0225), b=0.0005)
    for i, x0 in enumerate((3.2, 4.05)):
        x1 = x0 + 0.84; R.item("плита электрическая %d" % (i + 1)); bodyb(R, x0, x1, zc0, zc1, H); R.e(ST, x0 - 0.002, x1 + 0.002, FL + H, FL + H + 0.012, zc0 - 0.01, zc1 + 0.01, 0.004)
        for a in range(2):
            for b in range(2): cx, cz = x0 + 0.22 + a * 0.4, zc0 + 0.24 + b * 0.42; R.box("cast_iron", (0.385, 0.022, 0.4), (cx, FL + H + 0.022, cz), b=0.004)
        R.e("alu", x0 + 0.03, x1 - 0.03, FL + H - 0.13, FL + H - 0.02, zc1, zc1 + 0.004); knobs([x0 + 0.14 + k * 0.185 for k in range(4)], FL + H - 0.075)
        for k in range(4): R.cyl("led_red" if k in (0, 2) else "plastic_red", (x0 + 0.14 + k * 0.185 + 0.05, FL + H - 0.045, zc1), (x0 + 0.14 + k * 0.185 + 0.05, FL + H - 0.045, zc1 + 0.0075), 0.0045, 10)
        R.box(ST, (0.72, 0.5, 0.012), (x0 + 0.42, FL + 0.42, zc1 + 0.006), b=0.004); R.tube("chrome", [(x0 + 0.12, FL + 0.625, zc1 + 0.01), (x0 + 0.12, FL + 0.625, zc1 + 0.05), (x1 - 0.12, FL + 0.625, zc1 + 0.05), (x1 - 0.12, FL + 0.625, zc1 + 0.01)], 0.009, 10, bend=0.02)
    yp = FL + H + 0.0333; R.item("посуда на плитах", "furn", False); pot(R, 3.42, yp, -2.72, 0.17, 0.26, True, a=0.6); pot(R, 3.82, yp, -2.29, 0.15, 0.17, False, a=1.1, liquid="food_borsch"); ladle(R, 3.86, yp + 0.08, -2.26, 0.5); pot(R, 4.26, yp, -2.29, 0.19, 0.3, True, a=0.2); pot(R, 4.67, yp, -2.72, 0.16, 0.2, True, a=2.0)
    R.lathe("cast_iron", [(0, 0), (0.105, 0), (0.112, 0.004), (0.135, 0.045), (0.132, 0.046), (0.108, 0.008), (0, 0.006)], (4.68, yp, -2.28), 36); R.tube("cast_iron", [(4.68 + 0.09, yp + 0.036, -2.19), (4.68 + 0.13, yp + 0.05, -2.14), (4.68 + 0.27, yp + 0.065, -2.0)], 0.009, 8, bend=0.03)
    x0, x1 = 4.92, 5.76; R.item("пароконвектомат"); bodyb(R, x0, x1, zc0, zc1, 0.62, y=0.1); R.e(ST, x0, x1, FL + 0.62, FL + 1.52, zc0, zc1 - 0.03, 0.008); R.e(BK, x0 + 0.62, x1 - 0.02, FL + 0.68, FL + 1.48, zc1 - 0.031, zc1 - 0.024, 0.003)
    u0, v0, u1, v1, W, HH = SG["oven"]; R.quad("sign_tv", (x0 + 0.64, FL + 1.24, zc1 - 0.0235), (x1 - 0.04, FL + 1.24, zc1 - 0.0235), (x1 - 0.04, FL + 1.44, zc1 - 0.0235), (x0 + 0.64, FL + 1.44, zc1 - 0.0235), ((u0, v1), (u1, v1), (u1, v0), (u0, v0)))
    for k in range(2): R.cyl("alu", (x0 + 0.72, FL + 1.1 - k * 0.14, zc1 - 0.025), (x0 + 0.72, FL + 1.1 - k * 0.14, zc1 + 0.004), 0.034, 30)
    for (a, c, y0, y1) in ((x0 + 0.02, x0 + 0.6, FL + 0.66, FL + 0.74), (x0 + 0.02, x0 + 0.6, FL + 1.42, FL + 1.5), (x0 + 0.02, x0 + 0.09, FL + 0.74, FL + 1.42), (x0 + 0.53, x0 + 0.6, FL + 0.74, FL + 1.42)): R.e(ST, a, c, y0, y1, zc1 - 0.03, zc1 + 0.018, 0.004)
    R.e("oven_dark", x0 + 0.09, x0 + 0.53, FL + 0.74, FL + 1.42, zc1 - 0.0295, zc1 - 0.0285, 0)
    for k in range(6): R.box("steel_pot", (0.42, 0.012, 0.004), (x0 + 0.31, FL + 0.82 + k * 0.1, zc1 - 0.026), b=0.001)
    P = (x0 + 0.09, x0 + 0.53, FL + 0.74, FL + 1.42); R.quad("glass_pane", (P[0], P[2], zc1 + 0.006), (P[1], P[2], zc1 + 0.006), (P[1], P[3], zc1 + 0.006), (P[0], P[3], zc1 + 0.006)); R.tube("chrome", [(x0 + 0.565, FL + 0.86, zc1 + 0.016), (x0 + 0.565, FL + 0.86, zc1 + 0.06), (x0 + 0.565, FL + 1.3, zc1 + 0.06), (x0 + 0.565, FL + 1.3, zc1 + 0.016)], 0.011, 12, bend=0.025)
    x0, x1 = 5.8, 6.64; R.item("сковорода опрокидывающаяся"); bodyb(R, x0, x0 + 0.14, zc0, zc1, 0.92); bodyb(R, x1 - 0.14, x1, zc0, zc1, 0.92); R.e(ST, x0 + 0.14, x1 - 0.14, FL + 0.1, FL + 0.3, zc0 + 0.1, zc1 - 0.1, 0.004); a, c = x0 + 0.15, x1 - 0.15
    R.e(ST, a, c, FL + 0.55, FL + 0.72, zc0 + 0.02, zc1 - 0.02, 0.004); tub(R, ST, a, c, FL + 0.72, FL + 0.9, zc0 + 0.02, zc1 - 0.02, 0.012); R.e("cast_iron", a + 0.012, c - 0.012, FL + 0.732, FL + 0.738, zc0 + 0.032, zc1 - 0.032, 0); R.box(ST, (c - a + 0.03, 0.03, 0.86), ((a + c) / 2, FL + 1.27, zc0 - 0.02 + 0.09), (-1.25, 0, 0), 0.006); R.cyl("chrome", (x1 - 0.07, FL + 0.7, zc1), (x1 - 0.07, FL + 0.7, zc1 + 0.03), 0.012, 12); R.lathe("alu", [(0.075, -0.008), (0.083, 0.0), (0.075, 0.008), (0.067, 0.0), (0.075, -0.008)], (x1 - 0.07, FL + 0.7, zc1 + 0.03), 30, (PI / 2, 0, 0)); [R.cyl("alu", (x1 - 0.07 - 0.07 * math.cos(t), FL + 0.7 - 0.07 * math.sin(t), zc1 + 0.03), (x1 - 0.07 + 0.07 * math.cos(t), FL + 0.7 + 0.07 * math.sin(t), zc1 + 0.03), 0.005, 8) for t in (0.4, 0.4 + PI / 3, 0.4 + 2 * PI / 3)]; knobs([x0 + 0.07], FL + 0.72)
    x0, x1 = 6.68, 7.52; R.item("котёл пищеварочный 100 л"); bodyb(R, x0, x1, zc0, zc1, 0.9); cx, cz = (x0 + x1) / 2, (zc0 + zc1) / 2; R.lathe(ST, [(0.36, 0.9), (0.375, 0.91), (0.375, 0.935), (0.33, 0.94), (0.325, 0.9)], (cx, FL, cz), 56); R.lathe("steel_pot", [(0.355, 0.937), (0.36, 0.945), (0.355, 0.955), (0.3, 0.985), (0.15, 1.01), (0, 1.015)], (cx, FL, cz), 56); R.tube("chrome", [(cx - 0.12, FL + 1.0, cz + 0.2), (cx - 0.12, FL + 1.05, cz + 0.23), (cx + 0.12, FL + 1.05, cz + 0.23), (cx + 0.12, FL + 1.0, cz + 0.2)], 0.009, 10, bend=0.025); R.tube("chrome", [(cx + 0.2, FL + 0.4, zc1), (cx + 0.2, FL + 0.4, zc1 + 0.06), (cx + 0.2, FL + 0.34, zc1 + 0.06)], 0.022, 14, bend=0.03); R.box("plastic_red", (0.09, 0.012, 0.02), (cx + 0.2, FL + 0.44, zc1 + 0.03), b=0.004); knobs([cx - 0.25, cx - 0.1], FL + 0.8); R.cyl("alu", (cx + 0.1, FL + 0.8, zc1), (cx + 0.1, FL + 0.8, zc1 + 0.012), 0.032, 28); R.tube("chrome", [(cx - 0.34, FL + 0.9, cz - 0.36), (cx - 0.34, FL + 1.3, cz - 0.36), (cx - 0.12, FL + 1.3, cz - 0.2), (cx - 0.12, FL + 1.22, cz - 0.2)], 0.012, 12, bend=0.05)
    # вытяжной зонт островной: борта, лабиринтные фильтры под наклоном, свет, воздуховоды, подвесы
    R.item("вытяжной зонт", "ceil"); a, c, z0, z1 = 3.1, 7.62, -3.25, -1.75
    for (x0, x1, q0, q1) in ((a, c, z0, z0 + 0.004), (a, c, z1 - 0.004, z1), (a, a + 0.004, z0, z1), (c - 0.004, c, z0, z1)): R.e(ST, x0, x1, 2.3, 2.7, q0, q1, 0.001)
    R.e(ST, a, c, 2.696, 2.7, z0, z1, 0.001)
    for s, zz in ((1, z0), (-1, z1)): R.e(ST, a, c, 2.3, 2.306, *sorted((zz, zz + s * 0.05)), 0.001); R.e(ST, a, c, 2.3, 2.33, *sorted((zz + s * 0.045, zz + s * 0.05)), 0.001)
    n = 9; w = (c - a - 0.1) / n
    for i in range(n):
        for s in (-1, 1):
            O = rot(s * 0.62); q = V(a + 0.05 + (i + 0.5) * w, 2.5, -2.5 + s * 0.24); R.box(ST, (w - 0.006, 0.03, 0.46), q, (s * 0.62, 0, 0), 0.003)
            for k in range(9): R.box("steel_pot", (0.016, 0.01, 0.42), q + O @ V((k - 4) * 0.05, -0.018, 0), (s * 0.62, 0, 0), 0.002)
    for x in (3.9, 5.36, 6.8): R.box("lamp", (0.6, 0.012, 0.09), (x, 2.44, -3.12), b=0.003); R.box("lamp", (0.6, 0.012, 0.09), (x, 2.44, -1.88), b=0.003)
    for x in (4.2, 6.5): R.e("galv", x - 0.25, x + 0.25, 2.7, CE - 0.012, -2.75, -2.25, 0.003); R.e("galv", x - 0.275, x + 0.275, 3.05, 3.08, -2.775, -2.225, 0.003); R.e("powder_white", x - 0.29, x + 0.29, CE - 0.014, CE - 0.0035, -2.79, -2.21, 0.002)
    for x in (a + 0.1, c - 0.1):
        for zz in (z0 + 0.1, z1 - 0.1): R.cyl("galv", (x, 2.69, zz), (x, CE, zz), 0.005, 8)
    # ---- холодный цех вдоль фасада: столы под окнами, полки в простенках, доски, ножи, весы
    y = ptable(R, 2.3, 4.45, Z0 + 0.003, -5.14, "стол производственный (овощи)", board="z-"); y = ptable(R, 4.48, 6.63, Z0 + 0.003, -5.14, "стол производственный (мясо)", board="z-"); y = ptable(R, 6.66, 8.81, Z0 + 0.003, -5.14, "стол производственный (холодный цех)", board="z-")
    def board(x, z, m, ry=0.0): R.box(m, (0.45, 0.018, 0.3), (x, y + 0.009, z), (0, ry, 0), 0.004)
    def knife(x, yy, z, ry, L=0.2, r=(0, 0, 0)):
        O = rot(0, ry); R.box("chrome", (L, 0.0018, 0.032), O @ V(L / 2, 0.001, 0.002) + V(x, yy, z), (0, ry, 0), 0.0006); R.box(BK, (0.115, 0.016, 0.022), O @ V(-0.055, 0.008, 0) + V(x, yy, z), (0, ry, 0), 0.005)
    R.item("разделка овощей", "furn", False); board(3.35, -5.45, "plastic_green", 0.05); yb = y + 0.0181; knife(3.42, yb, -5.34, 0.25)
    H0 = np.full((6, 6), yb + 0.004); scatter(R, nr, "food_carrot", 3.2, 3.32, -5.52, -5.4, H0, 60, I1, (0.012, 0.0022, 0.012), 0.15, 0.1, 0.006); scatter(R, nr, "food_cucumber", 3.4, 3.52, -5.54, -5.44, H0, 50, I1, (0.016, 0.002, 0.016), 0.15, 0.1, 0.006)
    for (x, z, q) in ((2.78, -5.5, 0.17), (3.92, -5.48, 0.14)): R.lathe("steel_pot", [(0, 0), (q * 0.55, 0), (q * 0.62, 0.005), (q * 0.9, q * 0.45), (q, q * 0.72), (q + 0.01, q * 0.73), (q + 0.008, q * 0.75), (q - 0.004, q * 0.73), (q * 0.86, q * 0.45), (q * 0.55, 0.008), (0, 0.006)], (x, y, z), 40)
    R.grid("food_cabbage", heap(nr, 0, 1, 0, 1, y + 0.045, 0.03, 12, 12), 2.68, 2.88, -5.6, -5.4); scatter(R, nr, "food_cabbage", 2.66, 2.9, -5.62, -5.38, heap(nr, 0, 1, 0, 1, y + 0.05, 0.035), 420, CB, (0.02, 0.0012, 0.0018), 0.7, 0.25, 0.01); scatter(R, nr, "food_carrot", 2.67, 2.89, -5.61, -5.39, heap(nr, 0, 1, 0, 1, y + 0.052, 0.035), 130, CB, (0.014, 0.0011, 0.0011), 0.7, 0.25, 0.01)
    scatter(R, nr, "food_tomato", 3.84, 4.0, -5.56, -5.4, np.full((4, 4), y + 0.06), 9, I2, (0.03, 0.026, 0.03), 0.3, 0.08, 0.02)
    R.item("разделка мяса", "furn", False); board(5.15, -5.44, "plastic_red", -0.04); knife(5.4, y, -5.4, 1.4, 0.24); R.box("steel_pot", (0.34, 0.09, 0.32), (6.12, y + 0.06, -5.48), b=0.012); R.box("steel_pot", (0.32, 0.006, 0.3), (6.12, y + 0.13, -5.48), b=0.003); R.cyl("steel_pot", (6.12, y + 0.1, -5.48), (6.12, y + 0.13, -5.48), 0.03, 16); R.box("plastic_grey", (0.2, 0.05, 0.012), (6.12, y + 0.065, -5.316), b=0.003); R.box("led_green", (0.09, 0.022, 0.002), (6.1, y + 0.067, -5.3095), b=0.0005)
    for (x, a_) in ((5.66, 0),): gn(R, x - 0.16, x + 0.16, -5.72, -5.2, y + 0.068); food(R, nr, "cutlet", x - 0.158, x + 0.158, -5.718, -5.202, y + 0.064)
    R.item("холодный цех: заготовки", "furn", False); board(7.35, -5.44, "plastic_white", 0.06); knife(7.62, y, -5.45, 1.3)
    for k in range(7): bread(R, rnd, 7.25 + k * 0.022, y + 0.0185 + 0.0, -5.45, 0.0, k > 3) if False else None
    for i, q in enumerate(("salad", "vinegret")): x = 8.0 + i * 0.36; gn(R, x - 0.16, x + 0.16, -5.74, -5.22, y + 0.068); food(R, nr, q, x - 0.158, x + 0.158, -5.738, -5.222, y + 0.064)
    scatter(R, nr, "food_cucumber", 7.22, 7.46, -5.52, -5.38, np.full((4, 4), y + 0.022), 46, I1, (0.017, 0.0022, 0.017), 0.12, 0.08, 0.005)
    R.item("под столами: ящики и ёмкости", "furn", False); ys = FL + 0.1851
    R.scan(S, "plastic_crate_02", (2.75, ys, -5.48), 0.0, 1.0); R.scan(S, "plastic_crate_02", (3.35, ys, -5.48), 0.02, 1.0); R.scan(S, "plastic_container", (5.0, ys, -5.48), 0.0, 0.72); R.scan(S, "plastic_container", (7.2, ys, -5.48), 0.0, 0.72)
    for i in range(30): t = nr.rand(3); R.scan(S, "sweet_potato", (2.56 + t[0] * 0.38, ys + 0.06 + t[2] * 0.11, -5.62 + t[1] * 0.28), 0, 0.95, (t[0] * 6, t[1] * 6, 1.4), tint="p")
    for i in range(26): t = nr.rand(3); R.scan(S, "yellow_onion", (3.17 + t[0] * 0.36, ys + 0.03 + t[2] * 0.12, -5.62 + t[1] * 0.28), t[0] * 6, 0.85)
    for i, x in enumerate((5.7, 6.1, 8.0, 8.45)): pot(R, x, ys, -5.47, 0.15, 0.24, True, a=i)
    R.item("полка настенная", "wall")
    for (x0, x1) in ((4.95, 6.05), (7.95, 8.85)):
        R.e(ST, x0, x1, 1.86, 1.88, Z0, Z0 + 0.28, 0.003)
        for x in (x0 + 0.1, x1 - 0.1): R.box(ST, (0.02, 0.14, 0.012), (x, 1.79, Z0 + 0.006), b=0.002); R.tube(ST, [(x, 1.735, Z0 + 0.01), (x, 1.855, Z0 + 0.24)], 0.006, 8)
    R.item("специи и крупы на полке", "wall", False); q = ["food_buck", "food_rice", "food_pea", "food_salt", "food_pepper", "food_carrot"]
    for i in range(7): x = 5.03 + i * 0.145; R.lathe("glass_ware", [(0, 0), (0.05, 0), (0.054, 0.004), (0.054, 0.13), (0.046, 0.142)], (x, 1.8801, Z0 + 0.13), 26); R.lathe(q[i % 6], [(0, 0.003), (0.05, 0.004), (0.05, 0.085 + 0.03 * (i % 3)), (0, 0.09 + 0.03 * (i % 3))], (x, 1.8801, Z0 + 0.13), 22); R.lathe("steel_pot", [(0.047, 0.14), (0.049, 0.142), (0.049, 0.162), (0.045, 0.165), (0, 0.166)], (x, 1.8801, Z0 + 0.13), 26)
    R.scan(S, "russian_food_cans_01", (8.2, 1.8801, Z0 + 0.13), 0, 2.3); R.scan(S, "russian_food_cans_01", (8.55, 1.8801, Z0 + 0.13), 0.3, 2.3)
    R.item("магнитная планка с ножами", "wall", False); R.box("plastic_black", (0.5, 0.045, 0.014), (5.5, 1.56, Z0 + 0.007), b=0.003)
    for i, L in enumerate((0.16, 0.2, 0.24, 0.18, 0.13)): x = 5.32 + i * 0.09; R.box("chrome", (0.034, L, 0.0018), (x, 1.575 + 0.02 - L / 2 + 0.06, Z0 + 0.0152), b=0.0006); R.box(BK, (0.022, 0.11, 0.016), (x - 0.004, 1.655 + 0.055, Z0 + 0.0222), b=0.005)
    R.item("подставка с досками по видам продуктов", "furn", False); R.box("steel_pot", (0.3, 0.012, 0.22), (4.2, y + 0.006, -5.62), b=0.003)
    for i, m in enumerate(("plastic_white", "plastic_red", "plastic_blue", "plastic_green", "plastic_yellow")):
        R.box(m, (0.014, 0.28, 0.42 - 0.1), (4.09 + i * 0.05, y + 0.153, -5.62), b=0.004)
    for i in range(6): R.box("steel_pot", (0.004, 0.09, 0.2), (4.066 + i * 0.05, y + 0.057, -5.62), b=0.001)
    # миксер планетарный
    R.item("миксер планетарный"); x, z = 9.33, -5.38; [R.cyl("plastic_black", (x + q * 0.2, FL, z + w * 0.25), (x + q * 0.2, FL + 0.01, z + w * 0.25), 0.022, 14) for q in (-1, 1) for w in (-1, 1)]; R.box("powder_grey", (0.5, 0.09, 0.6), (x, FL + 0.05, z), b=0.02); R.box("powder_grey", (0.22, 1.05, 0.24), (x, FL + 0.6, z - 0.16), b=0.03); R.box("powder_grey", (0.3, 0.26, 0.62), (x, FL + 1.2, z + 0.02), b=0.05); R.lathe("steel_pot", [(0, 0.32), (0.1, 0.325), (0.17, 0.4), (0.19, 0.5), (0.195, 0.72), (0.205, 0.725), (0.19, 0.73), (0.183, 0.5), (0.1, 0.34), (0, 0.335)], (x, FL, z + 0.14), 44); R.cyl("chrome", (x, FL + 0.6, z + 0.14), (x, FL + 1.08, z + 0.14), 0.016, 14)
    for s in (-1, 1): R.box("powder_grey", (0.03, 0.05, 0.3), (x + s * 0.205, FL + 0.66, z + 0.06), b=0.006)
    for k in range(3): R.tube("chrome", [(x + 0.02 * math.cos(k), FL + 0.66, z + 0.14), (x + 0.12 * math.cos(k * 2.09), FL + 0.6, z + 0.14 + 0.12 * math.sin(k * 2.09)), (x + 0.06 * math.cos(k * 2.09), FL + 0.38, z + 0.14 + 0.06 * math.sin(k * 2.09)), (x, FL + 0.36, z + 0.14)], 0.004, 6, bend=0.06)
    R.box(BK, (0.12, 0.08, 0.005), (x, FL + 1.22, z + 0.333), b=0.002); R.cyl("plastic_red", (x + 0.03, FL + 1.22, z + 0.334), (x + 0.03, FL + 1.22, z + 0.35), 0.012, 14); R.cyl("plastic_green", (x - 0.03, FL + 1.22, z + 0.334), (x - 0.03, FL + 1.22, z + 0.345), 0.011, 14)
    # ---- правая стена: мойка овощей, холодильники, морозильный ларь, стеллаж кладовой
    xf = 9.16; h = [(xf + 0.12, K1 - 0.13, -3.35, -2.75), (xf + 0.12, K1 - 0.13, -2.68, -2.13)]; h = h[:1]; y = ptable(R, xf, K1 - 0.003, -4.75, -2.08, "стол с мойкой для овощей", board="x+", holes=[(xf + 0.12, K1 - 0.15, -3.2, -2.7)]); q = (xf + 0.12, K1 - 0.15, -3.2, -2.7); tub(R, "steel_pot", q[0], q[1], y - 0.26, y - 0.004, q[2], q[3], 0.002); tap(R, K1 - 0.075, y, -2.95, -PI / 2, 0.32, 0.22); R.cyl("plastic_white", ((q[0] + q[1]) / 2, y - 0.5, -2.95), ((q[0] + q[1]) / 2, y - 0.255, -2.95), 0.024, 14); R.tube("plastic_white", [((q[0] + q[1]) / 2, y - 0.46, -2.95), (K1 - 0.01, y - 0.46, -2.95)], 0.02, 12)
    R.item("овощи в ящиках", "furn", False)
    for z in (-4.35, -3.85): R.scan(S, "plastic_crate_02", (9.48, FL + 0.1851, z), PI / 2, 1.0)
    for i in range(34): t = nr.rand(3); R.scan(S, "sweet_potato", (9.34 + t[0] * 0.28, FL + 0.25 + t[2] * 0.13, -4.53 + t[1] * 0.36), 0, 0.95, (t[0] * 6, t[1] * 6, 1.4), tint="p")
    for i in range(22): t = nr.rand(3); R.scan(S, "food_apple_01", (9.35 + t[0] * 0.26, FL + 0.215 + t[2] * 0.11, -4.03 + t[1] * 0.36), t[0] * 6, 0.85)
    R.scan(S, "wooden_cutting_board", (9.5, y, -4.2), 1.5, 1.0)
    for i in range(3): R.scan(S, "yellow_onion", (9.45 + 0.07 * i, y + 0.036, -4.25 + 0.05 * i), i, 0.85)
    for i, z in enumerate((-1.6, -0.85, -0.1)):
        R.item("шкаф холодильный %d" % (i + 1)); a, c, z0, z1 = 9.12, K1 - 0.03, z - 0.36, z + 0.36; R.e(ST, a + 0.05, c, FL + 0.12, FL + 2.0, z0, z1, 0.006); [R.cyl("steel_pot", (x, FL, q), (x, FL + 0.125, q), 0.02, 12) for x in (a + 0.12, c - 0.08) for q in (z0 + 0.07, z1 - 0.07)]
        R.e(ST, a, a + 0.046, FL + 0.24, FL + 1.8, z0 + 0.003, z1 - 0.003, 0.008); R.e("rubber", a + 0.044, a + 0.052, FL + 0.245, FL + 1.795, z0 + 0.01, z1 - 0.01, 0); R.e(ST, a, a + 0.05, FL + 1.81, FL + 2.0, z0, z1, 0.004); R.e(BK, a + 0.01, a + 0.05, FL + 0.12, FL + 0.23, z0, z1, 0.003)
        for k in range(5): R.box("steel_pot", (0.006, 0.006, 0.6), (a + 0.008, FL + 0.135 + k * 0.02, z), b=0.002)
        R.tube("chrome", [(a + 0.004, FL + 0.85, z1 - 0.06), (a - 0.045, FL + 0.85, z1 - 0.06), (a - 0.045, FL + 1.25, z1 - 0.06), (a + 0.004, FL + 1.25, z1 - 0.06)], 0.011, 12, bend=0.02); u0, v0, u1, v1, W, HH = SG["fr%d" % (i + 1)]; R.quad("sign_tv", (a - 0.0006, FL + 1.87, z - 0.08), (a - 0.0006, FL + 1.87, z + 0.08), (a - 0.0006, FL + 1.94, z + 0.08), (a - 0.0006, FL + 1.94, z - 0.08), ((u0, v1), (u1, v1), (u1, v0), (u0, v0)))
        sign(R, "frl%d" % (i + 1), (a, FL + 1.5, z - 0.05), -PI / 2, None, t=0.0004)
    R.item("ларь морозильный"); R.box("powder_white", (0.68, 0.76, 1.6), (9.48, FL + 0.43, 1.72), b=0.02); R.box("powder_white", (0.7, 0.07, 1.62), (9.48, FL + 0.852, 1.72), b=0.016); R.box("plastic_grey", (0.665, 0.012, 1.585), (9.48, FL + 0.813, 1.72), b=0.003); R.box("plastic_black", (0.62, 0.05, 1.5), (9.48, FL + 0.026, 1.72), b=0.004); R.box("plastic_grey", (0.03, 0.03, 0.22), (9.12, FL + 0.85, 1.72), b=0.008); R.box("plastic_black", (0.004, 0.14, 0.24), (9.1405, FL + 0.16, 2.3), b=0.001)
    R.item("стеллаж кладовой"); a, c, z0, z1 = 9.3, K1 - 0.02, 2.72, 4.72
    for (x, z) in ((a, z0), (c, z0), (a, z1), (c, z1), (a, (z0 + z1) / 2), (c, (z0 + z1) / 2)): R.box("galv", (0.035, 2.0, 0.035), (x + (0.0175 if x == a else -0.0175), FL + 1.0, z + (0.0175 if z == z0 else -0.0175 if z == z1 else 0)), b=0.002)
    lv = [FL + 0.15, FL + 0.62, FL + 1.1, FL + 1.58]
    for yy in lv: R.e("galv", a + 0.002, c - 0.002, yy - 0.03, yy, z0 + 0.002, z1 - 0.002, 0.002)
    R.item("запасы на стеллаже", "furn", False); xm = (a + c) / 2
    def bag(x, yy, z, sx, sy, sz, m, ry=0.0):
        P, N, F = ico(3); Q = np.sign(P) * np.abs(P) ** 0.55; Q = Q * (1 + 0.025 * np.sin(P[:, :1] * 11) * np.sin(P[:, 2:3] * 13 + yy * 9) + 0.02 * np.sin(P[:, 1:2] * 17)); Q = Q * V(sx, sy, sz) / 2 / np.abs(Q).max(0); g = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); fn = np.zeros_like(Q); [np.add.at(fn, F[:, k], g) for k in range(3)]; O = rot(0, ry); R.add(m, Q @ O.T + V(x, yy + sy / 2, z), fn @ O.T, F, P[:, [2, 1]])
    for i in range(3): bag(xm, lv[0], 2.98 + i * 0.36, 0.42, 0.22, 0.33, "sack", 0.03 * i)
    bag(xm, lv[0] + 0.212, 3.16, 0.42, 0.2, 0.33, "sack", 0.1); R.scan(S, "plastic_container", (xm, lv[0], 4.32), PI / 2, 0.68)
    for i, z in enumerate((2.98, 3.4)): R.scan(S, "cardboard_box_01", (xm - 0.0, lv[1] + 0.153, z), 0.03 * i, 0.85)
    for i in range(4):
        for k in range(2): R.lathe("can", [(0, 0), (0.049, 0), (0.0505, 0.003), (0.0485, 0.006), (0.0485, 0.112), (0.0505, 0.115), (0.049, 0.118), (0.047, 0.115), (0, 0.115)], (a + 0.1 + k * 0.12, lv[1], 3.85 + i * 0.115), 28)
    for i in range(3): R.scan(S, "russian_food_cans_01", (xm, lv[1], 4.38 + i * 0.1), PI / 2, 2.4) if i % 2 == 0 else None
    R.scan(S, "plastic_crate_02", (xm, lv[2], 3.02), PI / 2, 0.95); R.scan(S, "cardboard_box_01", (xm, lv[2] + 0.144, 3.5), 0.05, 0.8)
    for i in range(5): bag(a + 0.13 + (i % 2) * 0.17, lv[2], 3.86 + (i // 2) * 0.13, 0.13, 0.2, 0.1, "paper_bag", 0.1 * i)
    for i in range(3): R.lathe("plastic_white", [(0, 0), (0.09, 0), (0.1, 0.01), (0.112, 0.2), (0.118, 0.205), (0.118, 0.222), (0.11, 0.23), (0, 0.232)], (xm, lv[2], 4.24 + i * 0.0 if i == 0 else 4.24 + 0.24 * (i == 1) + 0.0 * i), 32) if i < 2 else None
    for i, z in enumerate((3.05, 3.55, 4.25)): R.scan(S, "cardboard_box_01", (xm, lv[3] + 0.144, z), 0.06 * (i - 1), 0.8)
    # ---- моечная у окна приёма посуды
    y = ptable(R, 2.16, 2.78, 2.62, 3.93, "стол грязной посуды", h=0.86); R.item("грязная посуда", "furn", False)
    for i in range(3): tray(R, 2.46, y + i * 0.021, 3.2, 0.03 * i + PI / 2)
    for i in range(6): plate(R, 2.44, y + 0.0451 + i * 0.0088, 3.2, 0.1)
    for i in range(3): bowl(R, 2.42, y + i * 0.0125, 3.68, 0.078, 0.045)
    x0, x1 = 2.2, 3.72; za, zb = 5.14, Z1 - 0.003; hs = [(x0 + 0.12, x0 + 0.68, za + 0.09, zb - 0.13), (x0 + 0.8, x0 + 1.36, za + 0.09, zb - 0.13)]; y = ptable(R, x0, x1, za, zb, "мойка двухсекционная", board="z+", holes=hs, shelf=False)
    for q in hs: tub(R, "steel_pot", q[0], q[1], y - 0.3, y - 0.004, q[2], q[3], 0.002); cx = (q[0] + q[1]) / 2; R.cyl("plastic_white", (cx, y - 0.5, 5.47), (cx, y - 0.298, 5.47), 0.024, 14); R.lathe("chrome", [(0.036, 0), (0.036, 0.002), (0, 0.0008)], (cx, y - 0.297, 5.47), 20)
    R.tube("plastic_white", [(x0 + 0.4, y - 0.47, 5.47), (x0 + 1.08, y - 0.47, 5.47), (x0 + 1.08, FL + 0.03, 5.47), (x0 + 1.08, FL, 5.47)], 0.022, 12, bend=0.03); tap(R, x0 + 0.4, y, 5.765, PI, 0.3, 0.24); cx = x0 + 1.08; R.cyl("chrome", (cx, y, 5.765), (cx, y + 0.6, 5.765), 0.012, 14); R.tube("chrome", [(cx, y + 0.58, 5.765), (cx, y + 0.86, 5.765), (cx, y + 0.86, 5.56), (cx, y + 0.5, 5.56)], 0.011, 12, bend=0.09, bs=8); R.lathe("steel_pot", [(0.017 + 0.0015 * (i % 2), i * 0.004) for i in range(70)], (cx, y + 0.5, 5.56), 14, sharp=0); R.cyl(BK, (cx, y + 0.5, 5.56), (cx, y + 0.38, 5.56), 0.016, 14); R.cyl("chrome", (cx, y + 0.38, 5.56), (cx, y + 0.355, 5.56), 0.022, 18, 0.028); R.box("chrome", (0.05, 0.02, 0.05), (cx, y + 0.02, 5.765), b=0.006)
    R.item("машина посудомоечная купольная"); a, c = 3.76, 4.42; bodyb(R, a, c, za, zb - 0.02, 0.84, y=0.12); R.e(ST, a + 0.02, c - 0.02, FL + 0.9, FL + 1.38, za + 0.02, zb - 0.06, 0.03); R.e(BK, a + 0.02, c - 0.02, FL + 0.84, FL + 0.9, za + 0.03, zb - 0.07, 0.002); R.tube("chrome", [(a - 0.012, FL + 1.3, zb - 0.1), (a - 0.012, FL + 1.12, za - 0.04), (c + 0.012, FL + 1.12, za - 0.04), (c + 0.012, FL + 1.3, zb - 0.1)], 0.0125, 12, bend=0.03); R.e(BK, a + 0.08, c - 0.08, FL + 0.7, FL + 0.8, za - 0.004, za + 0.002, 0.001)
    for k in range(3): R.cyl(("led_green", "plastic_white", "led_red")[k], (a + 0.18 + k * 0.09, FL + 0.75, za - 0.004), (a + 0.18 + k * 0.09, FL + 0.75, za - 0.012), 0.012, 16)
    R.box(ST, (0.16, 0.95, 0.05), ((a + c) / 2, FL + 1.125, zb - 0.03), b=0.004); y = ptable(R, 4.46, 5.28, za, zb, "стол чистой посуды", h=0.86, board="z+")
    R.item("чистая посуда", "furn", False)
    for (x, z, n_) in ((4.6, 5.3, 18), (4.84, 5.3, 14), (4.6, 5.55, 12)):
        for i in range(n_): plate(R, x, y + i * 0.0088, z, 0.105)
    for i in range(10): bowl(R, 4.86, y + i * 0.0125, 5.56, 0.078, 0.045)
    x, z = 5.12, 5.45; tub(R, "plastic_blue", x - 0.13, x + 0.13, y, y + 0.09, z - 0.22, z + 0.22, 0.005)
    for i in range(3):
        for j in range(5): glass(R, x - 0.08 + i * 0.08, y + 0.0052, z - 0.165 + j * 0.082)
    R.item("полка сушильная над мойкой", "wall")
    for yy in (1.95, 2.28):
        for q in np.linspace(0.03, 0.29, 7): R.cyl("chrome", (2.3, yy, Z1 - q), (3.66, yy, Z1 - q), 0.0045, 8)
        for x in (2.32, 2.98, 3.64): R.box(ST, (0.02, 0.018, 0.3), (x, yy - 0.012, Z1 - 0.15), b=0.002)
    for x in (2.32, 2.98, 3.64): R.box(ST, (0.025, 0.46, 0.012), (x, 2.12, Z1 - 0.006), b=0.002)
    R.item("посуда на сушильной полке", "wall", False)
    for i in range(23): R.stack.append((rot(0, PI / 2) @ rot(PI / 2 - 0.12), V(2.5 + i * 0.045, 1.955 + 0.1, Z1 - 0.16))); plate(R, 0, 0, 0, 0.1); R.stack.pop()
    for i in range(2): gn(R, 2.42 + i * 0.62, 2.92 + i * 0.62, Z1 - 0.3, Z1 - 0.02, 2.2848 + 0.066)
    # рукомойник для персонала, стол приёмки с весами, шкаф уборочный
    R.item("рукомойник персонала", "wall"); x, yt = 7.0, FL + 0.86; sheet(R, ST, x - 0.21, x + 0.21, 5.46, Z1, yt - 0.02, yt, [(x - 0.16, x + 0.16, 5.5, 5.74)]); tub(R, "steel_pot", x - 0.16, x + 0.16, yt - 0.14, yt - 0.004, 5.5, 5.74, 0.002); R.e(ST, x - 0.21, x + 0.21, yt - 0.17, yt - 0.02, 5.455, 5.46, 0.001); [R.e(ST, q, q + 0.004, yt - 0.17, yt - 0.02, 5.46, Z1) for q in (x - 0.21, x + 0.206)]; R.e(ST, x - 0.21, x + 0.21, yt, yt + 0.2, Z1 - 0.008, Z1); tap(R, x, yt, 5.785, PI, 0.18, 0.15); R.tube("chrome", [(x, yt - 0.138, 5.62), (x, yt - 0.33, 5.62), (x, yt - 0.33, Z1 - 0.004)], 0.016, 12, bend=0.04)
    R.item("мыло и полотенца персонала", "wall", False); R.box("plastic_white", (0.1, 0.2, 0.085), (x - 0.13, 1.62, Z1 - 0.055), b=0.016); R.box("plastic_white", (0.26, 0.34, 0.12), (x + 0.14, 1.72, Z1 - 0.06), b=0.022); R.box("paper", (0.2, 0.06, 0.004), (x + 0.14, 1.53, Z1 - 0.06), b=0.001)
    y = ptable(R, 7.45, 9.05, 5.2, Z1 - 0.003, "стол приёмки продуктов", board="z+"); R.item("весы и накладные", "furn", False); R.box("steel_pot", (0.36, 0.07, 0.36), (7.85, y + 0.045, 5.5), b=0.01); [R.cyl(BK, (7.85 + a_ * 0.14, y, 5.5 + b_ * 0.14), (7.85 + a_ * 0.14, y + 0.012, 5.5 + b_ * 0.14), 0.016, 12) for a_ in (-1, 1) for b_ in (-1, 1)]; R.cyl("steel_pot", (7.85, y + 0.05, 5.71), (7.85, y + 0.42, 5.71), 0.014, 12); R.box(BK, (0.22, 0.12, 0.05), (7.85, y + 0.47, 5.7), (0.25, 0, 0), 0.008); R.box("led_green", (0.13, 0.035, 0.002), (7.85, y + 0.478, 5.6745), (0.25, 0, 0), 0.0005)
    R.box("paper", (0.21, 0.004, 0.297), (8.35, y + 0.002, 5.5), (0, 0.12, 0), 0.0005); R.box("paper", (0.21, 0.002, 0.297), (8.37, y + 0.0052, 5.49), (0, -0.05, 0), 0.0005); R.cyl("plastic_blue", (8.42, y + 0.0105, 5.42), (8.33, y + 0.0105, 5.53), 0.0042, 8); R.scan(S, "cardboard_box_01", (8.8, y + 0.162, 5.5), 0.1, 0.9)
    R.item("шкаф уборочного инвентаря"); R.box("powder_grey", (0.62, 1.85, 0.46), (9.5, FL + 0.955, 5.6), b=0.005); R.box("plastic_black", (0.6, 0.03, 0.44), (9.5, FL + 0.015, 5.6), b=0.003); R.e("plastic_black", 9.4985, 9.5015, FL + 0.05, FL + 1.86, 5.3694, 5.3712, 0); sign(R, "clean", (9.35, FL + 1.55, 5.37), PI, None, t=0.0006); [R.box("chrome", (0.016, 0.12, 0.02), (9.5 + s * 0.035, FL + 1.0, 5.36), b=0.005) for s in (-1, 1)]
    for i in range(5): R.box("plastic_black", (0.16, 0.006, 0.002), (9.35 + (0.3 if i > 9 else 0), FL + 1.7 + i * 0.016, 5.3693), b=0.0005); R.box("plastic_black", (0.16, 0.006, 0.002), (9.65, FL + 1.7 + i * 0.016, 5.3693), b=0.0005)
    # ---- центральный стол, шпилька с противнями
    y = ptable(R, 4.4, 7.0, 1.3, 2.1, "стол центральный (выпечка)"); R.item("выпечка", "furn", False); R.box("oak_x", (1.0, 0.03, 0.66), (5.1, y + 0.015, 1.7), b=0.004); yy = y + 0.0301; P, N, F = ico(3)
    for i in range(9): t = nr.rand(3); R.add("food_dough", P * V(0.042, 0.026, 0.042) * (0.95 + 0.1 * t[0]) + V(4.8 + (i % 3) * 0.12, yy + 0.019, 1.55 + (i // 3) * 0.12), N, F)
    R.stack.append((rot(0, 0.35), V(5.4, yy + 0.03, 1.68))); R.stack.append((R.stack[-1][0] @ rot(0, 0, PI / 2), R.stack[-1][1])); R.lathe("oak_x", [(0, -0.21), (0.012, -0.205), (0.013, -0.15), (0.014, -0.145), (0.03, -0.14), (0.03, 0.14), (0.014, 0.145), (0.013, 0.15), (0.012, 0.205), (0, 0.21)], seg=24); R.stack.pop(); R.stack.pop()
    R.grid("food_flour", heap(nr, 0, 1, 0, 1, yy - 0.0012, 0.003, 24, 24, 0.0), 5.02, 5.3, 1.5, 1.86); R.lathe("steel_pot", [(0, 0), (0.09, 0), (0.1, 0.006), (0.15, 0.09), (0.16, 0.12), (0.168, 0.122), (0.155, 0.124), (0.145, 0.09), (0.09, 0.01), (0, 0.008)], (5.9, y, 1.62), 40); R.grid("food_flour", heap(nr, 0, 1, 0, 1, y + 0.05, 0.03, 14, 14), 5.81, 5.99, 1.53, 1.71)
    for k in range(2):
        x = 6.5; z = 1.7; yk = y + k * 0.0; 
    tub(R, "steel_dark", 6.22, 6.82, y, y + 0.025, 1.5, 1.9, 0.002)
    for i in range(6):
        for j in range(4): t = nr.rand(3); R.add("food_bun", P * V(0.041, 0.028, 0.041) * (0.95 + 0.1 * t[0]) + V(6.28 + i * 0.096, y + 0.023, 1.555 + j * 0.096), N, F, np.full((len(P), 2), t[1]))
    R.item("тележка-шпилька с противнями"); x0, x1, z0, z1 = 7.12, 7.58, 1.38, 2.02; [R.box("steel_pot", (0.025, 1.6, 0.025), (x, FL + 0.92, z), b=0.003) for x in (x0, x1) for z in (z0, z1)]
    for x in (x0, x1): R.box("steel_pot", (0.025, 0.025, z1 - z0), (x, FL + 1.71, (z0 + z1) / 2), b=0.003); R.box("steel_pot", (0.025, 0.025, z1 - z0), (x, FL + 0.13, (z0 + z1) / 2), b=0.003)
    for z in (z0, z1): R.box("steel_pot", (x1 - x0, 0.025, 0.025), ((x0 + x1) / 2, FL + 1.71, z), b=0.003); R.box("steel_pot", (x1 - x0, 0.025, 0.025), ((x0 + x1) / 2, FL + 0.13, z), b=0.003)
    for x in (x0, x1):
        for z in (z0, z1): R.cyl("rubber", (x - 0.012, FL + 0.05, z), (x + 0.012, FL + 0.05, z), 0.05, 24); R.box("galv", (0.034, 0.06, 0.05), (x, FL + 0.09, z), b=0.003)
    for k in range(10):
        yk = FL + 0.25 + k * 0.145
        for x, s in ((x0, 1), (x1, -1)): R.box("steel_pot", (0.022, 0.003, z1 - z0), (x + s * 0.022, yk, (z0 + z1) / 2), b=0.001)
        if k in (1, 2, 4, 5, 6, 8): tub(R, "steel_dark", x0 + 0.018, x1 - 0.018, yk + 0.0016, yk + 0.022, z0 + 0.02, z1 - 0.02, 0.0015)
        if k in (4, 5, 6):
            for i in range(4):
                for j in range(5): t = nr.rand(3); R.add("food_bun", P * V(0.04, 0.027, 0.04) * (0.95 + 0.1 * t[0]) + V(x0 + 0.08 + i * 0.1, yk + 0.021, z0 + 0.09 + j * 0.115), N, F, np.full((len(P), 2), t[1]))
    # трапы, электрощит, часы, таблички, ловушка насекомых
    R.item("трапы в полу", "arch")
    for (a, c, z0, z1) in ((5.85, 7.45, -1.95, -1.7), (2.5, 4.3, 4.78, 5.0)):
        sheet(R, "steel_pot", a, c, z0, z1, FL, FL + 0.002, [(a + 0.02, c - 0.02, z0 + 0.02, z1 - 0.02)]); R.e(BK, a + 0.02, c - 0.02, FL, FL + 0.0004, z0 + 0.02, z1 - 0.02, 0); n = int((c - a) / 0.03)
        for i in range(n): R.box("steel_pot", (0.008, 0.0016, z1 - z0 - 0.04), (a + 0.03 + i * 0.03, FL + 0.0012, (z0 + z1) / 2), b=0.0003)
    R.item("щит электрический кухни", "wall", False); R.box("powder_grey", (0.14, 0.7, 0.5), (K0 + 0.07, 2.05, -4.55 + 0.0), b=0.006); R.box("plastic_black", (0.012, 0.05, 0.02), (K0 + 0.143, 2.05, -4.35), b=0.003); sign(R, "volt", (K0 + 0.14, 2.2, -4.6), PI / 2, None, t=0.0008)
    R.item("ловушка насекомых", "wall", False); R.box("powder_white", (0.12, 0.3, 0.5), (K1 - 0.06, 2.62 + 0.3, -4.1), b=0.01); [R.box("lamp_uv", (0.02, 0.018, 0.42), (K1 - 0.115, 2.84 + k * 0.12, -4.1), b=0.006) for k in range(2)]; [R.box("powder_white", (0.006, 0.26, 0.004), (K1 - 0.127, 2.92, -4.3 + k * 0.05), b=0.001) for k in range(9)]
    R.item("таблички кухни", "wall", False); sign(R, "exit", (6.0, 2.62, Z1), PI, "plastic_white", True, 0.03); sign(R, "z_cold", (5.5, 2.95, Z0), 0, None); sign(R, "z_wash", (3.4, 2.75, Z1), PI, None); sign(R, "z_veg", (K1, 2.98, -2.75), -PI / 2, None); sign(R, "hands", (x + 0 if False else 7.0, 2.12, Z1), PI, None); sign(R, "z_store", (K1, 2.75, 3.72), -PI / 2, None); sign(R, "boards", (2.65, 1.62, Z0), 0, "alu"); sign(R, "evac", (5.06, 1.72, Z1), PI, "alu") if False else None

def dynamic(R, S, rnd, nr):
    """Подвижные предметы: обед на подносе, пустой поднос, гастроёмкость — начало координат внизу посередине."""
    R.item("dyn_lunch"); tray(R, 0, 0, 0); y = 0.0031; bowl(R, -0.1, y, -0.05, 0.088, 0.052); soup_top(R, nr, -0.1, y + 0.043, -0.05, 0.08, "borsch"); plate(R, 0.1, y, 0.04, 0.115)
    a = 0.045; H = heap(nr, 0, 1, 0, 1, y + 0.0065, 0.022, 26, 26, 0.0); R.grid("food_puree", H, 0.02, 0.115, -0.02, 0.09); P, N, F = ico(3); R.add("food_cutlet", P * (1 + 0.04 * np.sin(P[:, :1] * 19) * np.sin(P[:, 2:3] * 17)) * V(0.045, 0.015, 0.028) @ rot(0, 0.9).T + V(0.155, y + 0.021, 0.05), N @ rot(0, 0.9).T, F); scatter(R, nr, "food_salad" if False else "food_cucumber", 0.09, 0.14, -0.04, -0.01, np.full((4, 4), y + 0.012), 12, I1, (0.014, 0.002, 0.014), 0.3, 0.1, 0.006)
    bread(R, rnd, 0.15, y, -0.1, 0.4); bread(R, rnd, 0.156, y + 0.0112, -0.102, 0.7, True); fork(R, -0.02, y, 0.13, 0.05); fork(R, -0.02, y, 0.105, -0.03, True); R.box("paper", (0.1, 0.0016, 0.1), (-0.16, y + 0.0008, 0.1), (0, 0.2, 0), 0.0004)
    R.item("dyn_tea"); glass(R, 0, 0, 0, 0.034, 0.1, "drink_tea"); R.lathe("chrome", [(0.037, 0.0), (0.0385, 0.004), (0.036, 0.008), (0.0385, 0.062), (0.037, 0.064), (0.0345, 0.008)], (0, 0, 0), 28); R.tube("chrome", [(0.036, 0.056, 0), (0.066, 0.056, 0), (0.066, 0.016, 0), (0.036, 0.016, 0)], 0.0028, 8, bend=0.016)
    R.item("dyn_tray"); tray(R, 0, 0, 0)
    R.item("dyn_gn"); gn(R, -0.26, 0.26, -0.16, 0.16, 0.1, 0.1); food(R, nr, "buck", -0.258, 0.258, -0.158, 0.158, 0.092)

def build(ph, sg):
    SG.clear(); SG.update(sg); LAMPS.clear(); S = scan_load(ph, SCANS); rnd = random.Random(11); nr = np.random.RandomState(5); R = Room()
    shell(R); ceiling(R); windows(R); trims(R); tables(R, S, rnd); entry(R, S, rnd); serving(R, S, rnd, nr); kitchen(R, S, rnd, nr); R.done()
    D = Room(); dynamic(D, S, rnd, nr); D.done(); return R, D, list(LAMPS)

# окна и двери, через которые идёт дневной свет: (центр, нормаль внутрь, ширина, высота)
PORTALS = [(((a + b) / 2, (c + d) / 2, Z0 - 0.045), (0, 0, 1), b - a, d - c) for a, b, c, d in VF + KF] + [(((a + b) / 2, (c + d) / 2, Z1 + 0.045), (0, 0, -1), b - a, d - c) for a, b, c, d in WB + KB] + \
    [((X0 - 0.045, (c + d) / 2, (a + b) / 2), (1, 0, 0), b - a, d - c) for a, b, c, d in VE] + [((K1 + 0.045, (c + d) / 2, (a + b) / 2), (-1, 0, 0), b - a, d - c) for a, b, c, d in KE] + \
    [((s * 1.53, 1.75, -7.0), (-s, 0, 0), 1.5, 1.7) for s in (-1, 1)] + [((0, 1.4, -7.95), (0, 0, 1), 1.8, 2.2)]
def inside(p): return (X0 - 0.049 < p[0] < K1 + 0.049 and FL - 0.002 < p[1] < CE + 0.002 and Z0 - 0.049 < p[2] < Z1 + 0.049) or (abs(p[0]) < 1.481 and FL - 0.002 < p[1] < 2.802 and -7.95 < p[2] <= Z0)

ZONES = [dict(name="зал", box=[X0, FL, Z0, X1 + 0.07, CE, Z1]), dict(name="кухня", box=[K0 - 0.07, FL, Z0, K1, CE, Z1]), dict(name="тамбур", box=[-1.48, FL, -7.88, 1.48, 2.8, Z0])]
def zone(p): return 2 if p[2] < Z0 - 0.02 else 1 if p[0] > 2.06 else 0
def zonev(p): return np.where(p[:, 2] < Z0 - 0.02, 2, np.where(p[:, 0] > 2.06, 1, 0))
AVG_MATS = ("floor_hall",)
def retouch(n, a):
    """Убрать с текстур сканов чужие названия."""
    if n == "wall_clock":
        import cv2; m = np.zeros(a.shape[:2], 'u1'); m[608:664, 246:314] = 255; return cv2.inpaint(a, m, 5, cv2.INPAINT_TELEA)
    return a
