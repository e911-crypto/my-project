"""Обстановка кабинетов: рабочие места, шкафы, стеллажи, техника, стулья, таблицы. Каждый предмет — отдельная запись (для проверки пересечений и опоры).
Местные оси предмета: лицом к +z, начало — на полу. F(...) переводит точку места в помещение."""
import math, random
import numpy as np
from rlib import *
import rm_lib as L
from rm_lib import sign, sheet, tub, legs, tap, socket, at, plate, glass
from rm_dispatch import pic, cab, lockers, book, binders, mug, keyboard, mouse, pc, phone, pen, pens, paper, screen, bin_, cooler, pachira, flower, callpoint, table, rack, office_chair, pad
PI = math.pi; BK = "plastic_black"; WH = "powder_white"; GR = "powder_grey"; PB = "powder_black"

class Fr:
    """Место: точка (x, y пола, z) и поворот; p(x, y, z) → точка помещения; ry → угол помещения."""
    def __init__(s, x, y, z, ry=0.0): s.o = V(x, y, z); s.a = ry; s.M = rot(0, ry)
    def p(s, x, y, z): return tuple(s.M @ V(x, y, z) + s.o)
    def f(s, x, y, z, a=0.0): q = s.p(x, y, z); return Fr(q[0], q[1], q[2], s.a + a)

def item(R, name, f, x=0.0, y=0.0, z=0.0, a=0.0, kind="furn", col=True): R.item(name, kind, col, at=f.p(x, y, z), ry=f.a + a)

# ------------------------------------------------ столы и рабочие места
def desk(R, f, w=1.4, d=0.7, top="oak_x", side=1, body=WH, front=None, h=0.75, ped=True, name="стол рабочий"):
    """Сидящий — со стороны +z (передняя кромка z = +d/2), лицом к −z."""
    item(R, name, f); front = front or body; R.e(top, -w / 2, w / 2, h - 0.025, h, -d / 2, d / 2, 0.0025); R.e(body, -w / 2 + 0.06, w / 2 - 0.06, h - 0.40, h - 0.025, -d / 2 + 0.06, -d / 2 + 0.076, 0.001)
    for s in (-1, 1): R.e("alu", s * (w / 2 - 0.05) - 0.025, s * (w / 2 - 0.05) + 0.025, 0, 0.022, -d / 2 + 0.05, d / 2 - 0.05, 0.004); R.e("alu", s * (w / 2 - 0.05) - 0.02, s * (w / 2 - 0.05) + 0.02, 0.022, h - 0.055, -d / 2 + 0.09, -d / 2 + 0.17, 0.004); R.e("alu", s * (w / 2 - 0.05) - 0.018, s * (w / 2 - 0.05) + 0.018, h - 0.055, h - 0.025, -d / 2 + 0.07, d / 2 - 0.07, 0.003)
    if ped:
        item(R, "тумба подкатная", f, side * (w / 2 - 0.32), 0, 0.02); R.e(body, -0.2, 0.2, 0.055, 0.58, -0.25, 0.24, 0.002); [R.cyl(BK, (q * 0.15, 0, r * 0.18), (q * 0.15, 0.055, r * 0.18), 0.02, 12) for q in (-1, 1) for r in (-1, 1)]
        for k in range(3): R.e(front, -0.198, 0.198, 0.058 + k * 0.174, 0.229 + k * 0.174, 0.2405, 0.258, 0.0015); R.box("alu", (0.12, 0.01, 0.014), (0, 0.2 + k * 0.174, 0.2645), b=0.002)
def monitor(R, f, key, x=0.0, z=-0.12, a=0.0, size=(0.52, 0.292), h=0.75, name="монитор"):
    item(R, name, f, x, h, z, a, col=False); w, H = size; R.box(BK, (0.22, 0.009, 0.17), (0, 0.0045, 0), b=0.003); R.box(BK, (0.045, 0.27, 0.02), (0, 0.14, -0.05), b=0.004); R.box(BK, (0.06, 0.06, 0.03), (0, 0.27, -0.038), b=0.004); screen(R, key, w, H, (0, 0.10 + H / 2 + 0.03, -0.005), 0.0, -0.05)
def tray(R, f, x, z, a=0.0, h=0.75, n=3):
    item(R, "лоток для бумаг", f, x, h, z, a, col=False)
    for k in range(n):
        y = k * 0.065; R.e(PB, -0.125, 0.125, y + 0.002, y + 0.005, -0.165, 0.165, 0.0008); [R.e(PB, s * 0.125 - 0.002, s * 0.125 + 0.002, y + 0.005, y + 0.03, -0.165, 0.165, 0.0008) for s in (-1, 1)]; [R.cyl(PB, (s * 0.121, y, r * 0.15), (s * 0.121, y + 0.067, r * 0.15), 0.0035, 8) for s in (-1, 1) for r in (-1, 1)]
        if k != 1: R.box("paper", (0.21, 0.012 + 0.006 * k, 0.297), (0, y + 0.012 + 0.003 * k, 0.01), (0, 0.02 * (k - 1), 0), 0.001)
def lamp_desk(R, S, f, x, z, a, w=1.4, h=0.75, t=0.025):
    """Лампа на струбцине: зажата на боковой кромке стола шириной w (сторона — знак x), рычаг идёт вдоль кромки и не доходит до монитора.
    Скан цельный: скоба и винт отделены по связности, рычаг повёрнут вокруг шкворня скобы, винт опущен на толщину столешницы."""
    sg = 1.0 if x > 0 else -1.0; k = 0.9; c0 = V(0, 0, 0.032); item(R, "лампа настольная", f, sg * (w / 2 - 0.011), h + 0.002, z, sg * PI / 2, col=False); turn = rot(0, -sg * PI / 2 - sg * a)
    for (mi, P, N, UV, F, nd) in S["desk_lamp_arm_01"]:
        part = lamp_parts(P, F); low = np.array([P[part == p][:, 1].min() for p in range(part.max() + 1)])[part]; hi = np.array([P[part == p][:, 1].max() for p in range(part.max() + 1)])[part]
        Q = P.copy(); M = N.copy(); arm = ~((low < -0.05) | ((low > 0.0) & (hi < 0.016))); Q[arm] = (P[arm] - c0) @ turn.T + c0; M[arm] = N[arm] @ turn.T; scr = (low < -0.08) & (hi < -0.01); Q[scr, 1] -= t / k - 0.018
        R.add("scan_desk_lamp_arm_01_%d" % mi, Q * k, M, F, UV)
    R.cur["exit"] = f.f(sg * (w / 2 - 0.011), h + 0.002, z, sg * PI / 2).p(0.0, 0.028 * k, 0.045 * k)
def lamp_parts(P, F):
    """Связные части сетки (вершины сшиты по месту)."""
    u, inv = np.unique(np.round(P, 4), axis=0, return_inverse=True); inv = inv.ravel(); lab = np.arange(len(u)); T = inv[F]
    while True:
        m = lab[T].min(1); new = lab.copy(); np.minimum.at(new, T.ravel(), np.repeat(m, 3)); new = new[new]
        if (new == lab).all(): break
        lab = new
    return np.unique(lab[inv], return_inverse=True)[1].ravel()
def calc(R, f, x, z, a, h=0.75):
    item(R, "калькулятор", f, x, h, z, a, col=False); R.box("plastic_grey", (0.13, 0.02, 0.175), (0, 0.013, 0), (0.06, 0, 0), 0.004); R.box("lcd_grey", (0.1, 0.002, 0.032), (0, 0.0275, -0.062), (0.06, 0, 0), 0.0005); [R.box("key", (0.018, 0.005, 0.014), (-0.044 + i * 0.022, 0.0245 - j * 0.0012, -0.022 + j * 0.021), (0.06, 0, 0), 0.0015) for i in range(5) for j in range(5)]
def notes(R, f, x, z, a, h=0.75, m="hpl_navy", key=None): item(R, "ежедневник", f, x, h, z, a, col=False); (book(R, 0, 0, 0, 0, m, 0.148, 0.21, 0.018) if key is None else book(R, 0, 0, 0, 0, m, 0.148, 0.21, 0.018, key)); pen(R, 0.03, 0.0185 if key is None else 0.0118, 0.02, 0.7)
def workplace(R, S, f, rnd, key, w=1.4, d=0.7, top="oak_x", side=1, chair=True, two=None, lamp=False, front=None, body=WH, extra=("tray", "phone"), ca=None, ped=True):
    """Рабочее место целиком: стол, тумба, кресло, монитор(ы), клавиатура, системный блок, мелочи."""
    desk(R, f, w, d, top, side, body, front, ped=ped); h = 0.75; mx = -side * 0.06
    if two: monitor(R, f, key, mx - 0.29, -d / 2 + 0.2, 0.18); monitor(R, f, two, mx + 0.29, -d / 2 + 0.2, -0.18)
    else: monitor(R, f, key, mx, -d / 2 + 0.2, rnd.uniform(-0.08, 0.08))
    item(R, "клавиатура и мышь", f, 0, h, 0, col=False); keyboard(R, mx, 0, d / 2 - 0.17, rnd.uniform(-0.04, 0.04)); mouse(R, mx + 0.31, 0, d / 2 - 0.16, rnd.uniform(-0.2, 0.2)); R.box("hpl_dark", (0.21, 0.002, 0.18), (mx + 0.31, 0.0005, d / 2 - 0.15), b=0.0008)
    item(R, "системный блок", f, -side * (w / 2 - 0.2), 0, -0.02, PI, col=False); pc(R, 0, 0, 0, 0.0)
    if chair: a = ca if ca is not None else rnd.uniform(-0.35, 0.35); item(R, "кресло рабочее", f, mx + rnd.uniform(-0.04, 0.04), 0, d / 2 + 0.36, 0, col=True); office_chair(R, 0, 0, 0, PI + a)
    q = side * (w / 2 - 0.18)
    if "tray" in extra: tray(R, f, q, -d / 2 + 0.2, rnd.uniform(-0.05, 0.05))
    if "phone" in extra: item(R, "телефон", f, -side * (w / 2 - 0.16), h, 0.02, -side * -0.3, col=False); phone(R, 0, 0, 0, 0)
    if "calc" in extra: calc(R, f, side * 0.38, d / 2 - 0.16, -side * 0.15)
    if "cup" in extra: item(R, "кружка", f, side * 0.36, h, -d / 2 + 0.28, col=False); mug(R, 0, 0, 0, rnd.uniform(0, 6))
    if "notes" in extra: notes(R, f, side * (w / 2 - 0.2), d / 2 - 0.2, side * 0.12, m=rnd.choice(("hpl_navy", BK, "plastic_red", "plastic_green")))
    if "paper" in extra: item(R, "бумаги на столе", f, side * (w / 2 - 0.22), h, d / 2 - 0.2, side * 0.1, col=False); paper(R, 0, 0, 0, 0, "form", 5); pen(R, 0.02, 0.0045, 0.03, 0.8)
    if "pens" in extra: item(R, "стакан с ручками", f, -side * (w / 2 - 0.36), h, -d / 2 + 0.12, col=False); pens(R, 0, 0, 0, rnd)
    if "plant" in extra: item(R, "цветок на столе", f, -side * (w / 2 - 0.13), h, -d / 2 + 0.13, col=False); flower(R, S, 0, 0, 0, rnd.uniform(0, 6))
    if lamp: lamp_desk(R, S, f, side, -d / 2 + 0.30, 0.45, w)
    item(R, "корзина для бумаг", f, side * (w / 2 - 0.02) + side * 0.17, 0, -d / 2 + 0.16); bin_(R, 0, 0, 0, 0.115, 0.27)

# ------------------------------------------------ стулья
def vchair(R, f, col="fabric_navy", x=0.0, z=0.0, a=0.0, name="стул посетителя", arms=False):
    """Стул на металлическом каркасе с мягкими сиденьем и спинкой; сидящий смотрит в +z."""
    item(R, name, f, x, 0, z, a); m = PB
    for s in (-1, 1):
        q = s * 0.225; R.tube(m, [(q, 0.0, 0.21), (q, 0.44, 0.19), (q, 0.44, -0.17), (q, 0.0, -0.235)], 0.011, 10, bend=0.05); R.tube(m, [(q, 0.42, -0.165), (q, 0.62, -0.215), (q, 0.84, -0.265)], 0.011, 10, bend=0.03); [R.cyl(BK, (q, 0, r), (q, 0.012, r), 0.014, 12) for r in (0.21, -0.235)]
        if arms: R.tube(m, [(q, 0.44, 0.12), (s * 0.262, 0.64, 0.14), (s * 0.262, 0.64, -0.18)], 0.0105, 10, bend=0.04); R.box(BK, (0.045, 0.022, 0.24), (s * 0.262, 0.657, -0.01), b=0.008)
    R.cyl(m, (-0.225, 0.425, 0.12), (0.225, 0.425, 0.12), 0.009, 10); R.cyl(m, (-0.225, 0.425, -0.12), (0.225, 0.425, -0.12), 0.009, 10); pad(R, col, 0.47, 0.44, 0.065, lambda a_, b, h: np.stack([a_, 0.465 + h - 0.01 * np.cos(a_ * 5), b + 0.0], -1), 16); pad(R, col, 0.47, 0.34, 0.045, lambda a_, b, h: np.stack([a_, 0.72 + b * 0.97, -0.225 - 0.22 * b + h + 0.03 * (a_ / 0.235) ** 2], -1), 16)
def pchair(R, f, m="hpl_sage", x=0.0, z=0.0, a=0.0, name="стул столовый"):
    """Пластиковая гнутая чаша на хромированных ножках; сидящий смотрит в +z."""
    item(R, name, f, x, 0, z, a)
    for sx in (-1, 1):
        for sz in (-1, 1): R.tube("chrome", [(sx * 0.21, 0.0, sz * 0.2 - 0.01), (sx * 0.17, 0.42, sz * 0.15), (sx * 0.05, 0.432, sz * 0.12)], 0.0095, 10, bend=0.04); R.cyl(BK, (sx * 0.21, 0, sz * 0.2 - 0.01), (sx * 0.21, 0.012, sz * 0.2 - 0.01), 0.0125, 12)
    def f3(a_, b, h):      # b: от переднего края сиденья (−) к верху спинки (+)
        t = np.clip((b + 0.41) / 0.82, 0, 1); z = np.where(t < 0.5, 0.21 - t * 0.78, -0.18 - (t - 0.5) * 0.17); y = 0.445 + 0.0 * t; y = y - 0.022 * np.sin(np.clip(t / 0.5, 0, 1) * PI) + 0.40 * np.clip((t - 0.46) / 0.54, 0, 1) ** 1.05 - 0.02 * np.clip((0.12 - t) / 0.12, 0, 1); k = np.clip((t - 0.4) / 0.2, 0, 1)
        return np.stack([a_ * (1 - 0.1 * t), y + 0.028 * (a_ / 0.22) ** 2 * (1 - k) + h * (1 - k), z + h * k + 0.035 * (a_ / 0.22) ** 2 * k], -1)
    pad(R, m, 0.44, 0.82, 0.014, f3, 22)
def armchair(R, S, f, x=0.0, z=0.0, a=0.0): item(R, "кресло мягкое", f, x, 0, z, a); R.scan(S, "modern_arm_chair_01")
def exec_chair(R, f, x=0.0, z=0.0, a=0.0):
    """Кресло руководителя: высокая спинка, кожа, хромированная крестовина."""
    item(R, "кресло руководителя", f, x, 0, z, a)
    for i in range(5):
        t = 2 * PI * i / 5 + 0.3; c, s = math.cos(t), math.sin(t); R.tube("chrome", [(c * 0.02, 0.105, s * 0.02), (c * 0.16, 0.1, s * 0.16), (c * 0.31, 0.066, s * 0.31)], 0.017, 10, bend=0.08); [R.cyl(BK, (c * 0.31 - s * q, 0.027, s * 0.31 + c * q), (c * 0.31 - s * (q + 0.018), 0.027, s * 0.31 + c * (q + 0.018)), 0.027, 16) for q in (-0.024, 0.006)]
    R.cyl("chrome", (0, 0.08, 0), (0, 0.4, 0), 0.02, 18); R.box(BK, (0.26, 0.035, 0.28), (0, 0.41, 0), b=0.008); pad(R, "leather_dark", 0.54, 0.52, 0.13, lambda a_, b, h: np.stack([a_, 0.485 + h + 0.02 * (a_ / 0.27) ** 2, b + 0.01], -1), 20)
    for y, hh, t in ((0.68, 0.30, 0.12), (0.95, 0.26, 0.11), (1.17, 0.20, 0.10)): pad(R, "leather_dark", 0.52 - (y - 0.68) * 0.16, hh, t, lambda a_, b, h, y=y: np.stack([a_, y + b, -0.25 - 0.13 * (y + b - 0.55) + h + 0.05 * (a_ / 0.26) ** 2], -1), 18)
    R.box(BK, (0.44, 0.66, 0.02), (0, 0.9, -0.345), (-0.13, 0, 0), 0.01)
    for s in (-1, 1): R.tube("chrome", [(s * 0.12, 0.415, 0.02), (s * 0.31, 0.43, 0.05), (s * 0.31, 0.66, 0.13), (s * 0.31, 0.67, -0.2), (s * 0.24, 0.72, -0.3)], 0.013, 12, bend=0.07); R.box("leather_dark", (0.065, 0.035, 0.27), (s * 0.31, 0.69, -0.03), b=0.013)

# ------------------------------------------------ шкафы, стеллажи, архив
def boxes(R, x0, x1, rnd, d=0.3, h=0.26, mats=("box_kraft", "box_kraft", "hpl_navy", "plastic_grey")):
    """Архивные короба корешками к +z от x0 до x1 на y = 0."""
    x = x0
    while x < x1 - 0.105:
        w = rnd.choice((0.1, 0.1, 0.15)); 
        if x + w > x1: w = 0.1
        if rnd.random() < 0.07: x += w; continue
        m = rnd.choice(mats); z1 = d / 2 - rnd.uniform(0, 0.02); R.e(m, x + 0.001, x + w - 0.001, 0, h, -d / 2 + 0.01, z1, 0.0015); R.e("paper", x + w / 2 - 0.035, x + w / 2 + 0.035, h * 0.45, h * 0.8, z1 - 0.002, z1 + 0.0006, 0); R.cyl(BK, (x + w / 2, h * 0.25, z1 - 0.004), (x + w / 2, h * 0.25, z1 + 0.001), 0.011, 12); x += w
def shelf_rack(R, f, w, h, d, n, rnd, fill="boxes", name="стеллаж архивный", m=GR, both=False, back=False):
    """Металлический стеллаж: стойки с перфорацией, полки с отбортовкой, на полках короба или папки."""
    item(R, name, f); xs = np.linspace(-w / 2 + 0.018, w / 2 - 0.018, max(2, int(round(w / 1.0)) + 1))
    for x in xs:
        for z in (-d / 2 + 0.018, d / 2 - 0.018): R.e(m, x - 0.018, x + 0.018, 0, h, z - 0.018, z + 0.018, 0.002); R.e(BK, x - 0.024, x + 0.024, 0, 0.004, z - 0.024, z + 0.024, 0)
    ys = [0.1 + k * (h - 0.13) / (n - 1) for k in range(n)]
    for y in ys: R.e(m, -w / 2, w / 2, y, y + 0.004, -d / 2, d / 2, 0); [R.e(m, -w / 2, w / 2, y - 0.03, y + 0.004, s * d / 2 - (0.002 if s > 0 else 0), s * d / 2 + (0 if s > 0 else 0.002), 0) for s in (-1, 1)]
    if back: R.e(m, -w / 2, w / 2, 0.1, h, -d / 2, -d / 2 + 0.002, 0)
    for k, y in enumerate(ys[:-1]):
        H = ys[k + 1] - y - 0.05
        for sg in ((1, -1) if both else (1,)):
            item(R, "дела на стеллаже", f, 0, y + 0.004, (sg * d / 4) if both else 0, 0 if sg > 0 else PI, col=False)
            for i in range(len(xs) - 1):
                a, b = xs[i] + 0.022, xs[i + 1] - 0.022
                if rnd.random() < 0.08: continue
                b2 = a + (b - a) * rnd.choice((1, 1, 1, 0.8, 0.6))
                if fill == "boxes" or (fill == "mix" and rnd.random() < 0.4): boxes(R, a, b2, rnd, (d / 2 if both else d) - 0.06, min(0.27, H))
                else: binders(R, a, int((b2 - a) / 0.078), rnd, min(0.28, (d / 2 if both else d) - 0.04), min(0.31, H))
def bookcase(R, f, w, h, rnd, d=0.4, body="oak_x", low=True, name="шкаф для документов", glassy=True, n=2):
    """Шкаф для документов: снизу глухие дверцы, сверху — папки за стеклом."""
    item(R, name, f); y0 = 0.8 if low else 0.08; R.e(BK, -w / 2 + 0.01, w / 2 - 0.01, 0, 0.06, -d / 2 + 0.01, d / 2 - 0.04, 0)
    for s in (-1, 1): R.e(body, s * w / 2 - (0.018 if s > 0 else 0), s * w / 2 + (0 if s > 0 else 0.018), 0.06, h, -d / 2, d / 2 - 0.02, 0.0015)
    R.e(body, -w / 2, w / 2, h - 0.022, h, -d / 2, d / 2 - 0.02, 0.0015); R.e(body, -w / 2 + 0.018, w / 2 - 0.018, 0.06, 0.078, -d / 2, d / 2 - 0.02, 0); R.e(body, -w / 2 + 0.018, w / 2 - 0.018, 0.078, h - 0.022, -d / 2, -d / 2 + 0.006, 0)
    ys = [y0 + k * (h - 0.022 - y0) / 3 for k in range(3)]
    for y in ys: R.e(body, -w / 2 + 0.018, w / 2 - 0.018, y - 0.018, y, -d / 2 + 0.006, d / 2 - 0.03, 0.001)
    for i in range(n):
        a0, a1 = -w / 2 + i * w / n + 0.0015, -w / 2 + (i + 1) * w / n - 0.0015; hx = (a1 - 0.03) if i % 2 == 0 else (a0 + 0.03)
        if low: R.e(body, a0, a1, 0.063, y0 - 0.02, d / 2 - 0.0195, d / 2, 0.0015); R.tube("chrome", [(hx, y0 - 0.1, d / 2), (hx, y0 - 0.1, d / 2 + 0.026), (hx, y0 - 0.24, d / 2 + 0.026), (hx, y0 - 0.24, d / 2)], 0.0048, 8, bend=0.012)
        if glassy: q0 = y0 - 0.016; R.e("glass_pane", a0, a1, q0, h - 0.003, d / 2 - 0.006, d / 2 - 0.001, 0); R.cyl("chrome", (hx, q0 + 0.2, d / 2 - 0.007), (hx, q0 + 0.2, d / 2 + 0.018), 0.009, 14); [R.box("chrome", (0.03, 0.045, 0.012), ((a0 + 0.016) if i % 2 == 0 else (a1 - 0.016), q0 + z, d / 2 - 0.004), b=0.002) for z in (0.12, h - q0 - 0.12)]
    for k, y in enumerate(ys):
        item(R, "папки в шкафу", f, 0, y, -0.03, 0, col=False); x = binders(R, -w / 2 + 0.025, int((w - 0.06) * rnd.choice((0.98, 0.75, 0.9)) / 0.0755), rnd, d - 0.13)
def wardrobe(R, f, w=0.8, h=2.0, body="oak_x", d=0.55): item(R, "шкаф для одежды", f); cab(R, w, h, d, 2, body, body)
def safe(R, f, w=0.5, h=0.9, d=0.45):
    item(R, "сейф", f); R.e(GR, -w / 2, w / 2, 0.02, h, -d / 2, d / 2 - 0.03, 0.006); R.e(GR, -w / 2 + 0.01, w / 2 - 0.01, 0.035, h - 0.015, d / 2 - 0.0295, d / 2, 0.004); [R.cyl(BK, (q * (w / 2 - 0.06), 0, r * (d / 2 - 0.08)), (q * (w / 2 - 0.06), 0.02, r * (d / 2 - 0.08)), 0.025, 14) for q in (-1, 1) for r in (-1, 1)]
    R.lathe("chrome", [(0.034, 0), (0.034, 0.006), (0.026, 0.02), (0, 0.021)], (w * 0.22, h * 0.62, d / 2), 28, (PI / 2, 0, 0)); R.box("chrome", (0.13, 0.022, 0.018), (w * 0.22 - 0.02, h * 0.45, d / 2 + 0.022), b=0.004); R.cyl("chrome", (w * 0.22, h * 0.45, d / 2), (w * 0.22, h * 0.45, d / 2 + 0.022), 0.012, 14)
def filing(R, f, n=4): item(R, "картотека металлическая", f); w, h, d = 0.46, 0.33 * n + 0.05, 0.6; R.e(GR, -w / 2, w / 2, 0.03, h, -d / 2, d / 2 - 0.022, 0.003); R.e(BK, -w / 2 + 0.01, w / 2 - 0.01, 0, 0.03, -d / 2 + 0.01, d / 2 - 0.05, 0); [(R.e(GR, -w / 2 + 0.004, w / 2 - 0.004, 0.036 + k * 0.33, 0.356 + k * 0.33, d / 2 - 0.0215, d / 2, 0.003), R.box("chrome", (0.13, 0.014, 0.02), (0, 0.24 + k * 0.33, d / 2 + 0.01), b=0.004), R.box("paper", (0.08, 0.035, 0.002), (0, 0.3 + k * 0.33, d / 2 + 0.0008), b=0.0004)) for k in range(n)]
def mapcase(R, f, w=1.2, d=0.85, n=8):
    """Шкаф для чертежей с плоскими ящиками."""
    item(R, "шкаф для чертежей", f); h = 0.1 * n + 0.1; R.e(GR, -w / 2, w / 2, 0.07, h, -d / 2, d / 2 - 0.02, 0.003); R.e(BK, -w / 2 + 0.03, w / 2 - 0.03, 0, 0.07, -d / 2 + 0.03, d / 2 - 0.06, 0)
    for k in range(n): y = 0.075 + k * 0.1; R.e(GR, -w / 2 + 0.004, w / 2 - 0.004, y, y + 0.095, d / 2 - 0.0195, d / 2, 0.002); [R.box("chrome", (0.1, 0.012, 0.018), (q * w * 0.28, y + 0.05, d / 2 + 0.009), b=0.003) for q in (-1, 1)]; R.box("paper", (0.09, 0.03, 0.002), (0, y + 0.05, d / 2 + 0.0008), b=0.0004)
    return h

# ------------------------------------------------ техника
def mfp(R, f):
    """Напольное многофункциональное устройство."""
    item(R, "МФУ напольное", f); w, d = 0.58, 0.6; R.e("plastic_white", -w / 2, w / 2, 0.06, 0.86, -d / 2, d / 2 - 0.03, 0.012); [R.cyl(BK, (q * 0.23, 0, r * 0.2), (q * 0.23, 0.06, r * 0.2), 0.025, 14) for q in (-1, 1) for r in (-1, 1)]
    for k in range(3): R.e("plastic_white", -w / 2 + 0.01, w / 2 - 0.01, 0.075 + k * 0.17, 0.235 + k * 0.17, d / 2 - 0.0295, d / 2, 0.005); R.box("plastic_grey", (0.2, 0.025, 0.004), (0, 0.2 + k * 0.17, d / 2 + 0.0005), b=0.001)
    R.e(BK, -w / 2 + 0.04, w / 2 - 0.06, 0.64, 0.8, d / 2 - 0.0295, d / 2 - 0.026, 0); R.e("plastic_grey", -w / 2 + 0.05, w / 2 - 0.07, 0.645, 0.655, d / 2 - 0.2, d / 2 - 0.002, 0.002); R.box("paper", (0.297, 0.006, 0.2), (0, 0.6585, d / 2 - 0.13), b=0.0006)
    R.e("plastic_grey", -w / 2 + 0.01, w / 2 - 0.01, 0.86, 0.94, -d / 2 + 0.01, d / 2 - 0.1, 0.012); R.e("plastic_white", -w / 2 + 0.03, w / 2 - 0.05, 0.94, 1.06, -d / 2 + 0.02, d / 2 - 0.15, 0.02); O = rot(-0.6); 
    with at(R, (0.05, 0.90, d / 2 - 0.045), O): R.box(BK, (0.3, 0.02, 0.13), (0, 0, 0), (0, 0, 0), 0.005); R.box("led_blue", (0.13, 0.002, 0.08), (-0.05, 0.0105, 0), b=0.0005); [R.box("plastic_grey", (0.014, 0.004, 0.012), (0.05 + (k % 4) * 0.022, 0.011, -0.035 + (k // 4) * 0.022), b=0.001) for k in range(12)]
def printer(R, f, x, y, z, a=0.0):
    item(R, "принтер", f, x, y, z, a); R.box("plastic_white", (0.4, 0.22, 0.36), (0, 0.122, 0), b=0.014); R.box("plastic_grey", (0.34, 0.012, 0.2), (0, 0.236, 0.03), b=0.003); R.box(BK, (0.29, 0.02, 0.012), (0, 0.17, 0.176), b=0.002); [R.cyl("rubber", (q * 0.16, 0, r * 0.14), (q * 0.16, 0.013, r * 0.14), 0.012, 12) for q in (-1, 1) for r in (-1, 1)]; R.box("lcd_grey", (0.06, 0.002, 0.035), (0.14, 0.2325, 0.15), b=0.0005); R.box("paper", (0.21, 0.004, 0.14), (0, 0.2435, 0.04), b=0.0005)
def plotter(R, f, key="plan", w=1.35):
    """Широкоформатный плоттер на стойке, из него выходит чертёж."""
    item(R, "плоттер", f); [R.e(PB, s * (w / 2 - 0.16) - 0.03, s * (w / 2 - 0.16) + 0.03, 0.07, 0.72, -0.05, 0.03, 0.004) for s in (-1, 1)]; [R.e(PB, s * (w / 2 - 0.16) - 0.035, s * (w / 2 - 0.16) + 0.035, 0.04, 0.075, -0.33, 0.33, 0.006) for s in (-1, 1)]; [R.cyl(BK, (s * (w / 2 - 0.16) - 0.012, 0.02, r * 0.28), (s * (w / 2 - 0.16) + 0.012, 0.02, r * 0.28), 0.02, 14) for s in (-1, 1) for r in (-1, 1)]; R.e(PB, -w / 2 + 0.19, w / 2 - 0.19, 0.3, 0.35, -0.03, 0.01, 0.003)
    R.e("plastic_white", -w / 2, w / 2, 0.72, 0.98, -0.22, 0.17, 0.025); R.e(BK, -w / 2 + 0.17, w / 2 - 0.14, 0.86, 0.95, 0.1695, 0.172, 0); R.e(BK, -w / 2 + 0.16, w / 2 - 0.13, 0.76, 0.785, 0.165, 0.21, 0.004); R.box(BK, (0.16, 0.014, 0.11), (w / 2 - 0.12, 0.985, 0.05), (0.2, 0, 0), 0.004); R.box("led_blue", (0.08, 0.002, 0.05), (w / 2 - 0.12, 0.9935, 0.05), (0.2, 0, 0), 0.0005)
    k = 0.594; u0, v0, u1, v1, _, _ = L.SG[key]; pts = [(0.80, 0.20), (0.785, 0.225), (0.70, 0.245), (0.55, 0.255), (0.42, 0.262)]                                  # лист свисает над корзиной
    for i in range(4):
        (ya, za), (yb, zb) = pts[i], pts[i + 1]; ta, tb = i / 4, (i + 1) / 4; q = lambda x, y, z: (x, y, z); R.quad(L.SM, q(-k / 2, yb, zb), q(k / 2, yb, zb), q(k / 2, ya, za), q(-k / 2, ya, za), ((u0, v0 + (v1 - v0) * tb), (u1, v0 + (v1 - v0) * tb), (u1, v0 + (v1 - v0) * ta), (u0, v0 + (v1 - v0) * ta))); R.quad("paper", q(k / 2, yb, zb - 0.0006), q(-k / 2, yb, zb - 0.0006), q(-k / 2, ya, za - 0.0006), q(k / 2, ya, za - 0.0006))
    [R.cyl(PB, (-w / 2 + 0.19, y, z), (w / 2 - 0.19, y, z), 0.007, 10) for y, z in ((0.33, 0.33), (0.2, 0.3), (0.12, 0.2), (0.12, 0.08))]; [R.tube(PB, [(s * (w / 2 - 0.19), 0.33, 0.0), (s * (w / 2 - 0.19), 0.33, 0.33), (s * (w / 2 - 0.19), 0.12, 0.22), (s * (w / 2 - 0.19), 0.12, 0.0)], 0.007, 8, bend=0.05) for s in (-1, 1)]
def tvset(R, f, key, x, y, z, w=1.2, a=0.0, name="телевизор"): item(R, name, f, x, y, z, a, "wall", False); R.box(PB, (0.4, 0.25, 0.04), (0, 0, 0.02), b=0.003); screen(R, key, w, w * 0.5625, (0, 0, 0.075), 0, 0, 0.01, 0.03, False)
def split(R, f, x, y, z, a=0.0, w=0.85): item(R, "кондиционер настенный", f, x, y, z, a, "wall", False); R.box("plastic_white", (w, 0.28, 0.2), (0, 0, 0.1), b=0.03); R.box("plastic_grey", (w - 0.1, 0.006, 0.05), (0, -0.138, 0.13), (0.4, 0, 0), 0.002); R.box("led_green", (0.02, 0.006, 0.002), (w / 2 - 0.08, -0.04, 0.2), b=0.0006)
def fridge(R, f, h=1.83, w=0.595, m=WH):
    item(R, "холодильник", f); k = 0.36 * h; R.box(m, (w, h, 0.55), (0, h / 2 + 0.02, -0.025), b=0.006); R.box(BK, (w - 0.035, 0.05, 0.5), (0, 0.025, -0.03), b=0.003); [R.box(m, (w, b - a, 0.055), (0, (a + b) / 2, 0.281), b=0.01) for a, b in ((0.05, k), (k + 0.01, h + 0.02))]; [R.tube("chrome", [(w / 2 - 0.05, a, 0.305), (w / 2 - 0.05, a, 0.345), (w / 2 - 0.05, b, 0.345), (w / 2 - 0.05, b, 0.305)], 0.007, 10, bend=0.02) for a, b in ((k - 0.28, k - 0.04), (k + 0.05, k + 0.45))]
def kettle(R, f, x, y, z, a=0.0, k=1.0):
    item(R, "чайник электрический", f, x, y, z, a, col=False); R.lathe(BK, [(0, 0), (0.085, 0), (0.088, 0.004), (0.082, 0.022), (0, 0.022)], (0, 0, 0), 32); R.lathe("steel_pot", [(0.078, 0.022), (0.08, 0.03), (0.066, 0.19), (0.055, 0.215), (0, 0.222)], (0, 0, 0), 36); R.cyl(BK, (0, 0.22, 0), (0, 0.236, 0), 0.014, 16); R.tube(BK, [(0, 0.205, -0.052), (0, 0.215, -0.115), (0, 0.07, -0.115), (0, 0.06, -0.073)], 0.011, 12, bend=0.035); R.tube("steel_pot", [(0, 0.165, 0.06), (0, 0.2, 0.1)], 0.013, 12)
def microwave(R, f, x, y, z, a=0.0, m=PB): item(R, "микроволновая печь", f, x, y, z, a); R.box(m, (0.46, 0.255, 0.35), (0, 0.139, 0), b=0.006); R.box("glass_dark", (0.3, 0.18, 0.006), (-0.055, 0.14, 0.177), b=0.002); R.box("alu", (0.012, 0.19, 0.014), (0.108, 0.14, 0.182), b=0.003); [R.cyl("rubber", (q * 0.19, 0, r * 0.13), (q * 0.19, 0.013, r * 0.13), 0.012, 12) for q in (-1, 1) for r in (-1, 1)]; R.cyl("alu", (0.17, 0.09, 0.174), (0.17, 0.09, 0.193), 0.021, 24); R.box("led_green", (0.055, 0.02, 0.002), (0.17, 0.215, 0.1755), b=0.0005)

# ------------------------------------------------ стены: доски, карты, крючки
def whiteboard(R, f, x, y, z, w=1.5, h=1.0, a=0.0, key="wb"):
    item(R, "доска магнитно-маркерная", f, x, y, z, a, "wall", False); R.box("alu", (w, h, 0.016), (0, 0, 0.008), b=0.003); b = w / 2 - 0.022; c = h / 2 - 0.022; R.box("hpl_white", (2 * b, 2 * c, 0.002), (0, 0, 0.0162), b=0.0004)
    if key: u = L.SG[key]; k = min(2 * b * 0.96 / u[4], 2 * c * 0.94 / u[5]); pic(R, key, (-u[4] * k / 2, -u[5] * k / 2, 0.0176), (u[4] * k / 2, -u[5] * k / 2, 0.0176), (u[4] * k / 2, u[5] * k / 2, 0.0176), (-u[4] * k / 2, u[5] * k / 2, 0.0176), "")
    R.box("alu", (w * 0.6, 0.008, 0.06), (0, -h / 2 + 0.006, 0.046), b=0.002); [R.cyl(m, (-0.2 + i * 0.13, -h / 2 + 0.018, 0.05), (-0.1 + i * 0.13, -h / 2 + 0.018, 0.05), 0.008, 12) for i, m in enumerate(("plastic_blue", "plastic_red", BK))]; R.box("plastic_blue", (0.12, 0.025, 0.045), (0.27, -h / 2 + 0.0225, 0.05), b=0.004)
def wsign(R, f, key, x, y, z, a=0.0, frame="alu", w=None, t=0.006, lit=False, name=None): R.item(name or "табличка", "wall", False); sign(R, key, f.p(x, y, z), f.a + a, frame, lit, t, w)
def hooks(R, f, x, y, z, a=0.0, w=0.6, n=5, name="вешалка настенная"): item(R, name, f, x, y, z, a, "wall"); R.e("oak_x", -w / 2, w / 2, 0, 0.12, 0, 0.02, 0.003); [(R.tube("chrome", [(q, 0.07, 0.018), (q, 0.07, 0.06), (q, 0.105, 0.085)], 0.0055, 8, bend=0.02), R.tube("chrome", [(q, 0.04, 0.018), (q, 0.025, 0.045), (q, 0.05, 0.06)], 0.005, 8, bend=0.015)) for q in (-w / 2 + (i + 0.5) * w / n for i in range(n))]
def firecab(R, f, x, y, z, a=0.0):
    """Шкаф пожарного крана с огнетушителем."""
    item(R, "шкаф пожарный", f, x, y, z, a, "wall"); R.box("paint_red", (0.54, 0.9, 0.22), (0, 0.45, 0.11), b=0.004); R.box("paint_red", (0.5, 0.86, 0.006), (0, 0.45, 0.222), b=0.002); R.box("glass_pane", (0.24, 0.3, 0.004), (0, 0.62, 0.2265), b=0); [R.box("alu", s, p, b=0.001) for s, p in (((0.27, 0.015, 0.006), (0, 0.4775, 0.227)), ((0.27, 0.015, 0.006), (0, 0.7625, 0.227)), ((0.015, 0.27, 0.006), (-0.1275, 0.62, 0.227)), ((0.015, 0.27, 0.006), (0.1275, 0.62, 0.227)))]; R.box("chrome", (0.025, 0.07, 0.014), (0.21, 0.45, 0.231), b=0.003); sign(R, "pk", (0, 0.24, 0.2252), 0, None, t=0.0008)
def clock(R, S, f, x, y, z, a=0.0): item(R, "часы настенные", f, x, y, z, a, "wall", False); R.scan(S, "wall_clock", (0, 0, 0.0005), 0, 0.9)
def rug(R, f, w, d, m="rubber_mat", name="ковёр"): item(R, name, f, col=False); R.box(m, (w, 0.005, d), (0, 0.0025, 0), b=0.0015)
def matgrid(R, f, w, d):
    item(R, "ковёр придверный", f, col=False); n = int(d / 0.024)
    for i in range(n): R.box("alu" if i % 2 else "rubber_mat", (w, 0.003 if i % 2 else 0.004, 0.0235), (0, 0.0015 if i % 2 else 0.002, -d / 2 + (i + 0.5) * 0.024), b=0.0008)
def planter(R, S, f, kind, x, z, a=0.0, k=1.0, r=1.0, h=0.345, m="planter"):
    """Комнатное растение в кашпо: pd, pc — пахира; an — антуриум; ca — калатея; fe — папоротник."""
    item(R, "растение", f, x, 0, z, a)
    if kind in ("pd", "pc"): return pachira(R, S, 0, 0, 0, kind[1], k, 0.0, r)
    s = h / 0.345; R.lathe(m, [(0, 0), (0.13 * r, 0), (0.138 * r, 0.006), (0.172 * r, 0.33 * s), (0.172 * r, h), (0.16 * r, h), (0.156 * r, h - 0.045)], seg=40); R.lathe("soil", [(0.157 * r, h - 0.045), (0.08 * r, h - 0.033), (0, h - 0.039)], seg=28); n, ox, oz, nd = dict(an=("anthurium_botany_01", 0, 0, "01_b"), ca=("calathea_orbifolia_01", 0, 0.02, "01_b"), fe=("fern_02", -0.03, 1.0, "02_a"))[kind]; R.scan(S, n, (-ox * k, h - 0.04, -oz * k), 0, k, nodes=[nd])
