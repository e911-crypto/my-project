"""Монтажный чертёж узла ДО установки в модель (указание заказчика 20.12.2026: «сначала чертёж с четырёх ракурсов на бумаге,
с точным положением, чтобы ничто ничего не задевало, потом деталь в модель»).

Узел задаётся модулем с параметрами (сейчас — маслоохладитель hd785_oilcooler: Frame, cover_f и размеры). Соседи берутся из
собранного двигателя (BLEND). Деталь узла в сцену не ставится: её форма — поле расстояний крышки и простые тела крепежа,
поэтому зазор до любой точки соседа считается прямо как значение поля (мм).

Листы: вид на стенку снаружи, вид сверху, вид спереди, разрез А–А поперёк крышки + таблица зазоров до каждого соседа.
Переносы деталей с местом ОЦЕНКА (рейки, пробки) показаны уже на новом месте, их старый контур — штрихом.
Запуск: BLEND=eng.blend SIDE=-1|1 OUT=лист.png python3 qa/install_drawing.py
"""
import math
import os
import re
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import hd785_oilcooler as OC  # noqa: E402
import hd785_sdf as SD  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import PolyCollection, LineCollection  # noqa: E402
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch  # noqa: E402

SIDE = int(os.environ.get("SIDE", "-1"))
OUT = os.environ["OUT"]
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
F = OC.Frame(SIDE)
O = np.asarray(F.O, float); E = np.asarray(F.E, float)
ZONE = np.array([[-110.0, 720.0], [-110.0, 360.0], [-40.0, 240.0]])        # u, v, w (мм) — окрестность узла


def to_local(Pb):
    return (Pb - O) @ E * 1000.0


def mach(Pb):
    return np.stack([Pb[:, 0], Pb[:, 2], -Pb[:, 1]], 1) * 1000.0          # машинные x, y, z (мм)


def loc2mach(L):
    return mach(O + (L / 1000.0) @ E.T)


# ---------------- переносы деталей с местом ОЦЕНКА (то, что меняется вместе с установкой узла) ----------------
NEW_RAIL_XC = 0.4755                                                       # рейки: рёбра 1,017 / 1,207 от переднего торца
OLD_RAIL_XC = {-1: -0.6365 + (0.637 + 0.827) / 2, 1: -0.6365 + (0.447 + 0.637) / 2}
PLUG_MAP = {-0.285: 0.350, -0.095: 0.415, 0.095: 0.545}                    # пробки 6215-81-9510 стенки: из-под крышки назад
P07046 = {(-0.300, 0.12): (-0.420, 0.12), (0.060, 0.12): (-0.455, 0.12)}   # пробки 07046 левой стенки
RAIL_GRP = {-1: "@A4010-001008", 1: "@A4010-001007"}
REROUTE = ("@A4050-002001", "@A4050-002004")                               # трубки высокого давления и подвода: пересобираются за рейкой
BUILT = os.environ.get("BUILT") == "1"     # лист по готовой сборке: узел уже в ней (его детали пропускаем), переносы сделаны, трубки — обычные соседи
SELF = ("ocR_", "ocL_")


def move_of(o, cen_m):
    """Сдвиг (Blender, м) для детали, которую переносим; None — не переносится."""
    n = o.name; zs = 1 if cen_m[2] > 0 else -1
    if zs != SIDE:
        return None
    if RAIL_GRP[SIDE] in n or ("@A4010-001009" in n):
        return np.array([NEW_RAIL_XC - OLD_RAIL_XC[SIDE], 0, 0])
    if re.match(r"(plug@6215-81-9510|o_ring@6215-81-9710)", n) and abs(abs(cen_m[2]) / 1000 - 0.265) < 0.02 and abs(cen_m[1] / 1000 - 0.045) < 0.02:
        for ox, nx in PLUG_MAP.items():
            if abs(cen_m[0] / 1000 - ox) < 0.01:
                return np.array([nx - ox, 0, 0])
    if SIDE > 0 and re.match(r"plug@07046-42(516|010)", n):
        for (ox, oy), (nx, ny) in P07046.items():
            if abs(cen_m[0] / 1000 - ox) < 0.01 and abs(cen_m[1] / 1000 - oy) < 0.01:
                return np.array([nx - ox, 0, ny - oy])
    return None


# ---------------- соседи ----------------
NB = []                                     # (имя, вершины Blender (N,3), треугольники (M,3), сдвиг|None, переносится_трубка)
for o in bpy.data.objects:
    if o.type != "MESH" or not o.data.vertices:
        continue
    if BUILT and o.name.startswith(SELF):
        continue
    bb = np.array([list(o.matrix_world @ __import__("mathutils").Vector(c)) for c in o.bound_box])
    L = to_local(bb)
    if (L.max(0) < ZONE[:, 0]).any() or (L.min(0) > ZONE[:, 1]).any():
        continue
    me = o.data; n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    mw = np.array(o.matrix_world); P = co @ mw[:3, :3].T + mw[:3, 3]
    me.calc_loop_triangles(); nt = len(me.loop_triangles)
    tri = np.empty(nt * 3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
    cen = mach(P.mean(0, keepdims=True))[0]
    mv = None if BUILT else move_of(o, cen)
    NB.append((o.name, P, tri, mv, (not BUILT) and any(r in o.name for r in REROUTE)))
print("соседей в окрестности:", len(NB), flush=True)

# ---------------- поле узла: крышка + крепёж и крышка 10 (мм) ----------------
def env_f(Q):
    d = OC.cover_f(Q)
    for k, pts in ((7, OC.BOLT7), (8, OC.BOLT8), (9, OC.BOLT9)):
        for bu, bv in pts:
            d = np.minimum(d, OC.HPI._cy(Q, 2, (bu, bv, 0), 8.7, OC.LUG_W[k], OC.LUG_W[k] + 7.0))
    for su, sv in OC.STUDS:
        d = np.minimum(d, OC.HPI._cy(Q, 2, (su, sv, 0), 8.7, 103.0, 113.0)); d = np.minimum(d, OC.HPI._cy(Q, 2, (su, sv, 0), 5.0, 113.0, 115.5))
    if SIDE > 0:
        d = np.minimum(d, OC.plate10_f(Q))
        for (bu, bv), (wh, pn, L, tag) in zip(OC.PAD_B, OC.PLATE10_BOLTS):
            d = np.minimum(d, OC.HPI._cy(Q, 2, (bu, bv, 0), 8.7, wh, wh + 7.0))
    else:
        d = np.minimum(d, OC.HPI._cy(Q, 1, (OC.PLUG14[0], 0, OC.PLUG14[1]), 11.0, OC.H_HEAD, OC.H_HEAD + 11.0))
    return d


def sample(P, tri, step=3.0):
    """Точки поверхности: вершины + точки на крупных треугольниках (шаг ≈ step мм)."""
    A, B, C = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
    ar = 0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1) * 1e6
    big = ar > step * step
    out = [P]
    if big.any():
        k = np.minimum((ar[big] / (step * step)).astype(int) + 1, 400)
        idx = np.repeat(np.nonzero(big)[0], k)
        rng = np.random.default_rng(1); r1, r2 = rng.random(len(idx)), rng.random(len(idx))
        s = np.sqrt(r1)
        out.append(A[idx] * (1 - s)[:, None] + B[idx] * (s * (1 - r2))[:, None] + C[idx] * (s * r2)[:, None])
    return np.concatenate(out)


EXPECT = {"wp_connector36": "стык площадки", "wp_oring37": "кольцо на площадке", "wp_bolt42": "болт в резьбе площадки"}
rows = []
for name, P, tri, mv, rer in NB:
    if rer:
        continue
    Pm = P + mv if mv is not None else P
    S = sample(Pm, tri); L = to_local(S)
    inz = np.all((L >= ZONE[:, 0]) & (L <= ZONE[:, 1]), 1)
    if not inz.any():
        continue
    L = L[inz]
    if name.startswith("cylinder_block"):
        L = L[L[:, 2] > 0.5]                          # плоскость стенки (w ≤ 0,5) — привалочная, это не пересечение
        M_ = loc2mach(L) / 1000.0 if len(L) else L     # рёбра на обработанной площадке будут срезаны (OC.block_pads) — их не считаем
        for x0, x1, y0, y1, s_ in OC.block_pads():
            if s_ == SIDE and len(L):
                keep = ~((M_[:, 0] > x0) & (M_[:, 0] < x1) & (M_[:, 1] > y0) & (M_[:, 1] < y1) & (np.abs(M_[:, 2]) < 0.330))
                L, M_ = L[keep], M_[keep]
        if not len(L):
            continue
    d = env_f(L)
    i = int(np.argmin(d))
    tag = name.split("@")[0]; pn = name.split("@")[1] if "@" in name else ""
    rows.append((float(d[i]), tag, pn, L[i], mv is not None, EXPECT.get(re.sub(r"\.\d+$", "", tag))))
rows.sort(key=lambda r: r[0])
print("ближайшие:", [(round(r[0], 1), r[1]) for r in rows[:25]], flush=True)

# ---------------- поле крышки на сетке для видов ----------------
st = 2.0
gu = np.arange(-40.0, 650.0, st); gv = np.arange(-40.0, 300.0, st); gw = np.arange(-2.0, 160.0, st)
UU, VV, WW = np.meshgrid(gu, gv, gw, indexing="ij")
FLD = env_f(np.stack([UU.ravel(), VV.ravel(), WW.ravel()], 1)).reshape(UU.shape)
x_of = lambda u: OC.ORIGIN_X[SIDE] * 1000 - SIDE * u
y_of = lambda v: OC.Y0 * 1000 + v
z_of = lambda w: SIDE * (OC.Z_FACE * 1000 + w)
U_SEC = 300.0

fig = plt.figure(figsize=(26, 17), dpi=100)
gs = fig.add_gridspec(2, 3, width_ratios=[1.0, 1.0, 0.62], left=0.03, right=0.99, top=0.93, bottom=0.04, wspace=0.12, hspace=0.16)
axA, axB, axC, axD = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 1])
axT = fig.add_subplot(gs[:, 2]); axT.axis("off")
side_n = "ПРАВЫЙ (R.H., −z, со стороны водяного насоса)" if SIDE < 0 else "ЛЕВЫЙ (L.H., +z)"
fig.suptitle(f"Маслоохладитель A3310-001001 — {side_n}: монтажный чертёж до установки. Размеры в мм, машинные оси двигателя "
             f"(x вдоль коленвала, перёд = −x; y вверх от оси коленвала; z вбок)", fontsize=15, weight="bold")


def nb_draw(ax, ia, ib, keep, depth_key, sec=None):
    """Силуэты соседей в проекции на оси (ia, ib) машинных координат; keep(L) — какие треугольники брать."""
    polys, cols, old = [], [], []
    for name, P, tri, mv, rer in NB:
        Pm = P + mv if mv is not None else P
        L = to_local(Pm); M = mach(Pm)
        inz = np.all((L >= ZONE[:, 0]) & (L <= ZONE[:, 1]), 1)
        t = tri[inz[tri].all(1)]
        if not len(t):
            continue
        t = t[keep(L[t].mean(1))]
        if not len(t):
            continue
        if len(t) > 60000:
            t = t[np.random.default_rng(2).choice(len(t), 60000, replace=False)]
        pg = M[t][:, :, [ia, ib]]
        blk = name.startswith("cylinder_block")
        c = (0.80, 0.78, 0.70, 0.55) if blk else ((0.55, 0.55, 0.60, 0.30) if not rer else (0.6, 0.6, 0.6, 0.10))
        if mv is not None:
            c = (0.95, 0.70, 0.30, 0.45)
            Lo = to_local(P); Mo = mach(P)
            to = tri[np.all((Lo >= ZONE[:, 0]) & (Lo <= ZONE[:, 1]), 1)[tri].all(1)]
            if len(to):
                old.append(Mo[to][:, :, [ia, ib]])
        polys.append(pg); cols += [c] * len(pg)
    if polys:
        ax.add_collection(PolyCollection(np.concatenate(polys), facecolors=cols, edgecolors="none", zorder=1))
    for pg in old:
        ax.add_collection(PolyCollection(pg, facecolors="none", edgecolors=(0.85, 0.45, 0.1, 0.08), linewidths=0.3, linestyles="--", zorder=1))


def cover_sil(ax, arr, X, Y, label=None):
    ax.contourf(X, Y, arr, levels=[-1e9, 0.0], colors=[(0.55, 0.75, 0.95, 0.55)], zorder=3)
    ax.contour(X, Y, arr, levels=[0.0], colors=["#0b3d91"], linewidths=1.4, zorder=4)


def dim(ax, p0, p1, txt, off=(0, 0), col="k", fs=9):
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="<->", color=col, lw=0.9), zorder=8)
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], txt, color=col, fontsize=fs, ha="center", va="center",
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.5), zorder=9)


# ---- A: вид на стенку снаружи (x, y)
ax = axA; ax.set_title("1. Вид на стенку картера снаружи (по оси z)" + ("  — перёд справа" if SIDE < 0 else "  — перёд слева"), fontsize=12)
nb_draw(ax, 0, 1, lambda Lc: Lc[:, 2] > -5.0, None)
X2, Y2 = np.meshgrid(x_of(gu), y_of(gv), indexing="ij")
cover_sil(ax, FLD.min(2), X2, Y2)
rr = OC._round_rect(OC.EL_U[0], OC.EL_U[1], OC.EL_V[0], OC.EL_V[1], OC.EL_R)
ax.plot([x_of(a) for a, b in rr + rr[:1]], [y_of(b) for a, b in rr + rr[:1]], "--", color="#0b3d91", lw=1.0, zorder=5)
cv = OC.CAV
ax.add_patch(Rectangle((min(x_of(cv[0][0]), x_of(cv[0][1])), y_of(cv[1][0])), abs(cv[0][1] - cv[0][0]), cv[1][1] - cv[1][0], fill=False, ls=":", ec="#0b3d91", lw=0.8, zorder=5))
for pts, r in ((OC.BOLT7, 5.0), (OC.BOLT8, 5.0), (OC.BOLT9, 5.0)):
    for bu, bv in pts:
        ax.add_patch(Circle((x_of(bu), y_of(bv)), r, fill=False, ec="k", lw=0.8, zorder=6))
for su, sv in OC.STUDS:
    ax.add_patch(Circle((x_of(su), y_of(sv)), 8.7, fill=False, ec="#444", lw=0.8, zorder=6))
for pu, pv in OC.PORTS:
    ax.add_patch(Circle((x_of(pu), y_of(pv)), 12.5, fill=False, ec="#b5651d", lw=1.0, ls="--", zorder=6))
    ax.plot([x_of(pu)] * 2, [y_of(pv), y_of(OC.OIL_V)], color="#b5651d", lw=1.0, ls="--", zorder=6)
for (cu, cvv), r in OC.WIN:
    ax.add_patch(Circle((x_of(cu), y_of(cvv)), r, fill=False, ec="#1e7b34", lw=1.0, ls="--", zorder=6))
ax.add_patch(Circle((x_of(OC.PAD_C[0]), y_of(OC.PAD_C[1])), OC.PORT_R, fill=False, ec="#1e7b34", lw=1.2, zorder=6))
xa, xb = sorted([x_of(-26), x_of(OC.L_C + 26)])
ax.set_xlim(xa - 90, xb + 90); ax.set_ylim(y_of(-75), y_of(330))
if SIDE < 0:
    ax.invert_xaxis()
ax.axhline(0, color="k", lw=0.5, ls="-."); ax.text(ax.get_xlim()[0], 2, " ось коленвала y 0", fontsize=8, va="bottom")
for yy, tx in ((-115, "низ стенки y −115"), (168, "верх плоской стенки y 168")):
    ax.axhline(yy, color="#8a6d3b", lw=0.6, ls=":"); ax.text(ax.get_xlim()[1], yy + 2, tx + " ", fontsize=8, ha="right", color="#8a6d3b")
dim(ax, (x_of(0), y_of(-60)), (x_of(OC.L_C), y_of(-60)), f"крышка {OC.L_C:.0f}: x {min(x_of(0), x_of(OC.L_C)):.0f} … {max(x_of(0), x_of(OC.L_C)):.0f}", (0, -9))
dim(ax, (x_of(OC.L_C + 45), y_of(0)), (x_of(OC.L_C + 45), y_of(OC.H_C)), f"{OC.H_C:.0f}\ny {y_of(0):.0f}…{y_of(OC.H_C):.0f}", (0, 0))
dim(ax, (x_of(-60), y_of(0)), (x_of(-60), y_of(OC.H_HEAD)), f"головка\n{OC.H_HEAD:.0f}\nдо y {y_of(OC.H_HEAD):.0f}", (0, 0))
dim(ax, (-636.5, y_of(300)), (x_of(0), y_of(300)), f"{abs(x_of(0) + 636.5):.0f} от {'переднего' if SIDE < 0 else 'переднего'} торца блока" if SIDE < 0 else f"торец головки x {x_of(0):.0f}", (0, 8))
ax.set_aspect("equal"); ax.grid(True, lw=0.3, alpha=0.4)

# ---- B: вид сверху (x, z)
ax = axB; ax.set_title("2. Вид сверху (по оси y), выше y 300 не показано", fontsize=12)
nb_draw(ax, 0, 2, lambda Lc: Lc[:, 1] < 300.0, None)
Z2 = np.meshgrid(x_of(gu), z_of(gw), indexing="ij")
cover_sil(ax, FLD.min(1), Z2[0], Z2[1])
ax.set_xlim(*axA.get_xlim()); ax.set_ylim(sorted([z_of(-30), z_of(225)]))
for ww, tx in ((0, "стенка картера |z| 265"), (1, ""), (OC.W_FL, "фланец |z| 280"), (OC.W_OUT, "наружная грань |z| 363"), (OC.W_PAD, "площадка |z| 366")):
    if tx:
        ax.axhline(z_of(ww), color="#555", lw=0.5, ls=":"); ax.text(ax.get_xlim()[1], z_of(ww), " " + tx, fontsize=8, va="center", ha="left" if SIDE < 0 else "left")
ax.set_aspect("equal"); ax.grid(True, lw=0.3, alpha=0.4)

# ---- C: вид спереди (z, y)
ax = axC; ax.set_title("3. Вид спереди (по оси x, на торец головки)" if SIDE < 0 else "3. Вид спереди (по оси x, на заднюю опору)", fontsize=12)
nb_draw(ax, 2, 1, lambda Lc: np.ones(len(Lc), bool), None)
C2 = np.meshgrid(y_of(gv), z_of(gw), indexing="ij")
cover_sil(ax, FLD.min(0).T.T, C2[1], C2[0])
ax.set_xlim(sorted([z_of(-60), z_of(230)])); ax.set_ylim(y_of(-75), y_of(330))
ax.axhline(0, color="k", lw=0.5, ls="-.")
ax.set_aspect("equal"); ax.grid(True, lw=0.3, alpha=0.4)

# ---- D: разрез А–А (плоскость x = x_of(U_SEC))
ax = axD; xs = x_of(U_SEC)
ax.set_title(f"4. Разрез А–А по x {xs:.0f} (середина пакета): стенка, прокладка, полость, 11 пар пластин, канал масла", fontsize=12)
segs, scol = [], []
for name, P, tri, mv, rer in NB:
    Pm = P + mv if mv is not None else P
    M = mach(Pm); dx = M[:, 0] - xs
    s = np.sign(dx[tri]); cut = ~((s > 0).all(1) | (s < 0).all(1))
    t = tri[cut]
    if not len(t):
        continue
    # отрезок треугольника = две точки пересечения его рёбер с плоскостью
    pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        pa, pb = M[t[:, a]], M[t[:, b]]; da, db = dx[t[:, a]], dx[t[:, b]]
        ok = (da * db) < 0
        k = np.where(ok, da / np.where(ok, da - db, 1.0), 0.0)
        pts.append((ok, pa + (pb - pa) * k[:, None]))
    for i in range(len(t)):
        qs = [p[i] for ok, p in pts if ok[i]]
        if len(qs) == 2:
            segs.append([(qs[0][2], qs[0][1]), (qs[1][2], qs[1][1])])
            scol.append((0.35, 0.25, 0.1, 0.9) if name.startswith("cylinder_block") else (0.3, 0.3, 0.35, 0.7))
ax.add_collection(LineCollection(segs, colors=scol, linewidths=0.8, zorder=2))
iu = int(np.argmin(np.abs(gu - U_SEC)))
cover_sil(ax, FLD[iu], *np.meshgrid(z_of(gw), y_of(gv)))
for k in range(OC.N_PAIR):
    w0 = OC.W_PAIR0 + k * OC.P_PAIR
    for wa, wb in ((w0, w0 + 0.8), (w0 + OC.T_PAIR - 0.8, w0 + OC.T_PAIR)):
        ax.add_patch(Rectangle((min(z_of(wa), z_of(wb)), y_of(OC.EL_V[0])), 0.8, OC.EL_V[1] - OC.EL_V[0], fc="#333", ec="none", zorder=6))
    ax.add_patch(Rectangle((min(z_of(w0 + 0.9), z_of(w0 + OC.T_PAIR - 0.9)), y_of(OC.EL_V[0] + 8)), OC.T_PAIR - 1.8, OC.EL_V[1] - OC.EL_V[0] - 16,
                           fc="none", ec="#999", hatch="////", lw=0.0, zorder=6))
ax.add_patch(Rectangle((min(z_of(OC.EL_W[0]), z_of(OC.EL_W[0] + 2)), y_of(OC.EL_V[0])), 2, OC.EL_V[1] - OC.EL_V[0], fc="#333", zorder=6))
ax.add_patch(Rectangle((min(z_of(90), z_of(93)), y_of(OC.EL_V[0])), 3, OC.EL_V[1] - OC.EL_V[0], fc="#333", zorder=6))
ax.add_patch(Rectangle((min(z_of(0), z_of(1)), y_of(-10)), 1, OC.H_C + 20, fc="#2b8a3e", zorder=6))
ax.set_xlim(sorted([z_of(-60), z_of(200)])); ax.set_ylim(y_of(-75), y_of(300))
dim(ax, (z_of(0), y_of(250)), (z_of(OC.W_OUT), y_of(250)), f"глубина крышки {OC.W_OUT:.0f} (+1 прокладка)", (0, 8))
dim(ax, (z_of(OC.EL_W[0]), y_of(OC.EL_V[0] - 18)), (z_of(OC.EL_W[1]), y_of(OC.EL_V[0] - 18)), "пакет 80: 11 пар × 4 + зазоры воды 3", (0, -8))
ax.set_aspect("equal"); ax.grid(True, lw=0.3, alpha=0.4)

# ---- таблица зазоров
lines = ["ЗАЗОРЫ ДО СОСЕДЕЙ (поле крышки + крепёж, мм)", "отрицательное — пересечение; < 3 — тесно", ""]
cnt = 0
for d, tag, pn, L, moved, exp in rows:
    if d > 60:
        break
    m = loc2mach(L[None])[0]
    note = (" [" + exp + "]") if exp else (" [перенос]" if moved else "")
    col = "#666" if exp else ("#c00000" if d < 0 else ("#d97706" if d < 3 else "#1e7b34"))
    lines.append((f"{d:7.1f}  {tag[:26]:26s} {pn[:16]:16s} x{m[0]:5.0f} y{m[1]:4.0f} z{m[2]:5.0f}{note}", col))
    cnt += 1
    if cnt >= 50:
        break
yy = 0.995
for ln in lines:
    txt, col = (ln, "k") if isinstance(ln, str) else ln
    axT.text(0.0, yy, txt, fontsize=8.6 if not isinstance(ln, str) else 10, family="monospace", color=col, va="top", transform=axT.transAxes,
             weight="bold" if isinstance(ln, str) and ln else "normal")
    yy -= 0.0165
axT.text(0.0, 0.02, "Цвета: синий — крышка 6215-61-2113 с крепежом (форма из поля); штрих — элемент, полость, каналы масла (коричн.),\n"
         "окна воды (зелён.); серый — детали двигателя; бежевый — блок; оранжевый — переносимые детали (рейка, пробки) на новом месте,\n"
         "их прежний контур — штрихом; бледные — трубки высокого давления и подвода, пересобираются после переноса рейки.",
         fontsize=8.5, transform=axT.transAxes, va="bottom")
fig.savefig(OUT, dpi=100, facecolor="white")
print("SAVED", OUT, "строк зазоров", cnt)
