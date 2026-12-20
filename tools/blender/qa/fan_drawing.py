"""Чертёж вентилятора 600-645-7450 (A5030-001001) по параметрам hd785_fan: вид спереди, вид сбоку, сечения пера,
разрез по ряду заклёпок, таблица размеров с источниками. Формат А2, рамка и основная надпись по ЕСКД.

Запуск: PYTHONPATH=<sk_site>:<mp_site>:tools/blender OUT=fan.png python3 tools/blender/qa/fan_drawing.py
"""
import datetime
import math
import os
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import hd785_fan as H  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Polygon, FancyArrowPatch  # noqa: E402
from skimage import measure  # noqa: E402

OUT = os.environ.get("OUT", "fan_600-645-7450.png")
INK, THIN, MID, THICK = "black", 0.3, 0.5, 0.9
BLUE = "#1f4fbf"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.style": "italic", "mathtext.default": "it", "hatch.linewidth": 0.35,
                     "hatch.color": INK, "axes.linewidth": 0.0})
DASH = (0, (6, 3))                 # невидимый контур — штрих
AXL = (0, (14, 3, 2, 3))           # осевая — штрихпунктир
PHANT = (0, (14, 3, 2, 3, 2, 3))   # смежная деталь — штрих-двухпунктир
F = H.field()
AXC = (0.0, 0.0)                   # ось вентилятора на листе: (z, y) относительно оси
X_HM = 0.0                         # середина пластины ступицы по x (начало осевой координаты чертежа)
X_M = H.x_mean(X_HM)


def contours(mask, x0, y0, h, level=0.5, min_len=8):
    out = []
    for c in measure.find_contours(mask.astype(float), level):
        if len(c) >= min_len:
            out.append(np.c_[x0 + c[:, 0] * h, y0 + c[:, 1] * h])
    return out


def field_contours(arr, x0, y0, h, level=0.0):
    return [np.c_[x0 + c[:, 0] * h, y0 + c[:, 1] * h] for c in measure.find_contours(arr, level) if len(c) > 6]


def rot(P, th):
    c, s = math.cos(th), math.sin(th)
    return np.c_[P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c]


def front(P_xy_local, k):
    """Точки (x', y') лопасти k → вид спереди (z вправо, y вверх): u = x'·e + y'·f, e = (cos θ, sin θ) в (y, z)."""
    th = math.radians(H.TH0) + 2 * math.pi * k / H.N_BL
    y = P_xy_local[:, 0] * math.cos(th) - P_xy_local[:, 1] * math.sin(th)
    z = P_xy_local[:, 0] * math.sin(th) + P_xy_local[:, 1] * math.cos(th)
    return np.c_[z, y]


def dim(ax, p1, p2, off, text, fs=9, ext=True, rot_text=True):
    """Линейный размер между p1 и p2 со смещением off (вектор), стрелки внутрь."""
    p1, p2, off = np.array(p1, float), np.array(p2, float), np.array(off, float)
    a, b = p1 + off, p2 + off
    if ext:
        for p, q in ((p1, a), (p2, b)):
            d = q - p; n = np.linalg.norm(d)
            if n > 1e-6:
                ax.plot([p[0], q[0] + d[0] / n * 2.0 * SCL[ax]], [p[1], q[1] + d[1] / n * 2.0 * SCL[ax]], color=INK, lw=THIN)
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<|-|>", lw=THIN, color=INK, shrinkA=0, shrinkB=0, mutation_scale=7))
    m = (a + b) / 2; v = b - a; ang = math.degrees(math.atan2(v[1], v[0]))
    if ang > 90 or ang < -90:
        ang += 180
    ax.text(*m, text, fontsize=fs, ha="center", va="bottom", rotation=ang if rot_text else 0, rotation_mode="anchor")


def leader(ax, p, q, text, fs=8.5, col=INK, ha="left"):
    ax.annotate(text, p, xytext=q, fontsize=fs, color=col, ha=ha, va="center",
                arrowprops=dict(arrowstyle="-|>", lw=THIN, color=col, mutation_scale=6, shrinkA=0, shrinkB=0))


def setup(ax, xl, yl, title, den):
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect("equal"); ax.axis("off")
    ax.text(0.0, 1.0, title, transform=ax.transAxes, fontsize=13, va="bottom", ha="left")
    SCL[ax] = den / 1.0


SCL = {}
W_MM, H_MM = 594.0, 420.0
fig = plt.figure(figsize=(W_MM / 25.4, H_MM / 25.4), dpi=150)
mm = lambda x, y: (x / W_MM, y / H_MM)


def view(x, y, w_real, h_real, den):
    return fig.add_axes([*mm(x, y), *mm(w_real / den, h_real / den)])


# ======================= 1. Вид спереди (М 1:10) =======================
DEN_V = 10.0
RV = 860.0
ax1 = view(24.0, 228.0, 2 * RV, 2 * RV, DEN_V)
setup(ax1, (-RV, RV), (-RV, RV), "Вид спереди (М 1:10)", DEN_V)
cont_pl = field_contours(F.d_pl, F.x0, F.y0, F.h)
dp = F.d_pocket(F.X, F.Y)
pocket_in_blade = np.maximum(dp, F.d_pl + 0.5)
cont_pk = field_contours(pocket_in_blade, F.x0, F.y0, F.h)
cont_ins = field_contours(F.d_ins, F.x0, F.y0, F.h)
for k in range(H.N_BL):
    for c in cont_pl:
        ax1.add_patch(Polygon(front(c, k), closed=True, fc="white", ec=INK, lw=THICK, zorder=2))
    for c in cont_pk:
        ax1.plot(*front(c, k).T, color=INK, lw=MID, zorder=3)
    for c in cont_ins:
        ax1.plot(*front(c, k).T, color=INK, lw=THIN, ls=DASH, zorder=3)
# спайдер: проекция плоской пластины с закруткой на вид спереди
g = np.linspace(-540, 540, 1081)
U, V = np.meshgrid(g, g, indexing="ij")
d2 = H.spider_d2(U, V)
ins = d2 <= 0
P3 = H.spider_map(U[ins], V[ins], np.full(ins.sum(), -H.T_SP / 2), X_HM, (0.0, 0.0))
img = np.zeros((1081, 1081), bool)
iz = np.clip(np.round((P3[:, 2] + 540)).astype(int), 0, 1080); iy = np.clip(np.round((P3[:, 1] + 540)).astype(int), 0, 1080)
img[iz, iy] = True
img = ndi.binary_closing(img, iterations=2)
for c in contours(img, -540, -540, 1.0, min_len=20):
    ax1.add_patch(Polygon(c, closed=True, fc="white", ec=INK, lw=THICK, zorder=5))
# заклёпки, болты 2 с шайбами 3, оси
for k in range(H.N_BL):
    th = math.radians(H.TH0) + 2 * math.pi * k / H.N_BL
    for xr, yr in H.rivets():
        q = front(np.array([[xr, yr - 5 * math.sin(math.radians(H.BETA0))]]), k)[0]
        ax1.add_patch(Circle(q, H.RIV_HD / 2, fc="white", ec=INK, lw=THIN, zorder=6))
    e = np.array([math.sin(th), math.cos(th)])
    ax1.plot(*np.c_[e * 120, e * (RV - 20)], color=INK, lw=THIN, ls=AXL, zorder=1)
    c0 = e * H.R_BOLT
    ax1.add_patch(Circle(c0, 12.0, fc="white", ec=INK, lw=THIN, zorder=6))
    hx = np.array([[9.5 / math.cos(math.pi / 6) * math.cos(a + th), 9.5 / math.cos(math.pi / 6) * math.sin(a + th)] for a in np.arange(6) * math.pi / 3])
    ax1.add_patch(Polygon(c0 + hx, closed=True, fc="white", ec=INK, lw=MID, zorder=7))
ax1.add_patch(Circle(AXC, H.R_BORE, fc="none", ec=INK, lw=THICK, zorder=6))
ax1.add_patch(Circle(AXC, H.R_BOLT, fc="none", ec=INK, lw=THIN, ls=AXL, zorder=6))
ax1.plot([-RV + 30, RV - 30], [0, 0], color=INK, lw=THIN, ls=AXL, zorder=1)
ax1.plot([0, 0], [-RV + 30, RV - 30], color=INK, lw=THIN, ls=AXL, zorder=1)
r_max = np.hypot(F.X, F.Y)[F.d_pl < 0].max()
ax1.add_patch(Circle(AXC, r_max, fc="none", ec=INK, lw=THIN, ls=PHANT, zorder=1))
# стрелка вращения (по часовой при взгляде спереди)
a0, a1 = math.radians(150), math.radians(105)
arc = np.array([[math.sin(a) * (r_max + 40), math.cos(a) * (r_max + 40)] for a in np.linspace(a0, a1, 30)])
ax1.plot(*arc.T, color=INK, lw=MID)
ax1.annotate("", arc[-1], arc[-3], arrowprops=dict(arrowstyle="-|>", color=INK, lw=MID, mutation_scale=9))
ax1.text(*(arc[0] + np.array([-10, -60])), "вращение\n(по часовой)", fontsize=8.5, ha="right")
# размеры
dim(ax1, (-r_max, -RV + 70), (r_max, -RV + 70), (0, 0), f"Ø{2 * r_max:.0f}*", ext=False)
ax1.plot([-r_max, -r_max], [-RV + 60, -30], color=INK, lw=THIN, ls=(0, (2, 2))); ax1.plot([r_max, r_max], [-RV + 60, -30], color=INK, lw=THIN, ls=(0, (2, 2)))
leader(ax1, (H.R_BORE * 0.71, -H.R_BORE * 0.71), (330, -560), "Ø190 расточка", ha="left")
leader(ax1, (H.R_BOLT * math.sin(math.radians(120)), H.R_BOLT * math.cos(math.radians(120))), (420, -470), "6 отв. Ø13,5 на Ø224\n(болты 2 M12 × 115, шайбы 3)")
e0 = np.array([math.sin(math.radians(H.TH0)), math.cos(math.radians(H.TH0))])
dim(ax1, (0, 0), (0, H.L), (-320, 0), "520 (спица)")
th1 = math.radians(H.TH0) + 2 * math.pi / H.N_BL
leader(ax1, front(np.array([[440.0, 60.0]]), 1)[0], (650, 470), "спица 100 × 8,\n2 × 4 заклёпки Ø8")
leader(ax1, front(np.array([[560.0, 75.0]]), 1)[0], (700, 330), "гнездо с рамкой\nвставки (16)")
leader(ax1, front(np.array([[600.0, -150.0]]), 1)[0], (720, 160), "вставка перфор.\n(внутри пера)")
leader(ax1, front(np.array([[650.0, 300.0]]), 2)[0], (690, -300), "перо PA-GF\n(белое)")
# ======================= 2. Вид сбоку (М 1:10) =======================
pts = []
m = F.d_pl < 0
xp_, yp_ = F.X[m][::3], F.Y[m][::3]
for n_arr in (F.nf[m][::3], F.nb[m][::3]):
    for k in range(H.N_BL):
        pts.append(H.to_machine(k, xp_, yp_, n_arr, X_M, (0.0, 0.0)))
P = np.concatenate(pts)
xmn, xmx = P[:, 0].min(), P[:, 0].max()
ax2 = view(24.0 + 2 * RV / DEN_V + 6.0, 228.0, 360.0, 2 * RV, DEN_V)
setup(ax2, (-200, 160), (-RV, RV), "Вид сбоку (М 1:10)", DEN_V)
img = np.zeros((361, 1721), bool)
ix = np.clip(np.round(P[:, 0] + 200).astype(int), 0, 360); iy = np.clip(np.round(P[:, 1] + RV).astype(int), 0, 1720)
img[ix, iy] = True
img = ndi.binary_closing(ndi.binary_dilation(img, iterations=1), iterations=3)
for c in contours(img, -200, -RV, 1.0, min_len=30):
    ax2.add_patch(Polygon(c, closed=True, fc="white", ec=INK, lw=THICK, zorder=2))
# пластина ступицы и спицы (проекция), проставка 10 и болт 2
Ps = H.spider_map(U[ins][::4], V[ins][::4], np.full(ins[::1].sum(), 0.0)[::4], X_HM, (0.0, 0.0))
for nf in (-H.T_SP / 2, H.T_SP / 2):
    Q = H.spider_map(U[ins][::3], V[ins][::3], np.full(len(U[ins][::3]), nf), X_HM, (0.0, 0.0))
    img2 = np.zeros((361, 1721), bool)
    img2[np.clip(np.round(Q[:, 0] + 200).astype(int), 0, 360), np.clip(np.round(Q[:, 1] + RV).astype(int), 0, 1720)] = True
    img2 = ndi.binary_closing(ndi.binary_dilation(img2, iterations=1), iterations=2)
    for c in contours(img2, -200, -RV, 1.0, min_len=30):
        ax2.add_patch(Polygon(c, closed=True, fc="white", ec=INK, lw=MID, zorder=3))
sp0, sp1 = X_HM + H.T_SP / 2, X_HM + H.T_SP / 2 + 80.0
ax2.add_patch(Polygon([(sp0, -150), (sp1, -150), (sp1, 150), (sp0, 150)], closed=True, fc="none", ec=INK, lw=THIN, ls=PHANT, zorder=1))
ax2.text(sp1 + 4, 160, "проставка 10\n6219-61-3110\n(рис. 114)", fontsize=7.5, va="bottom")
for s in (1, -1):
    yb = s * H.R_BOLT
    ax2.add_patch(Polygon([(X_HM - H.T_SP / 2 - 2.5 - 8, yb - 9.5), (X_HM - H.T_SP / 2 - 2.5, yb - 9.5), (X_HM - H.T_SP / 2 - 2.5, yb + 9.5), (X_HM - H.T_SP / 2 - 8 - 2.5, yb + 9.5)], closed=True, fc="white", ec=INK, lw=MID, zorder=6))
    ax2.plot([X_HM - H.T_SP / 2 - 2.5, X_HM - H.T_SP / 2 - 2.5 + 115], [yb - 6, yb - 6], color=INK, lw=THIN, ls=DASH, zorder=1)
    ax2.plot([X_HM - H.T_SP / 2 - 2.5, X_HM - H.T_SP / 2 - 2.5 + 115], [yb + 6, yb + 6], color=INK, lw=THIN, ls=DASH, zorder=1)
ax2.plot([-190, 150], [0, 0], color=INK, lw=THIN, ls=AXL)
dim(ax2, (xmn, -RV + 60), (xmx, -RV + 60), (0, 0), f"{xmx - xmn:.0f}", ext=False)
ax2.plot([xmn, xmn], [-RV + 50, -200], color=INK, lw=THIN, ls=(0, (2, 2))); ax2.plot([xmx, xmx], [-RV + 50, -200], color=INK, lw=THIN, ls=(0, (2, 2)))
ax2.annotate("перёд\n(к радиатору)", (-190, RV - 60), xytext=(-120, RV - 60), fontsize=8, ha="left", va="center",
             arrowprops=dict(arrowstyle="-|>", lw=THIN, color=INK))


# ======================= сечения (М 1:2,5) =======================
def inv_param(xq, yv, X, it=3):
    """3D (x', y_v, X) лопасти → параметры (x', y', n): обратное отображение средней поверхности."""
    yq = yv.copy(); n = np.zeros_like(yv); xq2 = xq.copy()
    for _ in range(it):
        xs = F.sample(F.Xs, xq2, yq); N = F.sample(F.N, xq2, yq)
        n = (X - X_M - xs) * N[..., 0] + (yv - yq) * N[..., 2] + (xq - xq2) * N[..., 1]
        yq = yv - n * N[..., 2]; xq2 = xq - n * N[..., 1]
    return xq2, yq, n


def labels_at(xq, yv, X):
    """Метки материала в точках (x', y_v, X) лопасти 0: 1 — сталь спайдера, 2 — перо, 3 — вставка, 4 — накладка, 5 — заклёпка."""
    lab = np.zeros(xq.shape, int)
    xa, ya, n = inv_param(xq, yv, X)
    dpl = F.sample(F.d_pl, xa, ya); nf = F.sample(F.nf, xa, ya); nb = F.sample(F.nb, xa, ya)
    dpk = F.d_pocket(xa, ya); dins = F.sample(F.d_ins, xa, ya)
    blade = (dpl <= 0) & (n >= nf) & (n <= nb)
    insert = (dins <= 0) & (np.abs(n) <= H.INS_T / 2) & ~((dpk > 4) & (dins < -4) & (H.hex_holes(xa, ya) < 0))
    strap = (H.rbox(xa, ya, H.STRAP[1], H.STRAP[2], H.yp(H.STRAP[0] / 2) - H.yp(0), 15.0, H.yp(0)) <= 0) & (n >= H.N_BOSS[1]) & (n <= H.N_BOSS[1] + H.STRAP[3])
    riv = np.zeros_like(blade)
    for xr, yr in H.rivets():
        dr = np.hypot(xa - xr, ya - yr)
        riv |= (dr <= H.RIV_D / 2) & (n >= H.N_SP[0]) & (n <= H.N_BOSS[1] + H.STRAP[3])
        riv |= (dr <= H.RIV_HD / 2) & (n < H.N_SP[0]) & (n >= H.N_SP[0] - H.RIV_HT * np.sqrt(np.clip(1 - (dr / (H.RIV_HD / 2)) ** 2, 0, 1)))
        riv |= (dr <= 6.0) & (n > H.N_BOSS[1] + H.STRAP[3]) & (n <= H.N_BOSS[1] + H.STRAP[3] + 3.0 * np.sqrt(np.clip(1 - (dr / 6.0) ** 2, 0, 1)))
    # спица / ступица: обратная закрутка
    b = np.radians(H.BETA0) * H._ss((xq - H.TW[0]) / (H.TW[1] - H.TW[0]))
    yf = yv * np.cos(b) - (X - X_HM) * np.sin(b); nfp = yv * np.sin(b) + (X - X_HM) * np.cos(b)
    th = math.radians(H.TH0)
    u = xq * math.cos(th) - yf * math.sin(th); v = xq * math.sin(th) + yf * math.cos(th)
    steel = (H.spider_d2(u, v) <= 0) & (np.abs(nfp) <= H.T_SP / 2)
    lab[blade] = 2; lab[insert & ~riv] = 3; lab[strap & ~riv] = 4; lab[steel & ~riv] = 1; lab[riv] = 5
    return lab


HATCH = {1: "////", 2: "xxxx", 3: "\\\\\\\\", 4: "////", 5: "...."}
NAMES = {1: "спайдер (сталь)", 2: "перо (PA-GF)", 3: "вставка (сталь)", 4: "накладка (сталь)", 5: "заклёпка"}


def draw_section(ax, A, B, lab, ext):
    """A, B — оси сетки (мм на листе в масштабе вида), lab — метки (len(A), len(B))."""
    for k_, h_ in HATCH.items():
        m_ = (lab == k_).astype(float)
        if m_.sum() == 0:
            continue
        ax.contourf(A, B, m_.T, levels=[0.5, 1.5], colors="none", hatches=[h_], zorder=2)
        for c in measure.find_contours(m_, 0.5):
            if len(c) > 4:
                ax.plot(np.interp(c[:, 0], np.arange(len(A)), A), np.interp(c[:, 1], np.arange(len(B)), B), color=INK, lw=MID, zorder=3)


DEN_S = 2.5
# А–А: цилиндрическое сечение по 3-й паре заклёпок (r = 418,7) — развёртка по дуге
for title, r_s, xL, yL, slim, Xlim in [("А–А (r 419, по заклёпкам; развёртка, М 1:2,5)", math.hypot(H.RIV_X[2], H.yp(H.RIV_YF)), 205.0, 152.0, (-200, 200), (-70, 40)),
                                       ("Б–Б (r 650, перо; развёртка, М 1:2,5)", 650.0, 205.0, 82.0, (-220, 260), (-110, 55))]:
    s = np.arange(slim[0], slim[1], 0.4); Xg = np.arange(Xlim[0], Xlim[1], 0.25)
    S_, X_ = np.meshgrid(s, Xg, indexing="ij")
    ph = S_ / r_s
    lab = labels_at(r_s * np.cos(ph), r_s * np.sin(ph), X_ + X_HM)
    ax = view(xL, yL, slim[1] - slim[0], Xlim[1] - Xlim[0], DEN_S)
    setup(ax, slim, Xlim[::-1], "Сечение " + title, DEN_S)
    draw_section(ax, s, Xg, lab, None)
    ax.plot(slim, [0, 0], color=INK, lw=THIN, ls=AXL)
    m2 = lab == 2
    if m2.any():
        cols = np.where(m2.any(1))[0]; s0, s1 = s[cols[0]], s[cols[-1]]
        dim(ax, (s0, Xlim[0] + 8), (s1, Xlim[0] + 8), (0, 0), f"{s1 - s0:.0f} (по дуге)", fs=8.5, ext=False)
    b = H.BETA0 if r_s < 540 else float(np.degrees(np.interp(r_s, [540, 785], [math.radians(H.BETA0), math.radians(H.BETA_T)])))
    ax.text(slim[1] - 5, Xlim[1] + 4, f"угол установки {b:.0f}°", fontsize=8.5, ha="right", va="bottom")
    ax.text(slim[0] + 2, 3, "плоскость вращения", fontsize=7.5, va="bottom")
    ax.annotate("ход →", (slim[1] - 10, Xlim[0] + 20), fontsize=8, ha="right")

# В–В: по ряду заклёпок (y_f = +25 в плоскости спицы), перпендикулярно спице — от ступицы до конца бобышки (М 1:2)
DEN_B = 2.0
xg = np.arange(60.0, 600.0, 0.35); tg = np.arange(-24.0, 22.0, 0.2)
XQ, TQ = np.meshgrid(xg, tg, indexing="ij")
b0 = math.radians(H.BETA0)
YV = H.RIV_YF * math.cos(b0) + TQ * math.sin(b0); XX = X_HM - H.RIV_YF * math.sin(b0) + TQ * math.cos(b0)
lab = labels_at(XQ, YV, XX)
axB = view(24.0, 68.0, 540.0, 46.0, DEN_B)
setup(axB, (60, 600), (22, -24), "Разрез В–В (по ряду заклёпок, перпендикулярно спице, М 1:2)", DEN_B)
draw_section(axB, xg, tg, lab, None)
axB.plot([60, 600], [0, 0], color=INK, lw=THIN, ls=AXL)
for xr in H.RIV_X:
    axB.plot([xr, xr], [-20, 18], color=INK, lw=THIN, ls=AXL)
dim(axB, (H.RIV_X[0], 19), (H.RIV_X[1], 19), (0, 0), "67", fs=8)
dim(axB, (H.RIV_X[-1], 19), (H.L, 19), (0, 0), "35", fs=8)
leader(axB, (140, -1), (110, -18), "ступица (закрутка спицы 175…235)", fs=8)
leader(axB, (300, -12), (250, -21), "заклёпка Ø8, головка Ø14 × 4", fs=8)
leader(axB, (430, 8.5), (470, 18), "накладка 70 × 3", fs=8)
leader(axB, (545, 0), (560, -18), "вставка δ2 (рамка 16)", fs=8)
# легенда штриховок
axL = fig.add_axes([*mm(300, 68), *mm(95, 10)]); axL.axis("off"); axL.set_xlim(0, 95); axL.set_ylim(0, 10)
for i, (k_, h_) in enumerate(HATCH.items()):
    axL.add_patch(plt.Rectangle((i * 19, 5), 6, 4, fc="white", ec=INK, lw=THIN, hatch=h_))
    axL.text(i * 19 + 7, 7, NAMES[k_].split(" (")[0], fontsize=6.5, va="center")

# ======================= таблица размеров =======================
ROWS = [
    ("Т1", "Ø габарит / спица", f"Ø{2 * r_max:.0f}* / 520", "фото дв. 2,77 мм/пкс (ручьи C 25,5; длина 2050); болт M12×115 рис.112", "ОЦЕНКА ±10%"),
    ("Т2", "лопастей", "6", "рис. 112; все фото", ""),
    ("Т3", "расточка ступицы", "Ø190", "фото marun, IMG_2596: 0,85 R отв.", "ОЦЕНКА"),
    ("Т4", "отв. болтов 2", "6 × Ø13,5 на Ø224", "рис.112 (на осях спиц), фото; M12", "Ø ОЦЕНКА"),
    ("Т5", "спица", "100 × 520, R12", "фото: ширина 0,19 L", "ОЦЕНКА"),
    ("Т6", "толщина спайдера", "8", "фото marun_hub_number", "ОЦЕНКА"),
    ("Т7", "пластина ступицы", "R165, галтели R40", "фото marun, IMG_2596", "ОЦЕНКА"),
    ("Т8", "закрутка спицы", "r 175…235", "IMG_2594, IMG_2593", "ОЦЕНКА"),
    ("Т9", "угол установки", "20° → 14° к концу", "ширина спиц на фото под 36,5° (16°)", "ОЦЕНКА"),
    ("Т10", "прогиб профиля", "4 % хорды", "IMG_2594", "ОЦЕНКА"),
    ("Т11", "заклёпки", "2 × 4 на спицу, шаг 67", "IMG_2593, IMG_2596", ""),
    ("Т12", "рамка вставки", "16", "IMG_2593 (0,16 W)", ""),
    ("Т13", "гнездо / бобышка", "глуб. 8 / 16", "IMG_2593", "ОЦЕНКА"),
    ("Т14", "толщина пера", "7 → 5, кромки скругл.", "IMG_2591, IMG_2594", "ОЦЕНКА"),
    ("Т15", "вставка перфор.", "δ2, отв. Ø6 шаг 10", "IMG_2593, фото двигателя", "ОЦЕНКА"),
    ("Т16", "накладка сзади", "70 × 250 × 3", "фото двигателя (сзади)", "ОЦЕНКА"),
    ("Т17", "корень пера", "r 239", "IMG_2596: 0,44…0,47 L", ""),
    ("Т18", "план пера", "таблица TR / LE", "фото marun: гомография, пары лопастей", "±3 %"),
    ("Т19", "вращение", "по часовой (спереди)", "штамп ROTATION; коленвал", ""),
    ("Т20", "материал пера", "полиамид + стекловолокно", "Costex F-720-378 (композит)", ""),
]
axT = fig.add_axes([*mm(455, 66), *mm(134, 346)]); axT.axis("off"); axT.set_xlim(0, 1); axT.set_ylim(0, 1)
axT.text(0, 1, "РАЗМЕРЫ И ИСТОЧНИКИ", fontsize=13, va="top", weight="bold")
yy = 0.955
for row in ROWS:
    col = BLUE if row[4] else INK
    axT.text(0.0, yy, f"{row[0]}  {row[1]}: {row[2]}", fontsize=8.2, va="top", color=INK)
    axT.text(0.06, yy - 0.0165, f"{row[3]}" + (f"  [{row[4]}]" if row[4] else ""), fontsize=7.0, va="top", color=col)
    yy -= 0.040
axT.text(0.0, yy - 0.01, "* размер для справок; масштаб по фото двигателя —\n  уточняется при замере на машине.\n"
         "Синим — оценочные значения (ОЦЕНКА).\nСтроки Т — docs/measure/fan_600-645-7450.md", fontsize=7.6, va="top")
# технические требования
axN = fig.add_axes([*mm(24, 118), *mm(170, 32)]); axN.axis("off"); axN.set_xlim(0, 1); axN.set_ylim(0, 1)
axN.text(0, 1, "1. Вентилятор в сборе 600-645-7450: спайдер, 6 лопастей, вставки, накладки, 48 заклёпок — неразборный узел.\n"
         "2. Крепление: 6 болтов 2 01011-81215 (M12 × 115) с шайбами 3 01643-31232 через проставку 10 в корпус 2.\n"
         "3. Вращение по часовой стрелке при взгляде спереди (по штампу ROTATION на ступице); поток — к двигателю.\n"
         "4. Стальные детали — чёрная эмаль; перо — белый полиамид со стекловолокном; вставка видна сквозь перо.",
         fontsize=8.2, va="top", linespacing=1.5)

# ======================= рамка и основная надпись =======================
fa = fig.add_axes([0, 0, 1, 1]); fa.set_xlim(0, W_MM); fa.set_ylim(0, H_MM); fa.axis("off"); fa.patch.set_alpha(0)
fa.plot([20, W_MM - 5, W_MM - 5, 20, 20], [5, 5, H_MM - 5, H_MM - 5, 5], color=INK, lw=1.4)
X0, Y0 = W_MM - 5 - 185, 5
fa.plot([X0, X0, W_MM - 5], [Y0, Y0 + 55, Y0 + 55], color=INK, lw=1.4)
for yl in (Y0 + 15, Y0 + 30, Y0 + 40):
    fa.plot([X0 + 70, W_MM - 5], [yl, yl], color=INK, lw=0.6)
for xl in (X0 + 70, X0 + 135, X0 + 155):
    fa.plot([xl, xl], [Y0, Y0 + 55], color=INK, lw=0.6)
for k_ in range(1, 5):
    fa.plot([X0, X0 + 70], [Y0 + 11 * k_, Y0 + 11 * k_], color=INK, lw=0.35)
fa.plot([X0 + 17, X0 + 17], [Y0, Y0 + 55], color=INK, lw=0.35); fa.plot([X0 + 45, X0 + 45], [Y0, Y0 + 55], color=INK, lw=0.35)
fa.text(X0 + 72, Y0 + 53, "600-645-7450", fontsize=13, weight="bold", va="top")
fa.text(X0 + 72, Y0 + 38, "Вентилятор (A5030-001001, рис. 112)", fontsize=8.5, weight="bold", va="top")
fa.text(X0 + 72, Y0 + 32, "SAA12V140E-3, HD785-7", fontsize=8, va="top")
fa.text(X0 + 72, Y0 + 13, "Сборочный чертёж (по фото и каталогу)", fontsize=7.5, va="top")
fa.text(X0 + 137, Y0 + 38, "Масштаб", fontsize=8, va="top"); fa.text(X0 + 137, Y0 + 32, "1:10", fontsize=12, weight="bold", va="top")
fa.text(X0 + 157, Y0 + 38, "Лист 1", fontsize=8, va="top"); fa.text(X0 + 157, Y0 + 32, "Листов 1", fontsize=8, va="top")
fa.text(X0 + 137, Y0 + 13, "Масса ≈ см. табл.\nмм", fontsize=7, va="top")
for k_, (a_, b_) in enumerate([("Разраб.", "Claude"), ("Пров.", ""), ("Т.контр.", ""), ("Н.контр.", ""), ("Утв.", "")]):
    fa.text(X0 + 1, Y0 + 55 - 11 * k_ - 3, a_, fontsize=8, va="top"); fa.text(X0 + 19, Y0 + 55 - 11 * k_ - 3, b_, fontsize=8, va="top")
fa.text(X0 + 47, Y0 + 52, datetime.date.today().strftime("%d.%m.%Y"), fontsize=8, va="top")
fig.savefig(OUT, dpi=150, facecolor="white")
print("SAVED", OUT, "Ø%.0f" % (2 * r_max), "осевой размах %.0f…%.0f" % (xmn, xmx))
