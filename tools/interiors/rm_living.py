"""Жилая комната городка (модуль 6,06 × 2,44 м, на двоих) — четыре варианта обстановки: a — водители (заправлено, гитара, рабочая куртка),
b — механики (магнитола, шляпа, резиновые сапоги), c — женская, d — свободная, подготовлена к заселению. Модули rm_living_<x>.py вызывают setup(x).
Оси — модели room_living: дверь в торце −x, окно в торце +x, y = 0 — земля. Кровати — вдоль одной стены (головами к общей тумбочке),
шкафы у двери, вдоль другой стены вешалка, холодильник, стол, комод; проход 0,9 м от двери до окна. m = −1 — зеркальный вариант."""
import math, os, random, sys
import numpy as np
from rlib import *
import rlib, rm_lib as L
from rm_lib import win, radiator, helmet, jacket, casing, skirt, at, detector, sign, sheet, socket, glass
from rm_office import *
import rm_abk
from rm_abk_rooms import boot
PI = math.pi; F, C = 0.36, 2.55; X0, X1, Z0, Z1 = -2.96, 2.96, -1.15, 1.15; DR = (-0.45, 0.45, F, 2.4); WO = (-0.6, 0.6, 1.05, 2.05); LX = (-1.45, 1.25)
BD = dict(np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bed.npz")))
VAR = dict(a=dict(m=1, wall="paint_white", acc="paint_sage", dv=(("made", "duvet_blue"), ("made2", "duvet_grey")), cur="curtain", rug="rug_grey", body="oak_x", seat="fabric_navy"),
           b=dict(m=-1, wall="paint_white", acc="paint_blue", dv=(("loose", "duvet_grey"), ("made", "duvet_check")), cur="curtain_grey", rug="rug_navy", body="walnut_x", seat="fabric_grey"),
           c=dict(m=1, wall="paint_sand", acc="paint_white", dv=(("made", "duvet_rose"), ("made", "duvet_sand")), cur="curtain_rose", rug="rug_sand", body="oak_x", seat="fabric_grey"),
           d=dict(m=-1, wall="paint_white", acc="paint_sand", dv=((None, None), (None, None)), cur="curtain_grey", rug=None, body="oak_x", seat="fabric_navy"))
SCANS = {"a": ["Ukulele_01", "football", "alarm_clock_01"], "b": ["boombox", "fishermans_hat", "alarm_clock_01"], "c": ["throw_pillows_01", "potted_plant_02", "alarm_clock_01", "wicker_basket_01"], "d": ["potted_plant_02"]}
LAMPS = []

def cl(R, key, m, pos, mir=False, k=(1, 1, 1), ry=0.0):
    """Предмет из расчёта ткани (bed_pbd.py)."""
    P, N, Fc, U = (BD[key + q].astype(float) for q in ("_P", "_N", "_F", "_U")); s = V(-1 if mir else 1, 1, 1); Fc = Fc.astype(int); O = rot(0, ry); R.add(m, P * s * V(*k) @ O.T + V(*pos), N * s / V(*k) @ O.T, Fc[:, ::-1] if mir else Fc, U * V(k[0], k[2]))
def bed(R, f, side, dv, body, pil="pillow1", spread=True):
    """Кровать 0,80 × 1,90: изголовье −z, стена со стороны side·x. Верх матраса 0,50."""
    item(R, "кровать", f)
    for z, h in ((-0.985, 0.92), (0.985, 0.60)): R.box(body, (0.84, h - 0.02, 0.022), (0, 0.02 + (h - 0.02) / 2, z), b=0.004); [R.cyl(BK, (s * 0.37, 0, z), (s * 0.37, 0.021, z), 0.013, 12) for s in (-1, 1)]
    for s in (-1, 1): R.box(body, (0.02, 0.15, 1.948), (s * 0.408, 0.285, 0), b=0.003)
    [R.box("oak_x", (0.796, 0.016, 0.07), (0, 0.328, -0.88 + i * 0.16), b=0.002) for i in range(12)]; [R.box(body, (0.022, 0.04, 1.94), (s * 0.387, 0.3, 0), b=0.002) for s in (-1, 1)]
    item(R, "матрас", f, 0, 0.337); w, d, t = 0.785, 1.9, 0.163; pad(R, "linen_white", w, d, t, lambda a, b, h: np.stack([a, t / 2 + h, b], -1), 26)
    if not spread: return
    item(R, "подушка", f, 0, 0.5025, -0.685, col=False); cl(R, pil, "linen_white", (0, 0, 0), ry=PI / 2 + 0.05 * side)
    item(R, "одеяло", f, 0, 0.5, 0, col=False); cl(R, dv[0], dv[1], (0, 0.0, 0), side > 0)
def stack(R, f, y, rnd):
    """Чистое бельё стопкой и полотенца на матрасе."""
    item(R, "комплект белья", f, 0.05, y, 0.42, 0.06, col=False); yy = 0.0
    for w, d, t, m in ((0.52, 0.38, 0.075, "duvet_grey"), (0.46, 0.34, 0.035, "linen_white"), (0.45, 0.33, 0.03, "linen_white"), (0.36, 0.26, 0.032, "towel_blue"), (0.35, 0.25, 0.028, "towel_white")):
        a = rnd.uniform(-0.04, 0.04); o = yy
        L.folded(R, m, w, d, t - 0.0005, o, a, 4 if t > 0.05 else 3, int(yy * 1000))
        yy += t
def nstand(R, f, body):
    item(R, "тумбочка", f); w, h, d = 0.42, 0.52, 0.38; R.e(body, -w / 2, w / 2, 0.05, h - 0.02, -d / 2, d / 2 - 0.02, 0.0015); R.e(BK, -w / 2 + 0.015, w / 2 - 0.015, 0, 0.05, -d / 2 + 0.01, d / 2 - 0.05, 0); R.e(body, -w / 2 - 0.004, w / 2 + 0.004, h - 0.02, h, -d / 2, d / 2 + 0.004, 0.002)
    for a, b in ((0.053, 0.325), (0.329, 0.497)): R.e(body, -w / 2 + 0.002, w / 2 - 0.002, a, b, d / 2 - 0.0195, d / 2, 0.0015); R.cyl("chrome", (0, b - 0.045, d / 2), (0, b - 0.045, d / 2 + 0.022), 0.0095, 16)
def minifridge(R, f):
    item(R, "холодильник", f); w, h, d = 0.48, 0.84, 0.46; R.box(WH, (w, h - 0.03, d - 0.052), (0, (h + 0.03) / 2, -0.026), b=0.006); [R.cyl(BK, (a * 0.19, 0, b * 0.17), (a * 0.19, 0.031, b * 0.17 ), 0.018, 12) for a in (-1, 1) for b in (-1, 1)]
    R.box(WH, (w, h - 0.06, 0.045), (0, (h + 0.06) / 2 - 0.002, d / 2 - 0.0225), b=0.009); R.box("plastic_grey", (0.018, 0.2, 0.012), (0.21, 0.66, d / 2 + 0.001), b=0.004); R.box("alu", (0.07, 0.014, 0.0015), (-0.15, 0.78, d / 2 + 0.0004), b=0.0004)
def stool(R, f, x=0.0, z=0.0, a=0.0, m="fabric_grey"):
    item(R, "табурет", f, x, 0, z, a); [R.tube(PB, [(s * 0.165, 0, 0.15), (s * 0.15, 0.425, 0.13), (s * 0.15, 0.425, -0.13), (s * 0.165, 0, -0.15)], 0.0105, 10, bend=0.035) for s in (-1, 1)]; [R.cyl(PB, (-0.153, 0.32, q * 0.135), (0.153, 0.32, q * 0.135), 0.007, 8) for q in (-1, 1)]; [R.cyl(BK, (s * 0.165, 0, q * 0.15), (s * 0.165, 0.012, q * 0.15), 0.014, 12) for s in (-1, 1) for q in (-1, 1)]; pad(R, m, 0.34, 0.31, 0.045, lambda a_, b, h: np.stack([a_, 0.457 + h, b], -1), 16)
def dtable(R, f, w, top):
    """Стол у стены, глубина 0,44: столешница, царга, четыре ножки у углов."""
    item(R, "стол письменный", f); d = 0.44; h = 0.75; R.e(top, -w / 2, w / 2, h - 0.026, h, -d / 2, d / 2, 0.0025); L.legs(R, -w / 2 + 0.02, w / 2 - 0.02, -d / 2 + 0.02, d / 2 - 0.02, 0, h - 0.026, 0.032, PB); R.e(PB, -w / 2 + 0.053, w / 2 - 0.053, h - 0.086, h - 0.026, -d / 2 + 0.03, -d / 2 + 0.042, 0.001); R.e(PB, -w / 2 + 0.053, w / 2 - 0.053, h - 0.056, h - 0.026, d / 2 - 0.042, d / 2 - 0.03, 0.001)
def laptop(R, f, x, y, z, a=0.0, key="c_lap", closed=False):
    item(R, "ноутбук", f, x, y, z, a, col=False); w, d = 0.36, 0.245; R.box("alu_dark", (w, 0.016, d), (0, 0.011, 0), b=0.004); [R.cyl(BK, (s * 0.15, 0, q * 0.1), (s * 0.15, 0.004, q * 0.1), 0.007, 10) for s in (-1, 1) for q in (-1, 1)]
    if closed: R.box("alu_dark", (w, 0.007, d), (0, 0.0232, 0), b=0.003); R.box("alu", (0.05, 0.0008, 0.03), (0, 0.0269, 0), b=0.0003); return
    [R.box("key", (0.0175, 0.0022, 0.0165), (-0.147 + i * 0.021, 0.0195, -0.085 + j * 0.0205), b=0.0008) for j in range(5) for i in range(15)]; R.box("key", (0.12, 0.0022, 0.0165), (-0.02, 0.0195, 0.0175), b=0.0008); R.box("hpl_dark", (0.105, 0.0008, 0.066), (-0.01, 0.0193, 0.074), b=0.0003)
    with at(R, (0, 0.021, -d / 2 + 0.004), rot(-0.32)): R.box("alu_dark", (w, 0.236, 0.006), (0, 0.118, -0.003), b=0.0025); (pic(R, key, (-0.17, 0.014, 0.0004), (0.17, 0.014, 0.0004), (0.17, 0.2265, 0.0004), (-0.17, 0.2265, 0.0004)) if key else R.box("lcd_off", (0.34, 0.2125, 0.001), (0, 0.12, 0.0002), b=0.0003))
def thermos(R, f, x, y, z, m="steel_dark"): item(R, "термос", f, x, y, z, col=False); R.lathe(m, [(0, 0), (0.036, 0), (0.038, 0.003), (0.038, 0.19), (0.03, 0.212), (0.0295, 0.222)], (0, 0, 0), 32); R.lathe("steel_pot", [(0.034, 0.214), (0.0345, 0.218), (0.0345, 0.268), (0.032, 0.273), (0, 0.274)], (0, 0, 0), 32)
def phone_s(R, f, x, y, z, a): item(R, "телефон", f, x, y, z, a, col=False); R.box(BK, (0.074, 0.008, 0.156), (0, 0.004, 0), b=0.003); R.box("lcd_off", (0.068, 0.0006, 0.148), (0, 0.0081, 0), b=0.0002); R.tube("plastic_white", [(0, 0.004, 0.078), (0, 0.004, 0.11), (0.06, 0.0035, 0.15), (0.13, 0.0035, 0.1), (0.12, 0.0035, -0.06)], 0.0018, 6, bend=0.05)
def phones(R, f, x, y, z, a):
    item(R, "наушники", f, x, y, z, a, col=False); t = np.linspace(0, PI, 15); R.tube(BK, [(0.082 * math.cos(q), 0.016 + 0.0 * q, -0.04 - 0.095 * math.sin(q)) for q in t], 0.0075, 10)
    for s in (-1, 1): R.lathe(BK, [(0, 0.0), (0.034, 0.0), (0.038, 0.006), (0.038, 0.022), (0.03, 0.032), (0, 0.033)], (s * 0.076, 0.0, -0.02), 28); R.lathe("leather_dark", [(0.018, 0.034), (0.025, 0.04), (0.033, 0.036), (0.037, 0.026)], (s * 0.076, 0, -0.02), 26)
def slippers(R, f, x, z, a, m, rnd):
    item(R, "тапочки", f, x, 0, z, a, col=False)
    for s in (-1, 1):
        with at(R, (s * 0.062, 0, rnd.uniform(-0.02, 0.02)), rnd.uniform(-0.06, 0.06)):
            pad(R, "rubber", 0.095, 0.265, 0.02, lambda a_, b, h: np.stack([a_ * (1 - 0.18 * (b > 0) * 0 - 0.10 * np.cos((b + 0.02) * 14)), 0.0105 + h, b], -1), 14); u = np.linspace(0, PI, 17); v = np.linspace(-0.118, -0.005, 9); U, Vv = np.meshgrid(u, v, indexing='ij'); r = 0.045 * np.sqrt(np.clip(1 - ((Vv + 0.02) / 0.108) ** 2 * (Vv < -0.02), 0.02, 1)); h = 0.018 + 0.034 * np.clip((Vv + 0.125) / 0.10, 0, 1); P = np.stack([r * np.cos(U), 0.013 + h * np.sin(U), Vv], -1).reshape(-1, 3); n, k = U.shape; i, j = np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing='ij'); q = (i * k + j).ravel(); Fc = np.concatenate([np.stack([q, q + 1, q + k], 1), np.stack([q + 1, q + k + 1, q + k], 1)]); N = np.stack([np.cos(U), np.sin(U), 0 * U], -1).reshape(-1, 3); g = np.cross(P[Fc[0, 1]] - P[Fc[0, 0]], P[Fc[0, 2]] - P[Fc[0, 0]]) @ N[Fc[0, 0]]; Fc = Fc if g > 0 else Fc[:, ::-1]; R.add(m, P, N, Fc, np.stack([U * 0.05, Vv], -1).reshape(-1, 2)); R.add(m, P - N * 0.003, -N, Fc[:, ::-1], np.stack([U * 0.05, Vv], -1).reshape(-1, 2))
def sneakers(R, f, x, y, z, a, m1="plastic_white", m2="fabric_navy"):
    item(R, "кроссовки", f, x, y, z, a, col=False)
    for s in (-1, 1):
        with at(R, (s * 0.058, 0, 0), s * 0.03):
            pad(R, m1, 0.092, 0.285, 0.03, lambda a_, b, h: np.stack([a_ * (1 - 0.10 * np.cos((b - 0.02) * 13)), 0.0155 + h + 0.008 * np.clip((b - 0.08) / 0.06, 0, 1), b], -1), 16); t = np.linspace(-0.135, 0.128, 14); hh = np.interp(t, [-0.135, -0.09, -0.02, 0.05, 0.128], [0.085, 0.09, 0.082, 0.045, 0.018]); ww = np.interp(t, [-0.135, -0.09, 0.03, 0.09, 0.128], [0.026, 0.036, 0.04, 0.036, 0.018]); u = np.linspace(0, PI, 15); P = np.stack([np.outer(ww, np.cos(u)), 0.028 + np.outer(hh - 0.0, np.sin(u) ** 0.8), np.repeat(t[:, None], 15, 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(13), np.arange(14), indexing='ij'); q = (i * 15 + j).ravel(); Fc = np.concatenate([np.stack([q, q + 1, q + 15], 1), np.stack([q + 1, q + 16, q + 15], 1)]); g = np.cross(P[Fc[:, 1]] - P[Fc[:, 0]], P[Fc[:, 2]] - P[Fc[:, 0]]); N = np.zeros_like(P); [np.add.at(N, Fc[:, e], g) for e in range(3)]; o = 1 if (N[7::15, 1]).sum() > 0 else -1; R.add(m2, P, N * o, Fc if o > 0 else Fc[:, ::-1], P[:, [2, 1]] * 3)
            for (zz, w0) in ((-0.137, 0.026),): R.box(m2, (0.05, 0.075, 0.006), (0, 0.065, zz + 0.002), b=0.003)
            [R.cyl("plastic_white", (-0.022, 0.075 + k * 0.0085, 0.052 - k * 0.018), (0.022, 0.075 + k * 0.0085, 0.052 - k * 0.018), 0.0022, 6) for k in range(4)]
def suitcase(R, f, x, z, a, m="hpl_navy2"):
    """Чемодан на колёсиках, стоит на полу боком к стене или лежит под кроватью (лёжа: высота 0,235)."""
    item(R, "чемодан", f, x, 0, z, a, col=False); w, d, h = 0.42, 0.62, 0.225; R.box(m, (w, h - 0.004, d), (0, h / 2 + 0.003, 0), b=0.03); R.box(BK, (w + 0.002, 0.012, d + 0.002), (0, h / 2 + 0.003, 0), b=0.005); [R.box(m, (0.018, h + 0.004, d - 0.08), (-0.14 + i * 0.07, h / 2 + 0.003, 0), b=0.004) for i in range(5)]; [R.cyl(BK, (s * 0.17, h * q + 0.003, d / 2 - 0.002), (s * 0.17, h * q + 0.003, d / 2 + 0.035), 0.021, 14) for s in (-1, 1) for q in (0.16, 0.84)]; R.tube(BK, [(-0.07, h / 2 + 0.021, -d / 2 + 0.004), (-0.07, h / 2 + 0.021, -d / 2 - 0.028), (0.07, h / 2 + 0.021, -d / 2 - 0.028), (0.07, h / 2 + 0.021, -d / 2 + 0.004)], 0.008, 10, bend=0.02)
def towel(R, f, x, y, z, m, w=0.3, h=0.62, rnd=random):
    """Полотенце, сложенное вдвое на крючке: верх — в точке, книзу расходится складками."""
    item(R, "полотенце", f, x, y, z, col=False); n, k = 40, 22; t = np.linspace(0, 1, k); a = np.linspace(0, 2 * PI, n, endpoint=False); ph = rnd.uniform(0, 6); W = 0.5 * w * (0.16 + 0.84 * np.clip(t * 2.6, 0, 1) ** 0.7); D = 0.012 + 0.03 * np.clip(t * 3, 0, 1)
    P = np.stack([np.outer(W, np.cos(a)) , -h * np.repeat(t[:, None], n, 1) + 0.0, np.outer(D, np.sin(a)) * (1 + 0.35 * np.sin(3 * a + ph)) + 0.014 * np.sin(np.outer(W, np.cos(a)) * 46 + ph) * np.clip(t * 2, 0, 1)[:, None]], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing='ij'); q = (i * n + j).ravel(); q2 = (i * n + (j + 1) % n).ravel(); Fc = np.concatenate([np.stack([q, q2, q + n], 1), np.stack([q2, q2 + n, q + n], 1)]); g = np.cross(P[Fc[:, 1]] - P[Fc[:, 0]], P[Fc[:, 2]] - P[Fc[:, 0]]); N = np.zeros_like(P); [np.add.at(N, Fc[:, e], g) for e in range(3)]
    o = 1 if (N[:, 2] * P[:, 2]).sum() > 0 else -1; R.add(m, P, N * o, Fc if o > 0 else Fc[:, ::-1], P[:, [0, 1]] * 2.0); c = np.vstack([P[-n:], P[-n:].mean(0)]); s = np.arange(n); f_ = np.stack([s, (s + 1) % n, np.full(n, n)], 1); nn = np.cross(c[f_[0, 1]] - c[f_[0, 0]], c[n] - c[f_[0, 0]]); R.add(m, c, np.repeat([[0, -1.0, 0]], n + 1, 0), f_ if nn[1] < 0 else f_[:, ::-1])
def drape(R, mat, x, z0, z1, y0, y1, folds=7, amp=0.022, seed=0):
    """Штора вдоль торцевой стены (плоскость x): складки сверху чаще и мельче, книзу расходятся."""
    r = np.random.default_rng(seed); n, k = folds * 12 + 1, 14; t = np.linspace(0, 1, n); v = np.linspace(0, 1, k); T, Vv = np.meshgrid(t, v, indexing='ij'); ph = r.uniform(0, 6, 3); A = amp * (0.75 + 0.45 * Vv) * (1 + 0.25 * np.sin(T * 9 + ph[0])); X = x + A * np.sin(2 * PI * folds * T + 0.5 * np.sin(T * 7 + ph[1]) + 0.25 * np.sin(Vv * 4 + ph[2])); Z = z0 + (z1 - z0) * T + 0.010 * np.sin(4 * PI * folds * T) + 0.012 * np.sin(Vv * 3 + ph[0]) * np.sin(T * PI); P = np.stack([X, y1 + (y0 - y1) * Vv, Z], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing='ij'); q = (i * k + j).ravel(); Fc = np.concatenate([np.stack([q, q + 1, q + k], 1), np.stack([q + 1, q + k + 1, q + k], 1)]); g = np.cross(P[Fc[:, 1]] - P[Fc[:, 0]], P[Fc[:, 2]] - P[Fc[:, 0]]); N = np.zeros_like(P); [np.add.at(N, Fc[:, e], g) for e in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True); U = np.stack([T * (z1 - z0) * 2.2, Vv * (y1 - y0)], -1).reshape(-1, 2); R.add(mat, P + N * 0.0008, N, Fc, U); R.add(mat, P - N * 0.0008, -N, Fc[:, ::-1], U)
def tvstand(R, f, y, key):
    item(R, "телевизор", f, 0, y, 0.0, col=False); w = 0.70; [R.box(BK, (0.03, 0.012, 0.2), (s * 0.24, 0.006, 0.0), b=0.004) for s in (-1, 1)]; [R.box(BK, (0.022, 0.06, 0.016), (s * 0.24, 0.04, -0.012), b=0.003) for s in (-1, 1)]; screen(R, key, w, w * 0.5625, (0, 0.066 + w * 0.28125, 0.012), 0, 0, 0.007, 0.024, True); R.tube(BK, [(0.1, 0.16, -0.035), (0.1, 0.1, -0.05), (0.2, 0.005, -0.07), (0.33, 0.004, -0.1)], 0.003, 6, bend=0.05)
def remote(R, f, x, y, z, a): item(R, "пульт", f, x, y, z, a, col=False); R.box(BK, (0.042, 0.016, 0.165), (0, 0.008, 0), b=0.005); [R.box("key", (0.007, 0.0016, 0.007), (-0.012 + i * 0.012, 0.0165, -0.055 + j * 0.013), b=0.0005) for i in range(3) for j in range(7)]; R.box("plastic_red", (0.008, 0.0016, 0.008), (0, 0.0165, -0.071), b=0.0005)
def books(R, f, x, y, z, rnd, n=6, h=0.21, lean=True):
    """Книги корешками к +z от x вправо, последняя прислонена."""
    item(R, "книги", f, 0, y, z, col=False); X = x
    for i in range(n):
        t = rnd.uniform(0.016, 0.042); hh = h * rnd.uniform(0.84, 1.04); d = hh * 0.68; m = rnd.choice(("hpl_navy", "plastic_red", "hpl_sage", "leather_dark", "hpl_dark", "plastic_green", "box_kraft", "hpl_white")); a = -0.2 if lean and i == n - 1 else 0.0
        with at(R, (X + (hh * 0.21 if a else 0), 0, 0), rot(0, 0, -a)): R.box(m, (t, hh, 0.002), (t / 2, hh / 2, d / 2), b=0.0008); [R.box(m, (0.0022, hh, d), (q, hh / 2, 0), b=0.0006) for q in (0.0012, t - 0.0012)]; R.box("paper", (t - 0.005, hh - 0.008, d - 0.006), (t / 2, hh / 2, 0), b=0.0004)
        X += t + 0.001
    return X
def frame_photo(R, f, x, y, z, a, key, w=0.15, stand=True):
    item(R, "фотография в рамке", f, x, y, z, a, "furn" if stand else "wall", False); _, _, _, _, W, H = L.SG[key]; h = w * H / W
    with at(R, (0, h / 2 + 0.014, 0), rot(-0.2)) if stand else at(R, (0, 0, 0.007)):
        for sx, sy, p, q in ((0, 1, w + 0.026, 0.013), (0, -1, w + 0.026, 0.013), (1, 0, 0.013, h), (-1, 0, 0.013, h)): R.box("oak_x", (p, q, 0.014), (sx * (w / 2 + 0.0065), sy * (h / 2 + 0.0065), 0), b=0.002)
        pic(R, key, (-w / 2, -h / 2, 0.002), (w / 2, -h / 2, 0.002), (w / 2, h / 2, 0.002), (-w / 2, h / 2, 0.002), ""); R.box("box_kraft", (w, h, 0.003), (0, 0, -0.003), b=0.0004)
        if stand: R.box(BK, (0.03, h * 0.7, 0.003), (0, -h * 0.12 , -0.034), (0.42, 0, 0), 0.001)
def bra(R, f, x, y):
    """Светильник для чтения у изголовья (выключен)."""
    item(R, "бра", f, x, y, 0, kind="wall", col=False); R.box("powder_white", (0.07, 0.11, 0.018), (0, 0, 0.009), b=0.004); R.tube("chrome", [(0, 0.01, 0.018), (0, 0.02, 0.07), (0, 0.09, 0.10)], 0.0055, 10, bend=0.03); R.lathe("powder_white", [(0.022, 0.0), (0.026, 0.004), (0.056, 0.085), (0.054, 0.085), (0.022, 0.006)], (0, 0.11, 0.10), 28, (PI + 0.35, 0, 0)); R.lathe("opal", [(0, 0.03), (0.018, 0.034), (0.024, 0.052), (0.018, 0.07), (0, 0.075)], (0, 0.11, 0.10), 18, (PI + 0.35, 0, 0))
def chest(R, f, w, body): item(R, "комод", f); cab(R, w, 0.76, 0.42, 2, body, body, top=body, drawers=4)
def shelfunit(R, f, w, h, d, body):
    """Стеллаж открытый с задней стенкой; возвращает высоты полок."""
    item(R, "стеллаж открытый", f); ys = [0.05, 0.42, 0.79, 1.13, 1.45]
    for s in (-1, 1): R.box(body, (0.018, h, d), (s * (w / 2 - 0.009), h / 2, 0), b=0.0015)
    [R.box(body, (w - 0.037, 0.018, d - 0.006), (0, y - 0.009, 0.0), b=0.001) for y in ys]; R.box(body, (w - 0.037, h - 0.06, 0.004), (0, h / 2 + 0.03, -d / 2 + 0.004), b=0.0005); return ys
def desk_items(v, R, S, f, rnd, m):
    """На столе: левое место (x < 0) и правое; f — у стены, лицом в комнату; h = 0,75."""
    h = 0.75
    if v == "a": laptop(R, f, -0.12, h, 0.02, 0.06); phones(R, f, 0.44, h, 0.1, 0.4); thermos(R, f, 0.62, h, -0.13); item(R, "кружка", f, -0.45, h, 0.04, col=False); mug(R, 0, 0, 0, 0.7); item(R, "лампа настольная", f, -0.6, h, -0.1, 0, col=False); dlamp(R, 0.5); notes(R, f, 0.24, 0.11, -0.2, m="hpl_dark")
    if v == "b": item(R, "раскрытая книга", f, -0.1, h, 0.06, 0.06, col=False); book(R, 0, 0, 0, 0, "hpl_sage", 0.145, 0.2, 0.02, "c_book"); item(R, "кружка", f, 0.2, h, 0.0, col=False); mug(R, 0, 0, 0, 2.2, "plastic_blue"); item(R, "лампа настольная", f, -0.6, h, -0.1, 0, col=False); dlamp(R, 0.5); laptop(R, f, 0.45, h, 0.0, 0.1, closed=True); thermos(R, f, 0.68, h, -0.15, "plastic_red"); calc(R, f, -0.40, 0.1, 0.1)
    if v == "c": item(R, "зеркало настольное", f, 0.38, h, -0.08, 0.15, col=False); R.lathe("chrome", [(0, 0), (0.062, 0), (0.064, 0.003), (0.02, 0.01), (0.007, 0.016), (0.0065, 0.13)], seg=32); [R.lathe(q, p, (0, 0.225, 0), 36, (PI / 2 - 0.12, 0, 0)) for q, p in (("chrome", [(0.092, -0.006), (0.099, -0.004), (0.1, 0.0), (0.099, 0.005), (0.093, 0.006)]), ("mirror", [(0.093, 0.0035), (0, 0.0036)]), ("chrome", [(0, -0.006), (0.093, -0.005)][::1]))]; cosmetics(R, f, 0.62, h, -0.06, rnd); item(R, "кружка", f, 0.12, h, 0.1, col=False); mug(R, 0, 0, 0, 1.2, "ceramic"); item(R, "планшет", f, -0.18, h, 0.06, 0.1, col=False); tablet(R); item(R, "лампа настольная", f, -0.6, h, -0.1, 0, col=False); dlamp(R, 0.5, "powder_white"); item(R, "цветок на столе", f, -0.42, h, -0.12, col=False); flower(R, S, 0, 0, 0, 1.0)
    if v == "d": item(R, "лампа настольная", f, -0.6, h, -0.1, 0, col=False); dlamp(R, 0.5); item(R, "карточка заселения", f, 0.0, h, 0.02, col=False); [R.quad(L.SM, (-0.074, 0.0008, 0.05 * s), (0.074, 0.0008, 0.05 * s), (0.074, 0.076, 0.0), (-0.074, 0.076, 0.0), ((L.SG["c_free"][0], L.SG["c_free"][3]), (L.SG["c_free"][2], L.SG["c_free"][3]), (L.SG["c_free"][2], L.SG["c_free"][1]), (L.SG["c_free"][0], L.SG["c_free"][1]))) if s > 0 else R.quad("paper", (0.074, 0.0008, -0.05), (-0.074, 0.0008, -0.05), (-0.074, 0.0755, -0.0004), (0.074, 0.0755, -0.0004)) for s in (1, -1)]; item(R, "стаканы на подносе", f, 0.4, h, -0.06, col=False); R.lathe("steel_pot", [(0, 0.002), (0.13, 0.002), (0.14, 0.012), (0.143, 0.012), (0.133, 0), (0, 0)][::-1], seg=40); [glass(R, q, 0.0025, 0.0, 0.032, 0.11) for q in (-0.05, 0.05)]
def dlamp(R, a, m="powder_black"):
    """Настольная лампа: основание, стойка с изломом, плафон (выключена)."""
    R.lathe(m, [(0, 0), (0.07, 0), (0.073, 0.004), (0.07, 0.014), (0.012, 0.02)], seg=32); c, s = math.cos(a), math.sin(a); R.tube(m, [(0, 0.015, 0), (0, 0.2, 0), (0, 0.36, 0.0), (0.1 * c, 0.42, 0.1 * s)], 0.006, 10, bend=0.05); p = V(0.115 * c, 0.415, 0.115 * s); O = rot(0, -a) @ rot(0, 0, 0.25)
    R.stack.append((R.stack[-1][0] @ O, R.stack[-1][0] @ p + R.stack[-1][1])); R.lathe(m, [(0.066, -0.075), (0.068, -0.075), (0.03, 0.005), (0.018, 0.022), (0, 0.024)], seg=32); R.lathe("powder_white", [(0.0655, -0.0745), (0.028, 0.002), (0, 0.004)][::-1], seg=28); R.lathe("opal", [(0, -0.06), (0.02, -0.052), (0.026, -0.035), (0.018, -0.012), (0.012, 0.0)], seg=18); R.stack.pop()
def tablet(R):
    R.box(BK, (0.252, 0.007, 0.165), (0, 0.0035, 0), b=0.003); k = 0.0; pic(R, "c_tab", (-0.12, 0.0073, 0.075), (0.12, 0.0073, 0.075), (0.12, 0.0073, -0.075), (-0.12, 0.0073, -0.075))
def cosmetics(R, f, x, y, z, rnd):
    item(R, "косметика", f, x, y, z, col=False); R.box("acryl", (0.2, 0.004, 0.13), (0, 0.002, 0), b=0.001)
    for i, (px, pz, r, h, m, cap) in enumerate(((-0.07, -0.03, 0.018, 0.12, "hpl_white", "alu"), (-0.02, -0.035, 0.022, 0.075, "duvet_rose", "plastic_white"), (0.035, -0.03, 0.016, 0.14, "plastic_white", "duvet_rose"), (0.075, -0.02, 0.021, 0.05, "ceramic", "alu"), (-0.045, 0.03, 0.011, 0.07, "plastic_red", BK), (0.0, 0.035, 0.026, 0.035, "hpl_white", "plastic_white"))): R.lathe(m, [(0, 0.004), (r - 0.002, 0.004), (r, 0.007), (r, 0.004 + h * 0.72), (r * 0.7, 0.004 + h * 0.76)], (px, 0, pz), 20); R.lathe(cap, [(r * 0.8, 0.004 + h * 0.76), (r * 0.82, h), (r * 0.7, h + 0.004), (0, h + 0.004)], (px, 0, pz), 20)

def furnish(R, S, v, rnd):
    q = VAR[v]; m = q["m"]; body = q["body"]; wb, wd = (Z0, Z1) if m > 0 else (Z1, Z0); fb, fd = (0.0, PI) if m > 0 else (PI, 0.0)       # wb — стена кроватей, wd — стена стола; fb, fd — «лицом в комнату»
    B = lambda x, d=0.0: Fr(x, F, wb + m * (d + 0.013), fb); D = lambda x, d=0.0: Fr(x, F, wd - m * (d + 0.013), fd); BW = lambda x, y: Fr(x, F + y, wb, fb); DW = lambda x, y: Fr(x, F + y, wd, fd); E = lambda z, y: Fr(X1, F + y, z, -PI / 2)
    sx = 1 if m > 0 else -1                                                        # местная ось x у стены кроватей → мировая x·sx, у стены стола → −x·sx
    # --- шкафы у двери
    wardrobe(R, B(-2.55, 0.29), 0.78, 1.95, body); wardrobe(R, D(-2.55, 0.24), 0.78, 1.95, body, 0.45)      # у стены стола шкаф мельче: проход мимо кроватей 0,9 м
    # --- кровати головами к тумбочке; bed(): изголовье −z, стена side·x
    for x, a, i in ((-1.10, -PI / 2, 0), (1.40, PI / 2, 1)):
        side = -m if i == 0 else m; f = Fr(x, F, wb + m * 0.436, a); bed(R, f, side, q["dv"][i], body, "pillow%d" % (i + 1), v != "d")
        if v == "d": stack(R, f, 0.5005, rnd); item(R, "подушка", f, 0, 0.5025, -0.66, col=False); cl(R, "pillow%d" % (i + 1), "linen_white", (0, 0, 0), ry=PI / 2)
    f = B(0.15, 0.2); nstand(R, f, body); bra(R, BW(-0.42, 1.12), 0, 0); bra(R, BW(0.72, 1.12), 0, 0); R.item("розетки у тумбочки", "wall", False); socket(R, tuple(BW(0.15, 0.68).o), fb, 2)
    if v != "d":
        item(R, "будильник", f, -0.08, 0.52, 0.0, 0.3, col=False); R.scan(S, "alarm_clock_01", (0, 0.001, 0), 0, 0.85); phone_s(R, f, 0.1, 0.52, 0.02, 0.3); item(R, "стакан воды", f, 0.0, 0.52, -0.12, col=False); glass(R, 0, 0, 0, 0.032, 0.105, "water", 0.6)
    # --- полка над тумбочкой
    f = BW(0.15, 1.36); item(R, "полка настенная", f, kind="wall", col=False); R.box(body, (0.62, 0.02, 0.17), (0, 0, 0.0855), b=0.002); [R.box("powder_black", (0.02, 0.09, 0.012), (s * 0.22, -0.055, 0.0065), b=0.002) for s in (-1, 1)]; [R.box("powder_black", (0.02, 0.01, 0.13), (s * 0.22, -0.015, 0.07), b=0.002) for s in (-1, 1)]
    if v != "d": X_ = books(R, f, -0.29, 0.0102, 0.085, rnd, 5 if v != "c" else 7, 0.2); frame_photo(R, f, 0.2, 0.0102, 0.1, 0.0, {"a": "c_ph0", "b": "c_ph3", "c": "c_ph5"}[v], 0.15)
    # --- памятка с планом эвакуации, календарь, рисунки, открытки
    wsign(R, BW(-1.78, 1.34), "c_memo", 0, 0, 0, frame="alu", name="памятка проживающим")
    if v in ("a", "b"): R.item("календарь", "wall", False); sign(R, "c_cal", tuple(BW(-1.22, 1.38).o), fb, None, t=0.001); R.item("рисунок ребёнка", "wall", False); sign(R, "c_kid2" if v == "a" else "c_kid1", tuple(BW(1.62 if v == "a" else 2.15, 1.18).o), fb, None, t=0.001)
    if v == "c": R.item("открытки", "wall", False); [sign(R, "c_ph%d" % k, (1.05 + (k % 3) * 0.19, F + 1.18 + (k // 3) * 0.14 - 0.006 * (k % 2), wb), fb, None, t=0.001) for k in range(5) if m > 0]
    # --- вешалка и обувница
    socket_x = -2.09; R.item("выключатель", "wall", False); socket(R, tuple(DW(socket_x, 0.95).o), fd, 1, True)
    f = DW(-1.76, 1.55) if v == "c" else DW(-1.72, 1.55); hooks(R, f, 0, 0, 0, w=0.72 if v == "c" else 0.56, n=5 if v == "c" else 4, name="вешалка"); g = D(-1.72, 0.17); item(R, "обувница", g); w = 0.56
    [R.box(PB, (0.02, 0.44, 0.3), (s * (w / 2 - 0.01), 0.22, 0), b=0.003) for s in (-1, 1)]; [R.cyl(PB, (-w / 2 + 0.018, y, z), (w / 2 - 0.018, y, z), 0.006, 10) for y in (0.1,) for z in (-0.12, -0.06, 0.0, 0.06, 0.12)]; pad(R, q["seat"], w, 0.3, 0.05, lambda a_, b, h: np.stack([a_, 0.464 + h, b], -1), 20)
    hx = lambda i: -0.36 + (i + 0.5) * 0.144 if v == "c" else -0.28 + (i + 0.5) * 0.14
    if v in ("a", "b"): R.item("куртка рабочая", "wall", False); p = f.p(hx(1) - 0.02, 0.088, 0.125); L.rnd = random.Random(4 if v == "a" else 9); jacket(R, *p, f.a, "fabric_orange" if v == "a" else "fabric_navy", True, 0.92)
    if v == "a": item(R, "ботинки", g, -0.13, 0.107, 0.0, col=False); [boot(R, s * 0.055, 0, 0) for s in (-1, 1)]; sneakers(R, g, 0.14, 0.107, 0.0, 0.0)
    if v == "b": item(R, "ботинки", g, 0.14, 0.107, 0.0, col=False); [boot(R, s * 0.055, 0, 0) for s in (-1, 1)]; item(R, "шляпа", f, hx(3), 0.045, 0.075, col=False, kind="wall"); R.scan(S, "fishermans_hat", (0, 0, 0), k=0.8, r=(PI / 2 - 0.12, 0, 0)); sneakers(R, g, -0.12, 0.107, 0.0, 0.0, "rubber", "fabric_grey")
    if v == "c": towel(R, f, hx(0), 0.055, 0.072, "towel_white", 0.23, 0.49, rnd); towel(R, f, hx(2), 0.055, 0.072, "towel_rose", 0.23, 0.55, rnd); sneakers(R, g, 0.13, 0.107, 0.0, 0.0, "plastic_white", "duvet_rose"); item(R, "сумка", f, hx(4) - 0.012, 0.055, 0.066, col=False, kind="wall"); R.tube("leather_dark", [(-0.01, 0, 0), (-0.07, -0.3, 0.0)], 0.0055, 8); R.tube("leather_dark", [(0.01, 0, 0), (0.07, -0.3, 0.0)], 0.0055, 8); pad(R, "leather_dark", 0.24, 0.2, 0.09, lambda a_, b, h: np.stack([a_ * (1 - 0.35 * b), -0.385 - b, h - 0.005], -1), 16)
    if v == "a": towel(R, f, hx(3) + 0.022, 0.055, 0.072, "towel_blue", 0.24, 0.55, rnd)
    # --- холодильник, на нём СВЧ-печь; чайник на столе
    f = D(-1.12, 0.235); minifridge(R, f); microwave(R, f, 0, 0.842, -0.02, m=WH if v == "c" else PB)
    f = D(-0.745, 0.13); item(R, "корзина для бумаг", f); bin_(R, 0, 0, 0, 0.115, 0.27)
    # --- стол на двоих, табуреты под столом
    f = D(0.15, 0.225); dtable(R, f, 1.52, body); desk_items(v, R, S, f, rnd, m)
    R.item("розетки у стола", "wall", False); socket(R, tuple(DW(-0.25, 0.92).o), fd, 3); socket(R, tuple(DW(-1.12 - 0.31, 0.92).o), fd, 1)
    stool(R, Fr(-0.24, F, wd - m * 0.235, fd), a=-0.05, m=q["seat"]); stool(R, Fr(0.56, F, wd - m * 0.235, fd), a=0.04, m=q["seat"])      # табуреты целиком под столом: проход свободен
    # --- полка над столом
    f = DW(-0.15, 1.42); item(R, "полка настенная", f, kind="wall", col=False); R.box(body, (0.8, 0.02, 0.19), (0, 0, 0.0955), b=0.002); [R.box("powder_black", (0.02, 0.09, 0.012), (s * 0.3, -0.055, 0.0065), b=0.002) for s in (-1, 1)]; [R.box("powder_black", (0.02, 0.01, 0.15), (s * 0.3, -0.015, 0.08), b=0.002) for s in (-1, 1)]
    if v == "a": books(R, f, -0.37, 0.0102, 0.09, rnd, 8, 0.23); item(R, "мяч", f, 0.27, 0.0102, 0.1, col=False); R.scan(S, "football", (-0.15 * 0.7, 0, 0), 0, 0.7, nodes=["inflated"])
    if v == "b": item(R, "магнитола", f, 0.02, 0.0102, 0.085, col=False); R.scan(S, "boombox", (0, 0, -0.01), 0, 0.62); books(R, f, -0.38, 0.0102, 0.09, rnd, 3, 0.2, False); thermos(R, f, 0.33, 0.0102, 0.09)
    if v == "c": books(R, f, -0.37, 0.0102, 0.09, rnd, 6, 0.2); frame_photo(R, f, 0.0, 0.0102, 0.1, 0.12, "c_ph1", 0.13); item(R, "свечи", f, 0.24, 0.0102, 0.09, col=False); [R.lathe(k, [(0, 0), (0.026, 0), (0.028, 0.003), (0.028, hh), (0.024, hh), (0, hh - 0.003)], (p, 0, 0.01 * p), 24) for p, hh, k in ((-0.05, 0.09, "ceramic"), (0.02, 0.06, "duvet_rose"), (0.08, 0.11, "ceramic"))]
    # --- комод с телевизором
    f = D(1.42, 0.215); chest(R, f, 0.78, body); tvstand(R, f.f(0, 0, 0.0), 0.7605, "c_tv" if v == "b" else None); remote(R, f, 0.24 * -sx, 0.7605, 0.172, 1.3)
    R.item("розетки у телевизора", "wall", False); socket(R, tuple(DW(1.94, 0.92).o), fd, 2)
    # --- стеллаж у окна
    f = D(2.31, 0.15); ys = shelfunit(R, f, 0.6, 1.5, 0.3, body); o = lambda i: ys[i] + 0.0005
    if v != "d": kettle(R, f, -0.14, o(2), 0.0, 0.6)
    if v != "d": [(item(R, "кружка на полке", f, 0.06 + 0.1 * k, o(2), 0.02 * k, col=False), mug(R, 0, 0, 0, 0.8 + k, ("ceramic", "hpl_sage")[k], None)) for k in range(2)]
    if v == "a": books(R, f, -0.27, o(3), 0.0, rnd, 9, 0.22); item(R, "укулеле", f, 0.1, 1.4505, 0.02, 0.0, col=False); R.scan(S, "Ukulele_01", (0, 0.005, 0.0), k=1.0, r=(-0.2, 0, 0)); item(R, "гантели", f, -0.12, o(0), 0.03, 0.12, col=False); [dumbbell(R, 0, 0.055, z) for z in (-0.075, 0.075)]; box_store(R, f, -0.02, o(1), "box_kraft")
    if v == "b": books(R, f, -0.27, o(3), 0.0, rnd, 5, 0.24); box_store(R, f, -0.02, o(1), "hpl_navy2"); box_store(R, f, -0.02, o(0), "box_kraft"); item(R, "консервы и чай", f, 0.12, o(3), 0.0, col=False); [(R.box(k, (0.07, 0.13, 0.07), (p, 0.065, 0), b=0.002)) for p, k in ((0.0, "plastic_green"), (0.085, "plastic_red"))]
    if v == "c": books(R, f, -0.27, o(3), 0.0, rnd, 4, 0.2); item(R, "кактус", f, 0.14, o(3), 0.0, col=False); cactus(R); item(R, "корзина плетёная", f, 0.0, o(0), 0.0, col=False); R.scan(S, "wicker_basket_01", (0, 0.001, 0), 0, 0.95); box_store(R, f, -0.02, o(1), "duvet_sand")
    if v == "d": item(R, "полотенца", f, 0.0, o(2), 0.0, col=False); [L.folded(R, "towel_white", 0.36, 0.24, 0.045, 0.0004 + k * 0.0455, 0, 3, k) for k in range(3)]
    # --- верх стеллажа, окно: штора рулонная, занавеси, батарея, кондиционер
    win(R, 'z', X1, -1, (*WO[:2], WO[2], WO[3]), 0.11, (0.30,) if v != "b" else (0.55,)); radiator(R, 'z', X1, -1, 0.05, 8, 0.44)
    R.item("карниз", "wall", False); xc = X1 - 0.135; yc = 2.135; R.cyl("chrome", (xc, yc, -1.02), (xc, yc, 1.02), 0.0105, 16); [R.lathe("chrome", [(0, -0.018), (0.013, -0.013), (0.018, 0), (0.013, 0.013), (0, 0.018)], (xc, yc, s * 1.03), 18) for s in (-1, 1)]; [R.tube("chrome", [(X1, yc, s * 0.9), (xc, yc, s * 0.9)], 0.007, 10) for s in (-1, 1)]; [R.cyl("chrome", (X1 - 0.006, yc, s * 0.9), (X1, yc, s * 0.9), 0.02, 18) for s in (-1, 1)]
    for s in (-1, 1): z0, z1 = sorted((s * 0.68, s * 0.99)); R.item("штора", "wall", False); drape(R, q["cur"], xc, z0, z1, 0.94, yc - 0.012, 6, 0.02, 3 + s); [R.tube("chrome", [(xc + 0.013 * math.cos(t), yc - 0.0 + 0.013 * math.sin(t), z0 + (z1 - z0) * (i + 0.5) / 6) for t in np.linspace(0, 2 * PI, 13)[:-1]], 0.0014, 6, close=True) for i in range(6)]
    split(R, E(0.0, 1.97), 0, 0, 0, w=0.8)
    if v in ("a", "c"): item(R, "цветок на подоконнике", Fr(X1 - 0.055, 1.0585, 0.42 * m, 0), 0, 0, 0, col=False); cactus(R)
    # --- под кроватью, у кровати, на полу
    if v != "d": suitcase(R, Fr(1.62, F, wb + m * 0.42, PI / 2), 0, 0, 0.0, {"a": "hpl_navy2", "b": "plastic_grey", "c": "duvet_rose"}[v]); slippers(R, Fr(-0.62, F, wb + m * 0.80, PI if m > 0 else 0), 0, 0, 0.1, {"a": "fabric_navy", "b": "leather_dark", "c": "duvet_rose"}[v], rnd); slippers(R, Fr(0.92, F, wb + m * 0.80, PI if m > 0 else 0), 0, 0, -0.08, {"a": "leather_dark", "b": "fabric_grey", "c": "towel_white"}[v], rnd)
    if q["rug"]: rug(R, Fr(0.35, F, wb + m * 1.28, 0), 2.2, 0.62, q["rug"], "дорожка")
    if v == "c": item(R, "подушки декоративные", Fr(1.95, F + 0.545, wb + m * 0.4, 0), col=False); R.scan(S, "throw_pillows_01", (0.02, -0.006, -0.285 * m), 0 if m > 0 else PI, 0.55, nodes=["pillow01"])
    rug(R, Fr(-2.45, F, 0.0, 0), 0.6, 0.8, "rubber_mat", "коврик придверный")
def cactus(R):
    R.lathe("planter", [(0, 0), (0.034, 0), (0.044, 0.065), (0.047, 0.066), (0.047, 0.075), (0.041, 0.075), (0.039, 0.066)], seg=28); R.lathe("soil", [(0.04, 0.066), (0, 0.068)], seg=20); n = 48; a = np.linspace(0, 2 * PI, n + 1); t = np.linspace(0, 1, 14); r = 0.034 * np.sqrt(np.clip(1 - (2 * t - 1.0) ** 2, 0, 1) * 0.9 + 0.02 * (1 - t)); T, A_ = np.meshgrid(t, a, indexing='ij'); Rr = r[:, None] * (1 + 0.10 * np.cos(12 * A_)); P = np.stack([Rr * np.cos(A_), 0.064 + 0.085 * T, Rr * np.sin(A_)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(13), np.arange(n), indexing='ij'); q = (i * (n + 1) + j).ravel(); Fc = np.concatenate([np.stack([q, q + n + 1, q + 1], 1), np.stack([q + 1, q + n + 1, q + n + 2], 1)]); N = P - V(0, 0.106, 0); R.add("leaf_green", P, N, Fc)
def dumbbell(R, x, y, z):
    R.cyl("chrome", (x - 0.13, y, z), (x + 0.13, y, z), 0.0125, 16); [R.cyl("rubber", (x + s * q0, y, z), (x + s * q1, y, z), r, 32, b=0.003) for s in (-1, 1) for q0, q1, r in ((0.065, 0.088, 0.055), (0.0885, 0.108, 0.043))]; [R.cyl("steel", (x + s * 0.108, y, z), (x + s * 0.12, y, z), 0.02, 18) for s in (-1, 1)]
def box_store(R, f, x, y, m): item(R, "короб для вещей", f, x, y, 0.0, col=False); R.box(m, (0.42, 0.24, 0.25), (0, 0.1205, 0), b=0.006); R.box(m, (0.43, 0.05, 0.26), (0, 0.245, 0), b=0.006); R.box("alu", (0.09, 0.035, 0.004), (0, 0.13, 0.127), b=0.001)

def shell(R, v):
    q = VAR[v]; m = q["m"]; R.item("пол", "arch"); R.e("floor_lam", X0, X1, F - 0.02, F, Z0, Z1, 0)
    for ax, n, sg, a, b, ops, mat in (("z", X0, -1, Z0, Z1, [DR], q["wall"]), ("z", X1, 1, Z0, Z1, [WO], q["wall"]), ("x", Z0, -1, X0, X1, [], q["acc"] if m > 0 else q["wall"]), ("x", Z1, 1, X0, X1, [], q["acc"] if m < 0 else q["wall"])): R.item("стены", "arch"); R.wall(mat, ax, *sorted((n, n + sg * 0.01)), a, b, F, C, ops)
    R.item("потолок", "arch"); R.e("paint_ceil", X0, X1, C, C + 0.015, Z0, Z1, 0)
    R.item("плинтусы", "arch"); skirt(R, "pvc", "x", Z0, 1, X0, X1, F, (), 0.06); skirt(R, "pvc", "x", Z1, -1, X0, X1, F, (), 0.06); skirt(R, "pvc", "z", X0, 1, Z0 + 0.011, Z1 - 0.011, F, [(DR[0] - 0.06, DR[1] + 0.06)], 0.06); skirt(R, "pvc", "z", X1, -1, Z0 + 0.011, Z1 - 0.011, F, (), 0.06)
    casing(R, "z", [(X0, 1)], DR[0], DR[1], DR[2], DR[3])
    for x in LX:
        R.item("светильник %.1f" % x, "ceil", False); y = C; sheet(R, "powder_white", x - 0.2975, x + 0.2975, -0.2975, 0.2975, y - 0.032, y, [(x - 0.279, x + 0.279, -0.279, 0.279)]); R.e("lamp", x - 0.279, x + 0.279, y - 0.027, y - 0.02, -0.279, 0.279, 0); LAMPS.append((x, y - 0.05, 0.0))
    detector(R, -0.1, 0.0, C); R.item("решётка вентиляции", "ceil", False); x, z = -2.35, 0.0; sheet(R, "powder_white", x - 0.1, x + 0.1, z - 0.1, z + 0.1, C - 0.008, C, [(x - 0.08, x + 0.08, z - 0.08, z + 0.08)]); R.e(BK, x - 0.08, x + 0.08, C - 0.0015, C, z - 0.08, z + 0.08, 0); [R.box("powder_white", (0.158, 0.0015, 0.014), (x, C - 0.006, z - 0.066 + k * 0.022), (0.6, 0, 0), 0.0005) for k in range(7)]
def setup(v):
    def build(ph, sg):
        L.SG = sg; L.SM = "signc"; L.FL = F; LAMPS.clear(); L.rnd = random.Random(5); S = rlib.scan_load(ph, SCANS[v]); R = Room(); shell(R, v); furnish(R, S, v, random.Random({"a": 11, "b": 12, "c": 13, "d": 14}[v])); R.done(); return R, Room(), list(LAMPS)
    def blockers():
        K = Room(); K.item("дверь и земля"); K.e("ground_", -40, 40, -0.4, 0.0, -30, 30, 0); K.wall("hpl_grey", "z", X0 - 0.06, X0 - 0.03, DR[0], DR[1], F, DR[3]); K.wall("hpl_white", "z", X1 + 0.012, X1 + 0.07, -1.22, 1.22, F, 2.8, [WO]); return K.done()
    m = 0.02
    return dict(build=build, blockers=blockers, PORTALS=[((X1 + 0.045, 1.55, 0.0), (-1, 0, 0), 1.2, 1.0)], inside=lambda p: bool(X0 - m < p[0] < X1 + m and F - 0.002 < p[1] < C + 0.002 and Z0 - m < p[2] < Z1 + m), zonev=lambda p: np.zeros(len(p), int), zone=lambda p: 0,
        ZONES=[dict(name="комната", closed=True, box=[X0, F, Z0, X1, C, Z1])], AVG_MATS=("floor_lam",), COLBOX=("стул", "табурет", "корзина"), LEVELS=[("комната", F, (X0, X1, Z0, Z1), {"дверь": (-2.6, 0.0), "кровать 1": (-1.1, 0.17 * VAR[v]["m"]), "стол": (-0.5, 0.17 * VAR[v]["m"]), "кровать 2": (1.4, 0.17 * VAR[v]["m"]), "окно": (2.35, 0.17 * VAR[v]["m"])}, [])], LAMPS=LAMPS, retouch=__import__("rm_canteen").retouch)
