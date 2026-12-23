"""Испытание движения двигателя: все подвижные детали на полном цикле 720° против всех соседних (просьба заказчика 23.12.2026).

  python3 motion_check.py dump <eng.blend> <parts.pkl>                       — сетки деталей в осях двигателя, звено каждой детали (как в ролике, export_web.node)
  python3 motion_check.py run  <parts.pkl> <data_kin.json> <итог.json> [шаг°] [процессов]   — столкновения по шагам и глубина захода, мм
  python3 motion_check.py show <итог.json …>                                 — сводка по парам
Кинематика — та же, что в tools/hd785_sim/film.html (pose). Детали одного звена между собой не сравниваются."""
import bpy  # noqa: F401
import json
import math
import os
import pickle
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); TOL = 0.05      # упрощение сетки при выгрузке, мм


def dump(src, out):
    argv = sys.argv; sys.argv = ["x", src, "/dev/null"]; sys.path.insert(0, os.path.join(HERE, "..", "..", "hd785_sim")); import export_web as EW; sys.argv = argv
    import meshoptimizer as MO
    bpy.ops.wm.open_mainfile(filepath=src); bpy.context.view_layer.update(); cache = {}; P = []
    for o in bpy.data.objects:
        if o.type != "MESH" or not len(o.data.polygons): continue
        k = o.data.name
        if k not in cache:
            me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
            T = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.astype(np.uint32)
            if n > 200: d = np.empty_like(T); m = MO.simplify(d, T, V, target_index_count=36, target_error=TOL * 1e-3, options=MO.SIMPLIFY_ERROR_ABSOLUTE); T = d[:m]
            u, inv = np.unique(T, return_inverse=True); cache[k] = (V[u].astype(np.float64), inv.reshape(-1, 3).astype(np.int32))
        V, F = cache[k]
        if not len(F): continue
        M = np.array(o.matrix_world); W = V @ M[:3, :3].T + M[:3, 3]; F = F[:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else F
        lab = o.name.split("@")[0].split(".")[0]; c = o.users_collection[0].name; lo, hi = W.min(0), W.max(0)
        P.append((o.name, c, EW.node(lab, c, (lo + hi) / 2, lo, hi), W.astype(np.float32), F))
    pickle.dump(P, open(out, "wb"), protocol=5); mv = [p for p in P if p[2] != "static"]; print("деталей %d, подвижных %d, треугольников %.2f млн" % (len(P), len(mv), sum(len(p[4]) for p in P) / 1e6))


# ---------- кинематика (как в film.html)
def Tr(x, y, z): m = np.eye(4); m[:3, 3] = x, y, z; return m
def Rx(a): m = np.eye(4); c, s = math.cos(a), math.sin(a); m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c; return m
def rotX(y, z, a): return Tr(0, y, z) @ Rx(a) @ Tr(0, -y, -z)


def about(o, ax, a):
    u = np.array(ax, float); u /= np.linalg.norm(u); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); m = np.eye(4); m[:3, :3] = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    return Tr(*o) @ m @ Tr(*[-x for x in o])


EXTRA = {"op_a": (.1675, -.149, None), "op_b": (.2107, -.071, None), "fan": (0, .4877, 182 / 398), "tens": (.2185, .1044, 182 / 154), "alt": (.2815, .660, 48 / 19 * .5 * 180 / 108), "altd": (.389, .2179, 48 / 19 * .5),
         "turbo_R": (.1587, .8054, 3.7), "turbo_L": (-.1396, .79646, 3.7), "feed_R": (.37619, .06535, .4), "feed_L": (-.30855, .02287, .4)}


class Kin:
    def __init__(s, f):
        K = s.K = json.load(open(f)); s.deck = [np.array(m, float).reshape(4, 4) for m in K["deck"]]; s.di = [np.linalg.inv(m) for m in s.deck]; s.cyl = [tuple(c) for c in K["cyl"]]
        s.gear = {n: (*K["gear_axis"][i][:2], K["gear_rate"][i]) for i, n in enumerate(K["gear_names"])}; s.base = {(c, k): {m: (np.linalg.inv(v) if m != "lift" else v) for m, v in s.vt(c, k, 0).items()} for c in range(12) for k in ("in", "ex")}

    def pis(s, c, th): K = s.K; f = K["pin"][c] + th - s.cyl[c][0] * K["alpha"]; return K["R"] * math.cos(f) + math.sqrt(K["L"] ** 2 - (K["R"] * math.sin(f)) ** 2)

    def rod(s, c, th):
        K = s.K; b, p, S = s.cyl[c][0], K["pin"][c] + th, s.pis(c, th); by, bz = math.cos(p) * K["R"], math.sin(p) * K["R"]; return Tr(0, -bz, by) @ Rx(math.atan2(S * math.sin(b * K["alpha"]) - bz, S * math.cos(b * K["alpha"]) - by))

    def vt(s, c, k, th):
        K = s.K; j = 0 if k == "in" else 1; t = K["cam_" + k]; u = ((K["lobe0"][c][j] + th / 2) / (2 * math.pi) % 1) * 720; i = int(u); f = u - i; a, b = np.array(t[i % 720], float), np.array(t[(i + 1) % 720], float); q = a + (b - a) * f
        w = lambda m: s.deck[c] @ m @ s.di[c]; B, T = q[2:5], q[5:8]; d = (T - B) / np.linalg.norm(T - B); v = np.cross([0, 0, 1], d); n = np.linalg.norm(v); R = about((0, 0, 0), v, math.atan2(n, d[2])) if n > 1e-12 else np.eye(4); b0 = K["rod_b0"][j]
        return dict(L=w(about(K["lever_p"], (1, 0, 0), q[0])), K=w(about(K["rock_o"], K["rock_ax"], q[1])), U=w(Tr(*B) @ R @ Tr(*[-x for x in b0])), V=w(Tr(0, 0, -q[8])), lift=q[8])

    def pose(s, deg, spring):
        th = math.radians(deg); M = {"crank": Rx(th)}; K = s.K
        for n, (y, z, r) in s.gear.items(): M[n] = rotX(y, z, r * th)
        for n, (y, z, r) in EXTRA.items(): M[n] = rotX(y, z, (-s.gear["op"][2] if r is None else r) * th)
        for c in range(12):
            b, i = s.cyl[c]; t = ":%d:%d" % (b, i); d = s.pis(c, th) - s.pis(c, 0); M["piston" + t] = Tr(0, -b * math.sin(K["alpha"]) * d, math.cos(K["alpha"]) * d); M["rod" + t] = s.rod(c, th) @ np.linalg.inv(s.rod(c, 0))
            for k in ("in", "ex"):
                q, b0 = s.vt(c, k, th), s.base[c, k]
                for m in "LKUV": M[m + t + ":" + k] = q[m] @ b0[m]
                for n in ("S" + t + ":" + k + ":i", "S" + t + ":" + k + ":o"):
                  if n in spring: a, e = spring[n]; Z = np.eye(4); Z[2, 2] = (e - a + b0["lift"] - q["lift"]) / (e - a); M[n] = s.deck[c] @ Tr(0, 0, a) @ Z @ Tr(0, 0, -a) @ s.di[c]
        return M


def depth(A, B, Ma, Mb, tree):
    """Наибольшая глубина вершин A внутри B, мм, и место в осях двигателя."""
    # центры граней тоже: у призм равной ширины (роторы, шестерни) все вершины лежат на торцах соседа и дают глубину 0 (23.12.2026: роторы входили на 5,8 мм, проверка молчала)
    Q = np.concatenate([A[3], A[3][A[4]].mean(1)]) if len(A[4]) else A[3]; T = np.linalg.inv(Mb) @ Ma; W = Q @ T[:3, :3].T + T[:3, 3]; lo, hi = B[5], B[6]; w = np.nonzero(((W > lo) & (W < hi)).all(1))[0]; best, at = 0.0, None
    for i in w[:: max(1, len(w) // 6000)]:
        p, n, _, d = tree.find_nearest(W[i].tolist())
        if p is not None and d > best:
            u = W[i] - np.array(p)
            if u @ np.array(n) < -0.55 * d: best, at = d, W[i]                    # направление к ближайшей точке идёт навстречу нормали — вершина внутри
    return best * 1e3, None if at is None else (Mb[:3, :3] @ at + Mb[:3, 3])


def run(pk, kj, out, step=5.0, np_=3):
    """Модели строятся один раз, углы делятся между процессами (fork): память общая, иначе по 7 ГБ на процесс."""
    import fcl
    from mathutils.bvhtree import BVHTree
    t0 = time.time(); P = [(*p, p[3].min(0), p[3].max(0)) for p in pickle.load(open(pk, "rb"))]; kin = Kin(kj); spring = {}
    for p in P:
        if p[2].startswith("S:"): _, s, i, k, _w = p[2].split(":"); D = kin.di[kin.cyl.index((int(s), int(i)))]; z = (p[3] @ D[:3, :3].T + D[:3, 3])[:, 2]; a, b = spring.get(p[2], (9, -9)); spring[p[2]] = (min(a, z.min()), max(b, z.max()))
    M0 = kin.pose(0, spring); unk = sorted({p[2] for p in P if p[2] != "static" and p[2] not in M0}); print("без движения в расчёте:", unk)
    mv = [i for i, p in enumerate(P) if p[2] in M0]; st = np.array([i for i, p in enumerate(P) if p[2] not in M0]); angs = np.arange(0, 720, step); I = np.eye(4)
    C = np.array([[[x, y, z, 1.0] for x in (P[i][5][0], P[i][6][0]) for y in (P[i][5][1], P[i][6][1]) for z in (P[i][5][2], P[i][6][2])] for i in mv]); sl, sh = np.array([P[i][5] for i in st]), np.array([P[i][6] for i in st])
    node = np.array([hash(P[i][2]) for i in mv]); cand = {}

    def boxes(M): c = np.einsum("nij,nkj->nki", np.array([M[P[i][2]][:3] for i in mv]), C); return c.min(1), c.max(1)
    for a in angs:                                                # широкая фаза по габаритам: какие пары вообще сближаются
        ml, mh = boxes(kin.pose(a, spring)); L = []
        for q in range(len(mv)):
            L += [(mv[q], int(k)) for k in st[((sl < mh[q]) & (sh > ml[q])).all(1)]] + [(mv[q], mv[k]) for k in np.nonzero(((ml < mh[q]) & (mh > ml[q])).all(1) & (node != node[q]))[0] if k > q]
        cand[float(a)] = L
    use = {i for L in cand.values() for p in L for i in p}; print("пар по габаритам %d, деталей %d, %.0f с" % (len({p for L in cand.values() for p in L}), len(use), time.time() - t0), flush=True)

    def model(V, F): m = fcl.BVHModel(); m.beginModel(len(V), len(F)); m.addSubModel(V.astype(np.float64), F.astype(np.int64)); m.endModel(); return m
    O = {i: fcl.CollisionObject(model(P[i][3], P[i][4]), fcl.Transform()) for i in use if not P[i][2].startswith("S:")}; print("модели %.0f с" % (time.time() - t0), flush=True)

    def scan(A, f):
        hit = {}; req = fcl.CollisionRequest()
        for a in A:
            M = kin.pose(a, spring); pl = set()
            for p in cand[float(a)]:
                for i in p:
                    n = P[i][2]
                    if n in M and i not in pl:
                        pl.add(i); m = M[n]
                        if n.startswith("S:"): O[i] = fcl.CollisionObject(model(P[i][3] @ m[:3, :3].T + m[:3, 3], P[i][4]), fcl.Transform())
                        else: O[i].setTransform(fcl.Transform(m[:3, :3], m[:3, 3]))
                if fcl.collide(O[p[0]], O[p[1]], req, fcl.CollisionResult()): hit.setdefault(p, []).append(float(a))
        pickle.dump(hit, open(f, "wb"))

    def deep(H, f):
        trees, R = {}, []

        def tree(i):
            if i not in trees: trees[i] = BVHTree.FromPolygons(P[i][3].tolist(), P[i][4].tolist())
            return trees[i]
        for (i, j), A in H:
            best = (0.0, None, None)
            for a in A[:: max(1, len(A) // 8)]:
                M = kin.pose(a, spring); Mi, Mj = M.get(P[i][2], I), M.get(P[j][2], I)
                for x, y, mx, my in ((i, j, Mi, Mj), (j, i, Mj, Mi)):
                    d, at = depth(P[x], P[y], mx, my, tree(y))
                    if d > best[0]: best = (d, a, [round(float(v) * 1e3, 1) for v in at])
            R.append(dict(a=P[i][0], b=P[j][0], na=P[i][2], nb=P[j][2], ca=P[i][1], cb=P[j][1], n=len(A), of=len(angs), d=round(best[0], 3), at=best[2], deg=best[1]))
        pickle.dump(R, open(f, "wb"))

    def par(fn, parts):
        ids = []; fs = [out + ".part%d" % k for k in range(len(parts))]
        for w, f in zip(parts, fs):
            pid = os.fork()
            if pid == 0:
                try: fn(w, f); os._exit(0)
                except BaseException as e: print("ОШИБКА", repr(e), flush=True); os._exit(1)
            ids.append(pid)
        bad = [os.waitpid(p, 0)[1] for p in ids]; assert not any(bad), bad; r = [pickle.load(open(f, "rb")) for f in fs]
        for f in fs: os.remove(f)
        return r
    hit = {}
    for h in par(scan, [angs[k::np_] for k in range(np_)]):
        for k, v in h.items(): hit.setdefault(k, []).extend(v)
    hit = sorted((k, sorted(v)) for k, v in hit.items()); print("прокрутка %.0f с, пар с касанием %d" % (time.time() - t0, len(hit)), flush=True); O.clear()
    R = sum(par(deep, [hit[k::np_] for k in range(np_)]), []); json.dump(R, open(out, "w"), ensure_ascii=False); print("итого %.0f с" % (time.time() - t0))


def show(fs, dmin=0.1):
    D = {}
    for f in fs:
        for r in json.load(open(f)):
            k = (re.sub(r"[@.].*", "", r["a"]), re.sub(r"[:].*", "", r["na"]), re.sub(r"[@.].*", "", r["b"]), re.sub(r"[:].*", "", r["nb"])); q = D.setdefault(k, dict(d=0, p=set(), n=0, of=0)); q["p"].add((r["a"], r["b"])); q["n"] += r["n"]; q["of"] += r["of"]
            if r["d"] > q["d"]: q.update(d=r["d"], at=r["at"], deg=r["deg"])
    L = sorted(D.items(), key=lambda x: -x[1]["d"]); print("видов пар %d, из них глубже %.1f мм: %d" % (len(L), dmin, sum(q["d"] > dmin for _, q in L)))
    for k, q in L:
        if q["d"] > dmin: print("%6.2f мм  %s[%s] × %s[%s]  пар %d, углов %d/%d, угол %s, место %s" % (q["d"], *k, len(q["p"]), q["n"], q["of"], q["deg"], q["at"]))


if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2:]
    if c == "dump": dump(*a)
    elif c == "run": run(*a[:3], float(a[3]) if len(a) > 3 else 5.0, int(a[4]) if len(a) > 4 else 3)
    else: show(a)
