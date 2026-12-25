"""Проверка обстановки помещения: пересечения предметов, висящие предметы, проходы, ход дверных створок.
python3 rm_check.py <расчёт geo.pkl> <двери .glb> [радиус прохода, м]"""
import sys, os, pickle, math, json, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, rlib, rm_canteen as C
from mathutils.bvhtree import BVHTree; from mathutils import Vector
G = pickle.load(open(sys.argv[1], "rb")); R = G["R"]; it = R.items; FL = C.FL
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
        if dep > 0.006: bad.append((round(dep * 1000), it[i]["name"], it[j]["name"], [round(float(v), 2) for v in at]))
bad.sort(reverse=True, key=lambda q: q[0]); print("ПЕРЕСЕЧЕНИЯ глубже 6 мм:", len(bad), "из", len(it), "предметов"); [print("  ", *b) for b in bad[:60]]
# 2. висит: у каждого предмета-мебели есть опора (касание ближе 4 мм: пол, стена, потолок, другой предмет)
hang = []
for i, c in enumerate(it):
    if c["kind"] in ("arch",): continue
    P = c["P"]; k = np.random.RandomState(0).permutation(len(P)); m = 9
    low = P[P[:, 1] < lo[i][1] + 0.01]
    if lo[i][1] < FL + 0.004: continue
    for j in range(len(it)):
        if j == i or (lo[i] > hi[j] + 0.006).any() or (lo[j] > hi[i] + 0.006).any(): continue
        for q in list(low[:: max(1, len(low) // 60)]) + list(P[k[:200]]):
            r = T[j].find_nearest(Vector(q), 0.05)
            if r[0] is not None and r[3] < m: m = r[3]
        if T[i].overlap(T[j]): m = 0
        if m < 0.004: break
    if m > 0.0055: hang.append((c["name"], c["kind"], "низ %.3f" % lo[i][1], "до опоры %s мм" % (round(m * 1000) if m < 9 else ">50")))
print("БЕЗ ОПОРЫ:", len(hang)); [print("  ", *h) for h in hang[:40]]
# 3. проходы: сетка 5 см на высоте 0,1–1,9 м; куда доходит человек шириной W из входа
W = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6; st = 0.05; x0, z0 = C.X0 - 0.2, -8.0; nx, nz = int((C.K1 + 0.4 - x0) / st) + 1, int((6.1 - z0) / st) + 1; occ = np.zeros((nz, nx), 'u1'); import cv2
door_leaf = lambda n: False
for i, c in enumerate(it):
    if c["name"].startswith(("пол", "ковр", "мат", "потолок")): pass
    P = c["P"]; F = c["F"]; y = P[F][:, :, 1]; k = (y.min(1) < 1.95) & (y.max(1) > FL + 0.06)
    if k.any():
        t = P[F[k]][:, :, (0, 2)]; q = np.round((t - (x0, z0)) / st * 16).astype('i4'); [cv2.fillConvexPoly(occ, a, 1, shift=4) for a in q]
# стены
for a, b, c0, d in ((C.X1, C.K0, -5.9, 5.9),): 
    occ[int((c0 - z0) / st):int((d - z0) / st), int((a - x0) / st):int((b - x0) / st) + 1] = 1
u0, u1 = C.KDOOR[0] + 0.07, C.KDOOR[1] - 0.07; occ[int((u0 - z0) / st) + 1:int((u1 - z0) / st), int((C.X1 - x0) / st) - 1:int((C.K0 - x0) / st) + 2] = 0
dt = cv2.distanceTransform(1 - occ, cv2.DIST_L2, 5) * st; np.save(os.path.dirname(sys.argv[1]) + "/dist.npy", dt)
def reach(w): _, l = cv2.connectedComponents((dt >= w / 2).astype('u1')); return l
pts = dict(вход=(0, -5.2), поднос=(0.5, -3.6), касса=(0.5, 2.25), приём=(1.2, 3.4), кухня=(3.2, 1.6), плиты=(5.1, -1.6), столы_кухни=(4.6, -4.9), чёрный_ход=(6.0, 5.2), раздатчик=(2.45, -1.0)); [pts.__setitem__("стол%d" % n, (tx + 0.82, tz)) for n, (tx, tz) in enumerate(C.TABLES)]
for w in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2):
    l = reach(w); g = lambda p: max(set(l[max(0, int((p[1] - z0) / st) - 6):int((p[1] - z0) / st) + 7, max(0, int((p[0] - x0) / st) - 6):int((p[0] - x0) / st) + 7].ravel()) - {0}, default=0); a = g(pts["вход"]); no = [k for k, p in pts.items() if g(p) != a or a == 0]; print("проход %.1f м:" % w, "везде" if not no else "не доходит: " + ", ".join(no))
print("наименьшее расстояние до мебели на пути: ", {k: round(float(2 * dt[int((p[1] - z0) / st), int((p[0] - x0) / st)]), 2) for k, p in pts.items()})
# 4. двери: ход створки 0…95° в обе стороны
d = open(sys.argv[2], "rb").read(); jl = struct.unpack("<I", d[12:16])[0]; js = json.loads(d[20:20 + jl]); bn = d[28 + jl:]
def acc(i): a = js["accessors"][i]; v = js["bufferViews"][a["bufferView"]]; n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; t = {5123: 'u2', 5125: 'u4', 5126: 'f4', 5121: 'u1'}[a["componentType"]]; return np.frombuffer(bn, t, a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
print("ДВЕРИ")
for n in js["nodes"]:
    if "mesh" not in n: continue
    o = np.array(n.get("translation", (0, 0, 0))); P, F, k = [], [], 0
    for pr in js["meshes"][n["mesh"]]["primitives"]: p = acc(pr["attributes"]["POSITION"]).astype(float); P.append(p); F.append(acc(pr["indices"]).reshape(-1, 3).astype(int) + k); k += len(p)
    P = np.concatenate(P); F = np.concatenate(F); w = np.abs(P[:, (0, 2)]).max(); out = []
    for sg in (1, -1):
        hit = {}
        for a in range(0, 96, 5):
            c, s = math.cos(math.radians(a * sg)), math.sin(math.radians(a * sg)); Q = np.stack([P[:, 0] * c + P[:, 2] * s, P[:, 1], -P[:, 0] * s + P[:, 2] * c], 1) + o; t = BVHTree.FromPolygons([tuple(p) for p in Q], [tuple(map(int, f)) for f in F]); l, h = Q.min(0), Q.max(0)
            for i, cc in enumerate(it):
                if (lo[i] > h).any() or (l > hi[i]).any(): continue
                if T[i].overlap(t): hit.setdefault(cc["name"], a)
        out.append(hit)
    print("  %s петля (%.2f, %.2f, %.2f) ширина %.2f низ над полом %.0f мм | внутрь+ %s | − %s" % (n["name"], *o, w, (o[1] + P[:, 1].min() - FL) * 1000, out[0] or "свободно", out[1] or "свободно"))
