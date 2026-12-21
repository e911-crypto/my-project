"""Монтажный лист узла ДВС в машинных осях двигателя (общий вариант install_drawing.py, 20.12.2026).

Узел — модуль с функцией draw_spec(side) → {"title", "zone" (x, y, z мм), "env" (поле формы, мм, < 0 внутри), "x_sec",
"front_right", "self" (префиксы своих деталей — пропустить), "contacts" ({префикс соседа: объяснение стыка})}.
Соседи: SCENE=<show.blend> — все детали сцены самосвала (двигатель и шасси) в осях двигателя (обратная матрица установки
load_scene.py), или BLEND=<eng.blend> — только двигатель.
Запуск: MOD=hd785_oilfilter SIDE=-1 SCENE=show.blend OUT=лист.png python3 qa/install_drawing_m.py
"""
import importlib
import math
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import PolyCollection, LineCollection  # noqa: E402

MOD = importlib.import_module(os.environ["MOD"])
SPEC = MOD.draw_spec(int(os.environ.get("SIDE", "-1")))
if os.environ.get("NOMOVE"):                          # лист по готовой сборке: перенесённые детали уже на новых местах — считать
    SPEC["moving"] = {}
ZONE = np.array(SPEC["zone"], float)
OUT = os.environ["OUT"]
src = os.environ.get("SCENE") or os.environ["BLEND"]
bpy.ops.wm.open_mainfile(filepath=src)
Tinv = np.eye(4)
if os.environ.get("SCENE"):
    T = Matrix.Translation((0, -3.11, 1.7)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    Tinv = np.array(T.inverted())
for modname, fn in SPEC.get("extra", ()):                  # соседние узлы, которых ещё нет в сцене: строятся модулем на месте
    from mlib import std_mats
    ec = bpy.data.collections.new("extra_" + modname); bpy.context.scene.collection.children.link(ec)
    getattr(importlib.import_module(modname), fn)(ec, std_mats())
    if os.environ.get("SCENE"):
        for o in ec.objects:
            o.matrix_world = T @ o.matrix_world
    print("построен сосед", modname, len(ec.objects), flush=True)


def mach(Pb):
    return np.stack([Pb[:, 0], Pb[:, 2], -Pb[:, 1]], 1) * 1000.0


NB = []
for o in bpy.data.objects:
    if o.type != "MESH" or not o.data.vertices or o.name.startswith(tuple(SPEC.get("self", ()))) or o.hide_render:
        continue
    M4 = Tinv @ np.array(o.matrix_world)
    bb = np.array([list(c) for c in o.bound_box]) @ M4[:3, :3].T + M4[:3, 3]
    bm = mach(bb)
    if (bm.max(0) < ZONE[:, 0]).any() or (bm.min(0) > ZONE[:, 1]).any():
        continue
    me = o.data; n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co)
    P = mach(co.reshape(-1, 3) @ M4[:3, :3].T + M4[:3, 3])
    me.calc_loop_triangles(); nt = len(me.loop_triangles)
    tri = np.empty(nt * 3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", tri)
    coll = o.users_collection[0].name if o.users_collection else ""
    NB.append((o.name, P, tri.reshape(-1, 3), coll))
print("соседей в окне:", len(NB), flush=True)
env = SPEC["env"]


def sample(P, tri, step=3.0):
    A, B, C = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
    ar = 0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1)
    big = ar > step * step
    out = [P]
    if big.any():
        k = np.minimum((ar[big] / (step * step)).astype(int) + 1, 400)
        idx = np.repeat(np.nonzero(big)[0], k)
        rng = np.random.default_rng(1); r1, r2 = rng.random(len(idx)), rng.random(len(idx)); s = np.sqrt(r1)
        out.append(A[idx] * (1 - s)[:, None] + B[idx] * (s * (1 - r2))[:, None] + C[idx] * (s * r2)[:, None])
    return np.concatenate(out)


rows = []; MOVED = {}
for name, P, tri, coll in NB:
    Q = sample(P, tri)
    Q = Q[np.all((Q >= ZONE[:, 0]) & (Q <= ZONE[:, 1]), 1)]
    if not len(Q):
        continue
    d = env(Q); i = int(np.argmin(d))
    tag = re.sub(r"\.\d+$", "", name.split("@")[0]); pn = name.split("@")[1] if "@" in name else ""
    mv = next((v for k, v in SPEC.get("moving", {}).items() if name.startswith(k)), None)
    if mv:
        MOVED.setdefault(mv, 0); MOVED[mv] += 1
        continue
    exp = next((v for k, v in SPEC.get("contacts", {}).items()            # «=имя» — точное имя детали, иначе — префикс
                if (tag == k[1:] if k.startswith("=") else tag.startswith(k))), None)
    rows.append((float(d[i]), tag, pn, Q[i], coll, exp))
# свои трубки узла между собой (20.12.2026: трубы 15 и 16 фильтра масла пересекались — лист считал только соседей):
# SPEC["self_lines"] = [(имя, [(x, y, z) мм, …] — ось после скругления, радиус мм)]
SELF = []
sl = SPEC.get("self_lines", [])
for i in range(len(sl)):
    for j in range(i + 1, len(sl)):
        (na, A, ra), (nb, Bp, rb) = sl[i], sl[j]
        A, Bp = np.asarray(A, float), np.asarray(Bp, float)
        t = np.linspace(0.0, 1.0, 21)[:, None]
        SA = np.concatenate([a + (b - a) * t for a, b in zip(A[:-1], A[1:])])
        SB = np.concatenate([a + (b - a) * t for a, b in zip(Bp[:-1], Bp[1:])])
        best, at = 1e9, None
        for k0 in range(0, len(SA), 2000):
            D = np.linalg.norm(SA[k0:k0 + 2000, None, :] - SB[None, :, :], axis=2)
            ii, jj = np.unravel_index(np.argmin(D), D.shape)
            if D[ii, jj] < best:
                best, at = float(D[ii, jj]), SA[k0 + ii]
        SELF.append((best - ra - rb, na + " × " + nb, at))
print("свои трубки:", [(round(g, 1), n) for g, n, _ in SELF], flush=True)
rows.sort(key=lambda r: r[0])
print("ближайшие:", [(round(r[0], 1), r[1], r[4]) for r in rows[:30]], flush=True)
for r in rows[:14]:
    print("  %7.1f %-28s x%6.0f y%5.0f z%6.0f%s" % (r[0], r[1][:28], r[3][0], r[3][1], r[3][2], " [стык]" if r[5] else ""), flush=True)

# ============================ лист в стиле чертежа (20.12.2026, указание заказчика: «как в AutoCAD, профессионально, чёрно-белый,
# с цветовыми выделениями для понимания»): видимые контуры соседей — тонкие чёрные линии (z-буфер по точкам), узел — толстая синяя
# линия с лёгкой заливкой, разрез — штриховка, точки сближения — выноски с номерами (красные — пересечение, оранжевые — < 3 мм),
# рамка и основная надпись по ЕСКД (ГОСТ 2.104), таблица зазоров.
from skimage.measure import find_contours  # noqa: E402
import datetime  # noqa: E402
st = max(3.0, float(max(ZONE[:, 1] - ZONE[:, 0])) / 300.0)
gx = np.arange(ZONE[0, 0], ZONE[0, 1], st); gy = np.arange(ZONE[1, 0], ZONE[1, 1], st); gz = np.arange(ZONE[2, 0], ZONE[2, 1], st)
GX, GY, GZ = np.meshgrid(gx, gy, gz, indexing="ij")
FLD = np.concatenate([env(np.stack([GX[k:k + 8].ravel(), GY[k:k + 8].ravel(), GZ[k:k + 8].ravel()], 1)) for k in range(0, len(gx), 8)]).reshape(GX.shape)
SIDE = int(os.environ.get("SIDE", "-1"))
INK, THIN, MID, THICK = "black", 0.35, 0.6, 1.6
NODE_C, NODE_F, RED, ORG = "#1f4fa8", (0.20, 0.45, 0.85, 0.13), "#d00000", "#e07000"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.style": "italic", "mathtext.default": "it", "axes.edgecolor": INK, "axes.linewidth": 0.6, "xtick.color": INK, "ytick.color": INK,
                     "xtick.labelsize": 9, "ytick.labelsize": 9})


def visible_edges(ia, ib, idp, s_near, pix):
    """Видимые контуры соседей в виде (ia, ib) при взгляде вдоль idp (ближе — больше s_near·координата): z-буфер по точкам деталей."""
    lo, hi = ZONE[[ia, ib], 0], ZONE[[ia, ib], 1]
    nx, ny = int((hi[0] - lo[0]) / pix) + 1, int((hi[1] - lo[1]) / pix) + 1
    depth = np.full((nx, ny), -1e18); lab = np.full((nx, ny), -1, np.int32)
    for k, (name, P, tri, coll) in enumerate(NB):
        Q = sample(P, tri, pix * 0.7)
        Q = Q[np.all((Q >= ZONE[:, 0]) & (Q <= ZONE[:, 1]), 1)]
        if not len(Q):
            continue
        u = ((Q[:, ia] - lo[0]) / pix).astype(int); v = ((Q[:, ib] - lo[1]) / pix).astype(int); dd = s_near * Q[:, idp]
        o = np.lexsort((dd, v, u)); u, v, dd = u[o], v[o], dd[o]
        last = np.r_[(u[1:] != u[:-1]) | (v[1:] != v[:-1]), True]
        u, v, dd = u[last], v[last], dd[last]
        better = dd > depth[u, v]
        depth[u[better], v[better]] = dd[better]; lab[u[better], v[better]] = k
    for _ in range(2):                                                         # мода 3×3: убирает «рябь» деталей на одной глубине
        pad = np.pad(lab, 1, constant_values=-1)
        nb9 = np.stack([pad[1 + di:1 + di + nx, 1 + dj:1 + dj + ny] for di in (-1, 0, 1) for dj in (-1, 0, 1)], 0)
        srt = np.sort(nb9, 0); run = np.ones_like(srt)
        for r_ in range(1, 9):
            run[r_] = np.where(srt[r_] == srt[r_ - 1], run[r_ - 1] + 1, 1)
        best = np.argmax(run, 0); mode = np.take_along_axis(srt, best[None], 0)[0]; cnt = np.take_along_axis(run, best[None], 0)[0]
        lab = np.where(cnt >= 5, mode, lab)
    segs = []
    for k in np.unique(lab[lab >= 0]):
        ii, jj = np.nonzero(lab == k)
        i0, i1, j0, j1 = max(ii.min() - 2, 0), min(ii.max() + 3, nx), max(jj.min() - 2, 0), min(jj.max() + 3, ny)
        m = (lab[i0:i1, j0:j1] == k).astype(float)
        if m.sum() < 3:
            continue
        for c in find_contours(m, 0.5):
            area = 0.5 * abs(np.dot(c[:, 0], np.roll(c[:, 1], 1)) - np.dot(c[:, 1], np.roll(c[:, 0], 1)))
            if len(c) < 12 or area < 40.0:                                     # пятна и «рябь» — не контур (ГОСТ: чертёж без шума)
                continue
            segs.append(np.c_[lo[0] + (c[:, 0] + i0) * pix, lo[1] + (c[:, 1] + j0) * pix])
    return segs


def node(ax, arr, X, Y, hatch=None):
    ax.contourf(X, Y, arr, levels=[-1e9, 0.0], colors=[NODE_F], zorder=3)
    if hatch:
        ax.contourf(X, Y, arr, levels=[-1e9, 0.0], colors="none", hatches=[hatch], zorder=3)
        plt.rcParams["hatch.color"] = NODE_C
    ax.contour(X, Y, arr, levels=[0.0], colors=[NODE_C], linewidths=THICK, zorder=4)


rows.sort(key=lambda r: r[0])
CALL = [r for r in rows if r[0] < 30.0][:12]                   # выноски: ближайшие соседи (до 30 мм)


def balloons(ax, ia, ib):
    for n, (d, tag, pn, q, coll, exp) in enumerate(CALL, 1):
        col = RED if d < 0 and not exp else (ORG if d < 3 and not exp else INK)
        x, y = q[ia], q[ib]
        ax.plot([x], [y], marker="o", ms=3, color=col, zorder=6)
        ax.annotate(str(n), (x, y), xytext=(18, 15), textcoords="offset points", fontsize=10, color=col, zorder=7, ha="center", va="center",
                    bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec=col, lw=0.7), arrowprops=dict(arrowstyle="-", color=col, lw=0.6))


def frame_view(ax, xl, yl, title, flip=False):
    ax.set_xlim(xl); ax.set_ylim(yl); ax.set_aspect("equal")
    if flip:
        ax.invert_xaxis()
    ax.set_title(title, fontsize=13, loc="left", pad=6, style="italic")
    ax.tick_params(length=2, width=0.4, pad=1)
    for sp in ax.spines.values():
        sp.set_linewidth(0.4)


W_MM, H_MM = 594.0, 420.0                                      # формат А2 альбомный
fig = plt.figure(figsize=(W_MM / 25.4, H_MM / 25.4), dpi=150)
mm = lambda x, y: (x / W_MM, y / H_MM)
fr = SPEC.get("front_right", True)
PIX = max(ZONE[:, 1] - ZONE[:, 0]) / 900.0
ex, ey, ez = ZONE[:, 1] - ZONE[:, 0]
CW, CH = 195.0, 178.0                                          # ячейка вида на листе, мм
s_fit = min(CW / ex, CH / ey, CH / ez, CW / ez)
DEN = next(d for d in (1, 1.5, 2, 2.5, 4, 5, 10, 15, 20, 25, 50) if 1.0 / d <= s_fit)   # стандартный масштаб (ГОСТ 2.302)
SC = 1.0 / DEN
wA, hA, hB, wC = ex * SC, ey * SC, ez * SC, ez * SC
xL, xR, yT, yB = 28.0, 28.0 + CW + 14.0, 22.0 + CH + 18.0, 22.0
axA = fig.add_axes([*mm(xL, yT), *mm(wA, hA)]); axB = fig.add_axes([*mm(xL, yB + CH - hB), *mm(wA, hB)])
axC = fig.add_axes([*mm(xR, yT), *mm(wC, hA)]); axD = fig.add_axes([*mm(xR, yB + CH - hA), *mm(wC, hA)])
axT = fig.add_axes([*mm(448, 66), *mm(141, 349)]); axT.axis("off"); axT.set_xlim(0, 1); axT.set_ylim(0, 1)
for ax_, (ia, ib, idp, sn), arr, grid, ttl, flip in [
        (axA, (0, 1, 2, SIDE), FLD.min(2), np.meshgrid(gx, gy, indexing="ij"), "1. Вид сбоку снаружи (вдоль z)" + ("; перёд справа" if fr else ""), fr),
        (axB, (0, 2, 1, 1), FLD.min(1), np.meshgrid(gx, gz, indexing="ij"), "2. Вид сверху (вдоль y)", fr),
        (axC, (2, 1, 0, -1), FLD.min(0).T, np.meshgrid(gz, gy, indexing="ij"), "3. Вид спереди (вдоль x)", False)]:
    segs = visible_edges(ia, ib, idp, sn, PIX)
    ax_.add_collection(LineCollection(segs, colors=INK, linewidths=THIN, zorder=2))
    node(ax_, arr, *grid)
    balloons(ax_, ia, ib)
    frame_view(ax_, ZONE[ia], ZONE[ib], ttl, flip)
    if ib == 1:
        ax_.axhline(0, color=INK, lw=0.4, ls=(0, (12, 3, 2, 3)), zorder=1)          # ось коленвала — штрихпунктир
xs = SPEC["x_sec"]
axB.axvline(xs, color=INK, lw=0.5, ls=(0, (12, 3, 2, 3)))
for yv in ZONE[2]:
    axB.annotate("А", (xs, yv), xytext=(-12 if fr else 12, 0), textcoords="offset points", fontsize=10, weight="bold", ha="center", va="center")
segs, scol = [], []
for name, P, tri, coll in NB:
    dx = P[:, 0] - xs; sg = np.sign(dx[tri]); t = tri[~((sg > 0).all(1) | (sg < 0).all(1))]
    if not len(t):
        continue
    pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        pa, pb = P[t[:, a]], P[t[:, b]]; da, db = dx[t[:, a]], dx[t[:, b]]
        ok = (da * db) < 0; k = np.where(ok, da / np.where(ok, da - db, 1.0), 0.0)
        pts.append((ok, pa + (pb - pa) * k[:, None]))
    for i in range(len(t)):
        qs = [p[i] for ok, p in pts if ok[i]]
        if len(qs) == 2:
            segs.append([(qs[0][2], qs[0][1]), (qs[1][2], qs[1][1])])
axD.add_collection(LineCollection(segs, colors=INK, linewidths=MID, zorder=2))
ix = int(np.argmin(np.abs(gx - xs)))
GYY, GZZ = np.meshgrid(gy, gz, indexing="ij"); node(axD, FLD[ix], GZZ, GYY, hatch="////")
frame_view(axD, ZONE[2], ZONE[1], f"4. Разрез А–А (x {xs:.0f})")
axD.axhline(0, color=INK, lw=0.4, ls=(0, (12, 3, 2, 3)))
# ---- таблица зазоров
axT.text(0.0, 1.0, "ЗАЗОРЫ ДО СОСЕДЕЙ, мм", fontsize=13, weight="bold", va="top", transform=axT.transAxes)
axT.text(0.0, 0.982, "< 0 — пересечение (красный); < 3 — тесно (оранжевый); [стык] — плоскость прилегания, резьба", fontsize=8.0, va="top", transform=axT.transAxes)
yy = 0.952
hdr = f"{'№':>2} {'зазор':>6}  {'деталь':20s} {'номер':13s} {'x':>5} {'y':>5} {'z':>5}"
axT.text(0.0, yy, hdr, fontsize=8.2, family="DejaVu Sans Mono", style="italic", transform=axT.transAxes, weight="bold", va="top"); yy -= 0.006
axT.add_line(plt.Line2D([0, 1], [yy, yy], color=INK, lw=0.6, transform=axT.transAxes, clip_on=False)); yy -= 0.006
for g, n_, q in SELF:
    col = RED if g < 0 else (ORG if g < 3 else INK)
    axT.text(0.0, yy, f"   {g:7.1f}  СВОИ: {n_}", fontsize=8.2, family="DejaVu Sans Mono", style="italic", transform=axT.transAxes, color=col, va="top"); yy -= 0.0168
for k_, n_ in MOVED.items():
    axT.text(0.0, yy, f"   переносится с узлом: {k_[:60]} — {n_} дет.", fontsize=8.0, family="DejaVu Sans Mono", style="italic", transform=axT.transAxes, color=INK, va="top"); yy -= 0.0168
cnt = 0
for d, tag, pn, q, coll, exp in rows:
    if d > 60 or cnt >= 48:
        break
    nb = next((i for i, r in enumerate(CALL, 1) if r[1] == tag and r[0] == d), None)
    col = INK if exp else (RED if d < 0 else (ORG if d < 3 else INK))
    axT.text(0.0, yy, f"{(str(nb) if nb else ''):>2} {d:6.1f}  {tag[:20]:20s} {pn[:13]:13s} {q[0]:5.0f} {q[1]:5.0f} {q[2]:5.0f}" + (" [стык]" if exp else ""),
             fontsize=8.2, family="DejaVu Sans Mono", style="italic", transform=axT.transAxes, color=col, va="top", weight="bold" if (d < 3 and not exp) else "normal")
    yy -= 0.0168; cnt += 1
axT.text(0.0, 0.0, "Обозначения: синяя толстая линия — устанавливаемый узел (поле формы модуля);\nтонкие чёрные — видимые контуры "
         "деталей двигателя и шасси; штрихпунктир — ось коленвала и плоскость разреза; № — выноска к строке таблицы.", fontsize=7.6, va="bottom", transform=axT.transAxes)
# ---- рамка и основная надпись (ЕСКД: поле подшивки 20 мм, остальные 5 мм; штамп 185 × 55)
fa = fig.add_axes([0, 0, 1, 1]); fa.set_xlim(0, W_MM); fa.set_ylim(0, H_MM); fa.axis("off"); fa.patch.set_alpha(0)
fa.plot([20, W_MM - 5, W_MM - 5, 20, 20], [5, 5, H_MM - 5, H_MM - 5, 5], color=INK, lw=1.4)
X0, Y0_ = W_MM - 5 - 185, 5
fa.plot([X0, X0, W_MM - 5], [Y0_, Y0_ + 55, Y0_ + 55], color=INK, lw=1.4)
for yl in (Y0_ + 15, Y0_ + 30, Y0_ + 40):
    fa.plot([X0 + 70, W_MM - 5], [yl, yl], color=INK, lw=0.6)
for xl in (X0 + 70, X0 + 135, X0 + 155):
    fa.plot([xl, xl], [Y0_, Y0_ + 55], color=INK, lw=0.6)
for k_ in range(1, 5):
    fa.plot([X0, X0 + 70], [Y0_ + 11 * k_, Y0_ + 11 * k_], color=INK, lw=0.35)
fa.plot([X0 + 17, X0 + 17], [Y0_, Y0_ + 55], color=INK, lw=0.35); fa.plot([X0 + 45, X0 + 45], [Y0_, Y0_ + 55], color=INK, lw=0.35)
ttl = SPEC["title"]
import textwrap  # noqa: E402
for k_, ln in enumerate(textwrap.wrap(ttl, 36)[:3]):            # графа 1 — наименование (65 × 25)
    fa.text(X0 + 72, Y0_ + 38 - 6.5 * k_, ln, fontsize=8.0, weight="bold", va="top")
fa.text(X0 + 72, Y0_ + 13, "Монтажный лист до установки узла", fontsize=8.0, va="top")
fa.text(X0 + 72, Y0_ + 53, "Обозначение: " + os.environ["MOD"] + ".МЛ", fontsize=12, weight="bold", va="top")   # графа 2
fa.text(X0 + 137, Y0_ + 38, "Масштаб", fontsize=8, va="top"); fa.text(X0 + 137, Y0_ + 32, f"1:{DEN:g}", fontsize=12, weight="bold", va="top")
fa.text(X0 + 157, Y0_ + 38, "Лист 1", fontsize=8, va="top"); fa.text(X0 + 157, Y0_ + 32, "Листов 1", fontsize=8, va="top")
fa.text(X0 + 137, Y0_ + 13, "Мм. Оси двигателя: x — вдоль коленвала,\nперёд −x; y — вверх; z — вбок, правый ряд −z", fontsize=6.5, va="top")
for k_, (a_, b_) in enumerate([("Разраб.", "Claude"), ("Пров.", ""), ("Т.контр.", ""), ("Н.контр.", ""), ("Утв.", "")]):
    fa.text(X0 + 1, Y0_ + 55 - 11 * k_ - 3, a_, fontsize=8, va="top"); fa.text(X0 + 19, Y0_ + 55 - 11 * k_ - 3, b_, fontsize=8, va="top")
fa.text(X0 + 47, Y0_ + 52, datetime.date.today().strftime("%d.%m.%Y"), fontsize=8, va="top")
fig.savefig(OUT, dpi=150, facecolor="white")
print("SAVED", OUT, "строк", cnt)
