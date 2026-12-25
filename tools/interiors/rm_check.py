"""Проверка обстановки помещения: пересечения предметов, висящие предметы, проходы, ход дверных створок.
python3 rm_check.py <модуль, напр. rm_dispatch> <расчёт geo.pkl> <двери .glb>
Модуль задаёт LEVELS = [(название, пол, (x0, x1, z0, z1), {точка: (x, z)}, [(предмет, x0, x1, z0, z1) — подвижное, которое ставит игра])]; первая точка — вход."""
import sys, os, pickle, math, json, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, cv2, importlib, numpy as np, rlib; C = importlib.import_module(sys.argv[1])
from mathutils.bvhtree import BVHTree; from mathutils import Vector
G = pickle.load(open(sys.argv[2], "rb")); R = G["R"]; it = R.items; FLS = [l[1] for l in C.LEVELS]; floor = lambda y: max([f for f in FLS if f < y + 0.3] or [FLS[0]])
T = [BVHTree.FromPolygons([tuple(p) for p in c["P"]], [tuple(map(int, f)) for f in c["F"]]) for c in it]; lo = np.array([c["P"].min(0) for c in it]); hi = np.array([c["P"].max(0) for c in it])
# 1. пересечения: глубина проникновения вершин предмета внутрь замкнутых тел другого > 6 мм
DR = [Vector(q).normalized() for q in ((0.0123, 0.9871, 0.0211), (0.731, 0.113, 0.417), (-0.389, 0.217, 0.811), (0.153, -0.921, -0.377), (-0.613, -0.141, -0.557))]
def inside(t, p):
    """Точка внутри тела: по большинству из пяти лучей (модели сканов местами незамкнуты)."""
    v = 0
    for d in DR:
        n = 0; o = Vector(p)
        for _ in range(60):
            h = t.ray_cast(o, d)
            if h[0] is None: break
            n += 1; o = h[0] + d * 1e-4
        v += n % 2
    return v >= 4
bad = []
for i in range(len(it)):
    for j in range(i + 1, len(it)):
        if (lo[i] > hi[j] - 0.004).any() or (lo[j] > hi[i] - 0.004).any(): continue
        ov = T[i].overlap(T[j])
        if not ov: continue
        dep = 0; at = None
        for a, b in ((i, j), (j, i)):
            P = it[a]["P"]; k = np.where(np.all(P > lo[b] + 0.004, 1) & np.all(P < hi[b] - 0.004, 1))[0]
            for q in k[:: max(1, len(k) // 400)]:
                if inside(T[b], P[q]):
                    d = T[b].find_nearest(Vector(P[q]))[3]
                    if d > dep: dep, at = d, P[q]
        na, nb = it[i]["name"], it[j]["name"]; pw = [q.startswith(("вилка:", "шнур:")) for q in (na, nb)]; dk = [q.startswith("стол рабочий") for q in (na, nb)]
        if (pw[0] and dk[1] or pw[1] and dk[0]) and dep < 0.0135: continue                                              # шнур проходит столешницу через кабельный ввод
        if (pw[0] or pw[1]) and dep < 0.0105: continue                                                                    # шнур прижат ножкой или корпусом: Ø 7 мм
        if na.startswith("кондиционер") and nb == "кабель-канал: " + na: continue                                       # короб трассы заходит за внутренний блок
        if dep > 0.006: bad.append((round(dep * 1000), it[i]["name"], it[j]["name"], [round(float(v), 2) for v in at]))
bad.sort(reverse=True, key=lambda q: q[0]); print("ПЕРЕСЕЧЕНИЯ глубже 6 мм:", len(bad), "из", len(it), "предметов"); [print("  ", *b) for b in bad[:60]]
# 2. висит: у каждого предмета-мебели есть опора (касание ближе 4 мм: пол, стена, потолок, другой предмет)
hang = []; SUP = R.items + (C.blockers().items if hasattr(C, 'blockers') else [])      # опорой служат и стойки остекления
for c in SUP[len(it):]: T.append(BVHTree.FromPolygons([tuple(p) for p in c["P"]], [tuple(map(int, f)) for f in c["F"]])); lo = np.vstack([lo, c["P"].min(0)]); hi = np.vstack([hi, c["P"].max(0)])
for i, c in enumerate(it):
    if c["kind"] in ("arch",): continue
    P = c["P"]; k = np.random.RandomState(0).permutation(len(P)); m = 9
    low = P[P[:, 1] < lo[i][1] + 0.01]
    if abs(lo[i][1] - floor(lo[i][1])) < 0.004: continue
    for j in range(len(SUP)):
        if j == i or (lo[i] > hi[j] + 0.006).any() or (lo[j] > hi[i] + 0.006).any(): continue
        for q in list(low[:: max(1, len(low) // 60)]) + list(P[k[:200]]):
            r = T[j].find_nearest(Vector(q), 0.05)
            if r[0] is not None and r[3] < m: m = r[3]
        if T[i].overlap(T[j]): m = 0
        if m < 0.004: break
    if m > 0.0055: hang.append((c["name"], c["kind"], "низ %.3f" % lo[i][1], "до опоры %s мм" % (round(m * 1000) if m < 9 else ">50")))
print("БЕЗ ОПОРЫ:", len(hang)); [print("  ", *h) for h in hang[:40]]
# 3. проходы: сетка 5 см на высоте 0,06–1,95 м; куда доходит человек шириной w от входа
st = 0.05
for nm, FL, (bx0, bx1, bz0, bz1), pts, dyn in C.LEVELS:
    x0, z0 = bx0 - 0.3, bz0 - 0.3; nx, nz = int((bx1 - bx0 + 0.6) / st) + 1, int((bz1 - bz0 + 0.6) / st) + 1; occ = np.zeros((nz, nx), 'u1'); print("ПРОХОДЫ:", nm)
    for i, c in enumerate(it):
        P = c["P"]; F = c["F"]; y = P[F][:, :, 1]; k = (y.min(1) < FL + 1.95) & (y.max(1) > FL + 0.06) & (y.min(1) > FL - 0.05 if c["kind"] != "arch" else True)
        if k.any(): t = P[F[k]][:, :, (0, 2)]; q = np.round((t - (x0, z0)) / st * 16).astype('i4'); [cv2.fillConvexPoly(occ, u, 1, shift=4) for u in q]
    for (_, a, b, c, d) in dyn: occ[int((c - z0) / st):int((d - z0) / st) + 1, int((a - x0) / st):int((b - x0) / st) + 1] = 1
    dt = cv2.distanceTransform(1 - occ, cv2.DIST_L2, 5) * st; np.save(os.path.dirname(sys.argv[2]) + "/dist_%d.npy" % round(FL * 100), dt)
    cell = lambda p: (int((p[1] - z0) / st), int((p[0] - x0) / st))
    def g(l, p, r=3): j, i = cell(p); return max(set(l[max(0, j - r):j + r + 1, max(0, i - r):i + r + 1].ravel()) - {0}, default=0)
    first = next(iter(pts.values()))
    for w in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        l = cv2.connectedComponents((dt >= w / 2).astype('u1'))[1]; a = g(l, first); no = [k for k, p in pts.items() if a == 0 or g(l, p) != a]; print("  проход %.1f м:" % w, "везде" if not no else "не доходит: " + ", ".join(no))
    # самое узкое место на лучшем пути до каждой точки
    best = {k: max((w / 100 for w in range(20, 200, 2) if (lambda l: g(l, first) and g(l, p) == g(l, first))(cv2.connectedComponents((dt >= w / 200).astype('u1'))[1])), default=0) for k, p in pts.items()}; print("  самое узкое место пути, м:", best)
    def neck(p):                      # где именно самое узкое место: путь с наибольшим наименьшим просветом
        import heapq; s0, t0 = cell(first), cell(p); near = lambda c: max(((dt[j, i], j, i) for j in range(max(c[0] - 3, 0), min(c[0] + 4, nz)) for i in range(max(c[1] - 3, 0), min(c[1] + 4, nx))))[1:]
        s0, t0 = near(s0), near(t0); b = np.full((nz, nx), -1.0); b[s0] = dt[s0]; q = [(-dt[s0], s0)]; pr = {}
        while q:
            v, c = heapq.heappop(q); v = -v
            if c == t0: break
            if v < b[c]: continue
            for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                e = (c[0] + dj, c[1] + di)
                if 0 <= e[0] < nz and 0 <= e[1] < nx and min(v, dt[e]) > b[e]: b[e] = min(v, dt[e]); pr[e] = c; heapq.heappush(q, (-b[e], e))
        c = t0; m = (9, None)
        while c in pr: m = min(m, (float(dt[c]), c)); c = pr[c]
        if m[1] is None: return "?"
        x, z = m[1][1] * st + x0, m[1][0] * st + z0; r = m[0] + 0.08; own = [cc["name"] for i, cc in enumerate(it) if lo[i][0] < x + r and hi[i][0] > x - r and lo[i][2] < z + r and hi[i][2] > z - r and lo[i][1] < FL + 1.95 and hi[i][1] > FL + 0.06]; return "(%.2f, %.2f): %s" % (x, z, ", ".join(sorted(set(own))[:6]))
    for k, v in best.items():
        if v < 0.9: print("    узко %.2f м → %s, место" % (v, k), neck(pts[k]))
# 4. двери: ход створки 0…95° в обе стороны
d = open(sys.argv[3], "rb").read(); jl = struct.unpack("<I", d[12:16])[0]; js = json.loads(d[20:20 + jl]); bn = d[28 + jl:]
def acc(i): a = js["accessors"][i]; v = js["bufferViews"][a["bufferView"]]; n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; t = {5123: 'u2', 5125: 'u4', 5126: 'f4', 5121: 'u1'}[a["componentType"]]; return np.frombuffer(bn, t, a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
print("ДВЕРИ")
for n in js["nodes"]:
    if "mesh" not in n: continue
    o = np.array(n.get("translation", (0, 0, 0))); P, F, k = [], [], 0; qy = n.get("rotation", (0, 0, 0, 1)); an_ = 2 * math.atan2(qy[1], qy[3])
    for pr in js["meshes"][n["mesh"]]["primitives"]: p = acc(pr["attributes"]["POSITION"]).astype(float); P.append(p); F.append(acc(pr["indices"]).reshape(-1, 3).astype(int) + k); k += len(p)
    P = np.concatenate(P); F = np.concatenate(F); P = np.stack([P[:, 0] * math.cos(an_) + P[:, 2] * math.sin(an_), P[:, 1], -P[:, 0] * math.sin(an_) + P[:, 2] * math.cos(an_)], 1); w = np.abs(P[:, (0, 2)]).max(); out = []
    for sg in (1, -1):
        hit = {}
        for a in range(0, 96, 5):
            c, s = math.cos(math.radians(a * sg)), math.sin(math.radians(a * sg)); Q = np.stack([P[:, 0] * c + P[:, 2] * s, P[:, 1], -P[:, 0] * s + P[:, 2] * c], 1) + o; t = BVHTree.FromPolygons([tuple(p) for p in Q], [tuple(map(int, f)) for f in F]); l, h = Q.min(0), Q.max(0)
            for i, cc in enumerate(it):
                if (lo[i] > h).any() or (l > hi[i]).any(): continue
                if T[i].overlap(t): hit.setdefault(cc["name"], a)
        out.append(hit)
    print("  %s петля (%.2f, %.2f, %.2f) ширина %.2f низ над полом %.0f мм | внутрь+ %s | − %s" % (n["name"], *o, w, (o[1] + P[:, 1].min() - floor(o[1] + P[:, 1].min())) * 1000, out[0] or "свободно", out[1] or "свободно"))
