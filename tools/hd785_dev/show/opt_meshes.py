"""Оптимизация 2 (решение заказчика 21.12.2026, CLAUDE.md «Ускорение работы и оптимизация модели»): перегруженные сетки
(равномерная сетка поля расстояний на плоских местах) перестраиваются с меньшим числом граней — в ПОЛНОЙ модели тоже, только
с числовой проверкой формы.

  OPT_N=15 [MIN_FACES=100000] [OPT_MM=0.05] python3 opt_meshes.py <show.blend>      (файл перезаписывается; копию — заранее)

Для каждой сетки ≥ MIN_FACES граней (без метки opt_done), по убыванию размера, берётся N штук за запуск (память не копится:
20.12.2026 проход в make_operational упал по памяти на 13-й детали):
  - Decimate (collapse) с долей 0,03 … 0,5 — берётся наименьшая доля, которая проходит проверку;
  - проверка формы в обе стороны: вершины исходной сетки (до 200 тыс.) → новая поверхность и вершины новой (до 100 тыс.) →
    исходная поверхность; наибольшее расстояние ≤ OPT_MM мм;
  - проверка сетки: открытых (граничных) и неразветвлённых (non-manifold) рёбер не больше, чем было;
  - не прошла ни одна доля — сетка остаётся как есть (метка opt_done = 0, в журнале «оставлена»).
Сетку делят все детали, которые ею пользуются (общие сетки, оптимизация 1): у деталей не меняются имя, номер, свойства, матрица.
Журнал: OPTM <сетка> <граней было → стало> <доля> <отклонение, мм>."""
import os
import sys
import time

import bpy
import bmesh  # после bpy: модуль bmesh доступен только при загруженном bpy
import numpy as np
from mathutils.bvhtree import BVHTree

src = [a for a in sys.argv if a.endswith(".blend")][-1]
NPASS = int(os.environ.get("OPT_N", "1000"))
MIN = int(os.environ.get("MIN_FACES", "100000"))
TOL = float(os.environ.get("OPT_MM", "0.05"))
RATIOS = (0.03, 0.05, 0.08, 0.12, 0.18, 0.25, 0.35, 0.5)
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=src)
for _o in bpy.data.objects:                              # порции opt_split: детали без сцены — для пересчёта Decimate их надо связать
    if _o.type == "MESH" and not _o.users_collection:
        bpy.context.scene.collection.objects.link(_o)
dg = bpy.context.evaluated_depsgraph_get()
rng = np.random.default_rng(1)


def pts(me):
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def tree(P, me):
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", tri)
    return BVHTree.FromPolygons(P.tolist(), tri.reshape(-1, 3).tolist())


def max_dist(P, T):
    d = 0.0
    for p in P.tolist():
        h = T.find_nearest(p)
        if h[0] is not None and h[3] > d:
            d = h[3]
    return d * 1000.0


def bad_edges(me):
    """Открытые (1 грань) и неразветвлённые (> 2 граней) рёбра — подсчётом граней на ребро (без bmesh: на 4 млн граней
    bmesh занимал гигабайты, 21.12.2026)."""
    le = np.empty(len(me.loops), np.int64); me.loops.foreach_get("edge_index", le)
    c = np.bincount(le, minlength=len(me.edges))
    return int(np.sum(c == 1)), int(np.sum(c > 2))


def folds(me, cos=-0.5):
    """Число складок: рёбер с двумя гранями, нормали которых расходятся больше чем на 120° (скалярное < −0,5). Decimate на
    сетках поля расстояний складывает мелкие треугольники гармошкой — тёмные крапины на трубе 6219-61-7410 (21.12.2026) даже
    при отклонении 0,036 мм. Новая сетка принимается, только если складок не больше, чем в исходной."""
    n = len(me.polygons)
    nor = np.empty(n * 3, np.float32); me.polygons.foreach_get("normal", nor); nor = nor.reshape(-1, 3)
    le = np.empty(len(me.loops), np.int32); me.loops.foreach_get("edge_index", le)
    lt = np.empty(n, np.int32); me.polygons.foreach_get("loop_total", lt)
    pf = np.repeat(np.arange(n, dtype=np.int32), lt)
    order = np.argsort(le, kind="stable"); e = le[order]; f = pf[order]
    c = np.bincount(le, minlength=len(me.edges))
    idx = np.nonzero(e[:-1] == e[1:])[0]
    idx = idx[c[e[idx]] == 2]
    d = (nor[f[idx]] * nor[f[idx + 1]]).sum(1)
    return int(np.sum(d < cos))


def flips(me1, T0):
    """Число граней новой сетки, нормаль которых смотрит против исходной поверхности в центре грани (скалярное < −0,2).
    Такие складки дают тёмные крапины (труба 6219-61-7410 на пробе 21.12.2026)."""
    n = len(me1.polygons)
    cen = np.empty(n * 3); me1.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3)
    nor = np.empty(n * 3); me1.polygons.foreach_get("normal", nor); nor = nor.reshape(-1, 3)
    bad = 0
    for c, nv in zip(cen.tolist(), nor.tolist()):
        h = T0.find_nearest(c)
        if h[1] is not None and h[1][0] * nv[0] + h[1][1] * nv[1] + h[1][2] * nv[2] < -0.2:
            bad += 1
    return bad


def transfer_normals(me0, me1, T, P0):
    """Затенение новой сетки — как у исходной (указание заказчика 21.12.2026: «ухудшение должно быть незаметно»): нормаль
    каждого угла новой грани берётся с исходной плотной поверхности — в точке, сдвинутой на 15 % от угла к центру грани (по
    свою сторону острой кромки), интерполяцией нормалей углов исходного треугольника (гладкость и острые кромки исходной
    сетки учитываются). Возвращает наибольший угол между нормалями соседних углов новой сетки в одной вершине (для журнала)."""
    me0.calc_loop_triangles()
    nlt = len(me0.loop_triangles)
    tl = np.empty(nlt * 3, np.int64); me0.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tv = np.empty(nlt * 3, np.int64); me0.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    cn = np.empty(len(me0.loops) * 3, np.float32); me0.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3)
    # T — дерево исходной сетки из tree(): номера его треугольников = номера loop_triangles (тот же порядок)
    P1 = pts(me1)
    lv = np.empty(len(me1.loops), np.int64); me1.loops.foreach_get("vertex_index", lv)
    lt = np.empty(len(me1.polygons), np.int64); me1.polygons.foreach_get("loop_total", lt)
    cen = np.empty(len(me1.polygons) * 3); me1.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3)
    Q = P1[lv] + 0.15 * (cen[np.repeat(np.arange(len(lt)), lt)] - P1[lv])
    loc = np.empty((len(Q), 3)); idx = np.empty(len(Q), np.int64)
    for i, q in enumerate(Q.tolist()):
        h = T.find_nearest(q)
        loc[i] = h[0]; idx[i] = h[2]
    A, B, C = P0[tv[idx, 0]], P0[tv[idx, 1]], P0[tv[idx, 2]]
    v0, v1, v2 = B - A, C - A, loc - A
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01; den[den == 0] = 1.0
    bv = (d11 * d20 - d01 * d21) / den; bw = (d00 * d21 - d01 * d20) / den
    W = np.clip(np.stack([1 - bv - bw, bv, bw], 1), 0, 1); W /= W.sum(1, keepdims=True) + 1e-12
    N = (cn[tl[idx]] * W[:, :, None]).sum(1)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    me1.polygons.foreach_set("use_smooth", np.ones(len(me1.polygons), bool))
    me1.normals_split_custom_set(N.tolist())
    return N


users = {}
for o in bpy.data.objects:
    if o.type == "MESH" and o.data is not None:
        users.setdefault(o.data.name, []).append(o)
todo = sorted((me for me in bpy.data.meshes if me.name in users and len(me.polygons) >= MIN and "opt_done" not in me),
              key=lambda m: -len(m.polygons))
f_all = sum(len(me.polygons) for me in bpy.data.meshes if me.name in users)
BUDGET = float(os.environ.get("BUDGET", "5e6"))          # граней за запуск (память: 21.12.2026 OOM на сетке 4 млн с проверками)
take, acc = [], 0
for me_ in todo:
    if take and (acc + len(me_.polygons) > BUDGET or len(take) >= NPASS):
        break
    take.append(me_); acc += len(me_.polygons)
NPASS = len(take)
print("OPTM сеток ≥ %d граней без отметки: %d (в этом запуске %d, %.1f млн граней); граней в сцене %.1f млн"
      % (MIN, len(todo), NPASS, acc / 1e6, f_all / 1e6), flush=True)
done = kept = 0
for me in todo[:NPASS]:
    us = users[me.name]; o = us[0]
    n0 = len(me.polygons)
    if o.modifiers:                                       # у детали свои модификаторы — сетку не трогать (форма не только из сетки)
        me["opt_done"] = 0; kept += 1
        print("OPTM %-58s %8d — оставлена (у детали модификаторы)" % (o.name[:58], n0), flush=True)
        continue
    P0 = pts(me); T0 = tree(P0, me)
    S0 = P0[rng.choice(len(P0), min(200000, len(P0)), replace=False)]
    b0 = bad_edges(me); k0 = folds(me)
    best = None

    def try_ratio(r):
        md = o.modifiers.new("opt", "DECIMATE"); md.decimate_type = "COLLAPSE"; md.ratio = r; md.use_collapse_triangulate = False
        dg.update()
        new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.remove(md)
        P1 = pts(new)
        if len(P1) < 4:
            bpy.data.meshes.remove(new); return None
        d1 = max_dist(S0, tree(P1, new))
        d2 = max_dist(P1[rng.choice(len(P1), min(100000, len(P1)), replace=False)], T0) if d1 <= TOL else 1e9
        b1 = bad_edges(new) if max(d1, d2) <= TOL else None
        # Проверка «перевёрнутых» граней по ближайшему исходному треугольнику отключена: у сеток поля расстояний есть свои
        # микроскладки (крапины на исходной трубе 6219-61-7420), проба 21.12.2026 дала ложные 18 % на всех долях. Затенение
        # задаёт перенос нормалей (transfer_normals), результат сверяется кадрами «до / после» (qa: opt/look.py).
        k1 = folds(new) if b1 is not None else -1
        print("  доля %.2f: граней %d, отклонение %.4f / %.4f мм, рёбра %s, складок %d (в исходной %d) (%.0f с)"
              % (r, len(new.polygons), d1, d2 if d2 < 1e8 else -1, b1, k1, k0, time.time() - t0), flush=True)
        if k1 > k0 or k1 > 0.001 * len(new.polygons):     # складок не больше, чем было, и не больше 0,1 % граней
            b1 = None
        if b1 is not None and b1[0] <= b0[0] and b1[1] <= b0[1]:
            return (new, r, max(d1, d2), b1)
        bpy.data.meshes.remove(new)
        return None

    lo_i, hi_i = 0, len(RATIOS) - 1                      # деление пополам: доля растёт — проверка проходит (меньше Decimate)
    while lo_i <= hi_i:
        mid = (lo_i + hi_i) // 2
        res_ = try_ratio(RATIOS[mid])
        if res_ is not None:
            if best is not None:
                bpy.data.meshes.remove(best[0])
            best = res_; hi_i = mid - 1
        else:
            lo_i = mid + 1
    if best is None:
        me["opt_done"] = 0; kept += 1
        print("OPTM %-58s %8d — оставлена (отклонение > %.2f мм, новые открытые рёбра или складки)%s" % (o.name[:58], n0, TOL,
              "; СМЯТАЯ ИСХОДНАЯ СЕТКА: складок %d (%.1f %%) — перестроить модулем" % (k0, 100.0 * k0 / n0) if k0 > 0.001 * n0 else ""), flush=True)
        continue
    new, r, d, b1 = best
    transfer_normals(me, new, T0, P0)
    print("  нормали перенесены (%.0f с)" % (time.time() - t0), flush=True)
    new.name = me.name + "_o"
    for k in me.keys():                                    # свойства сетки (если есть) переносятся
        new[k] = me[k]
    new["opt_done"] = 1; new["opt_dev_mm"] = round(d, 4); new["opt_faces_src"] = n0; new["opt_src"] = me.name
    for u in us:
        u.data = new
    bpy.data.meshes.remove(me)
    done += 1
    print("OPTM %-58s %8d → %8d граней (доля %.2f), отклонение %.4f мм, деталей на сетке %d, рёбра откр./неразв. %d/%d"
          % (o.name[:58], n0, len(new.polygons), r, d, len(us), b1[0], b1[1]), flush=True)
f_new = sum(len(m.polygons) for m in bpy.data.meshes if m.users)
left = len(todo) - min(NPASS, len(todo))
print("OPTM запуск: перестроено %d, оставлено %d, осталось без отметки %d; граней в сцене %.1f → %.1f млн (%.0f с)"
      % (done, kept, left, f_all / 1e6, f_new / 1e6, time.time() - t0), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=src)
print("SAVED", src, "LEFT", left, flush=True)
