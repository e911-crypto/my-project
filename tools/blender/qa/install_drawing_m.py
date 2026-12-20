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
    exp = next((v for k, v in SPEC.get("contacts", {}).items() if tag.startswith(k)), None)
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

st = 5.0
gx = np.arange(ZONE[0, 0], ZONE[0, 1], st); gy = np.arange(ZONE[1, 0], ZONE[1, 1], st); gz = np.arange(ZONE[2, 0], ZONE[2, 1], st)
GX, GY, GZ = np.meshgrid(gx, gy, gz, indexing="ij")
FLD = env(np.stack([GX.ravel(), GY.ravel(), GZ.ravel()], 1)).reshape(GX.shape)

fig = plt.figure(figsize=(26, 17), dpi=100)
gs = fig.add_gridspec(2, 3, width_ratios=[1.0, 1.0, 0.62], left=0.03, right=0.99, top=0.93, bottom=0.04, wspace=0.12, hspace=0.16)
axA, axB, axC, axD = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 1])
axT = fig.add_subplot(gs[:, 2]); axT.axis("off")
fig.suptitle(SPEC["title"] + ": монтажный лист до установки. Мм, машинные оси двигателя (x вдоль коленвала, перёд = −x; y вверх; z вбок)",
             fontsize=14, weight="bold")


def nb_draw(ax, ia, ib, keep):
    polys, cols = [], []
    for name, P, tri, coll in NB:
        inz = np.all((P >= ZONE[:, 0]) & (P <= ZONE[:, 1]), 1)
        t = tri[inz[tri].all(1)]
        if not len(t):
            continue
        t = t[keep(P[t].mean(1))]
        if not len(t):
            continue
        if len(t) > 50000:
            t = t[np.random.default_rng(2).choice(len(t), 50000, replace=False)]
        c = (0.80, 0.78, 0.70, 0.55) if name.startswith("cylinder_block") else ((0.45, 0.45, 0.50, 0.35) if coll == "blk" else (0.15, 0.15, 0.15, 0.45))
        polys.append(P[t][:, :, [ia, ib]]); cols += [c] * len(t)
    if polys:
        ax.add_collection(PolyCollection(np.concatenate(polys), facecolors=cols, edgecolors="none", zorder=1))


def sil(ax, arr, X, Y):
    ax.contourf(X, Y, arr, levels=[-1e9, 0.0], colors=[(0.55, 0.75, 0.95, 0.6)], zorder=3)
    ax.contour(X, Y, arr, levels=[0.0], colors=["#0b3d91"], linewidths=1.3, zorder=4)


fr = SPEC.get("front_right", True)
ax = axA; ax.set_title("1. Вид сбоку снаружи (по оси z)" + ("  — перёд справа" if fr else "  — перёд слева"), fontsize=12)
nb_draw(ax, 0, 1, lambda c: np.ones(len(c), bool))
sil(ax, FLD.min(2), *np.meshgrid(gx, gy, indexing="ij"))
ax.set_xlim(ZONE[0]); ax.set_ylim(ZONE[1]); ax.set_aspect("equal"); ax.grid(True, lw=0.3, alpha=0.4)
if fr:
    ax.invert_xaxis()
ax.axhline(0, color="k", lw=0.5, ls="-.")
ax = axB; ax.set_title("2. Вид сверху (по оси y)", fontsize=12)
nb_draw(ax, 0, 2, lambda c: np.ones(len(c), bool))
sil(ax, FLD.min(1), *np.meshgrid(gx, gz, indexing="ij"))
ax.set_xlim(ZONE[0]); ax.set_ylim(ZONE[2]); ax.set_aspect("equal"); ax.grid(True, lw=0.3, alpha=0.4)
if fr:
    ax.invert_xaxis()
ax = axC; ax.set_title("3. Вид спереди (по оси x)", fontsize=12)
nb_draw(ax, 2, 1, lambda c: np.ones(len(c), bool))
sil(ax, FLD.min(0).T, *np.meshgrid(gz, gy, indexing="ij"))
ax.set_xlim(ZONE[2]); ax.set_ylim(ZONE[1]); ax.set_aspect("equal"); ax.grid(True, lw=0.3, alpha=0.4); ax.axhline(0, color="k", lw=0.5, ls="-.")
xs = SPEC["x_sec"]
ax = axD; ax.set_title(f"4. Разрез А–А по x {xs:.0f}", fontsize=12)
segs, scol = [], []
for name, P, tri, coll in NB:
    dx = P[:, 0] - xs; s = np.sign(dx[tri]); t = tri[~((s > 0).all(1) | (s < 0).all(1))]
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
            scol.append((0.35, 0.25, 0.1, 0.9) if name.startswith("cylinder_block") else ((0.3, 0.3, 0.35, 0.7) if coll == "blk" else (0.0, 0.0, 0.0, 0.8)))
ax.add_collection(LineCollection(segs, colors=scol, linewidths=0.8, zorder=2))
ix = int(np.argmin(np.abs(gx - xs)))
GYY, GZZ = np.meshgrid(gy, gz, indexing="ij"); sil(ax, FLD[ix], GZZ, GYY)
ax.set_xlim(ZONE[2]); ax.set_ylim(ZONE[1]); ax.set_aspect("equal"); ax.grid(True, lw=0.3, alpha=0.4)

lines = ["ЗАЗОРЫ ДО СОСЕДЕЙ (поле узла, мм)", "отрицательное — пересечение; < 3 — тесно", ""] + \
        [("переносится вместе с узлом (не считается): " + k + f" — {n} дет.", "#b06000") for k, n in MOVED.items()] + \
        [(f"{g:7.1f}  СВОИ: {n}  x{q[0]:5.0f} y{q[1]:4.0f} z{q[2]:5.0f}", "#c00000" if g < 0 else ("#d97706" if g < 3 else "#1e7b34"))
         for g, n, q in SELF] + [""]
cnt = 0
for d, tag, pn, q, coll, exp in rows:
    if d > 60 or cnt >= 50:
        break
    col = "#666" if exp else ("#c00000" if d < 0 else ("#d97706" if d < 3 else "#1e7b34"))
    lines.append((f"{d:7.1f}  {tag[:24]:24s} {pn[:15]:15s} {coll[:6]:6s} x{q[0]:5.0f} y{q[1]:4.0f} z{q[2]:5.0f}" + (f" [{exp}]" if exp else ""), col))
    cnt += 1
yy = 0.995
for ln in lines:
    txt, col = (ln, "k") if isinstance(ln, str) else ln
    axT.text(0.0, yy, txt, fontsize=8.4 if not isinstance(ln, str) else 10, family="monospace", color=col, va="top", transform=axT.transAxes,
             weight="bold" if isinstance(ln, str) and ln else "normal")
    yy -= 0.0165
axT.text(0.0, 0.02, "Синий — узел (поле формы); серый — двигатель; бежевый — блок; чёрный — шасси (рама, баки, палуба).", fontsize=8.5,
         transform=axT.transAxes, va="bottom")
fig.savefig(OUT, dpi=100, facecolor="white")
print("SAVED", OUT, "строк", cnt)
