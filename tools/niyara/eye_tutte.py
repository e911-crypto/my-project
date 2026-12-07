"""Кожа век без складок в кадре: раскладка Татта. Край отверстия (кольцо 0) — на контуре заказчика (как после eye_rebuild), кольцо RZ и
дальше — на месте; вершины колец 1..RZ−1 в плоскости кадра — выпуклая комбинация соседей (веса 1/длина ребра по исходной сетке ORIG),
это не даёт вывернутых треугольников. Глубина: ring ≤ RM — как была (кромка века на глазу), остальным — глубина исходной поверхности кожи
(ORIG) в новой точке кадра (луч на кожу лицом), где луча нет — сглаживание глубины от соседей. Печать: вывернутые треугольники, сдвиги.
python eye_tutte.py -- in.blend orig.blend out.blend"""
import bpy, bmesh, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from matplotlib.path import Path
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[1], load_ui=False); CO = np.array([v.co[:] for v in bpy.data.objects["body_hunter"].data.vertices])
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); N = len(C); C0 = C.copy(); assert len(CO) == N
Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
def depth(P): return (P - Xc) @ fwd
def unproj(uv, t): return Xc + ((uv[:, 0:1] - PW / 2) / s) * rgt + ((uv[:, 1:2] - PH / 2) / s) * dn + t[:, None] * fwd
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
eyev = np.zeros(N, bool); Fs = []; Fm = []
for f in bm.faces:
    Fs.append([v.index for v in f.verts]); Fm.append(f.material_index)
    if f.material_index in eyem:
        for v in f.verts: eyev[v.index] = True
adj = [[] for _ in range(N)]
for e in me.edges: i, j = e.vertices; adj[i].append(j); adj[j].append(i)
RZ = int(E("RZ", 9)); RM = int(E("RM", 2))
# поверхность кожи исходной сетки (для глубины)
skinF = [f for f, m in zip(Fs, Fm) if m not in eyem]; bvh0 = BVHTree.FromPolygons(CO.tolist(), skinF)
allfree = []; P2 = proj(C)
for sg in (-1, 1):
    seed = [e for e in bm.edges if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) and all(abs(v.co.x) > 0.008 and 1.66 < v.co.z < 1.76 and v.co.y < 0.0 and sg * v.co.x > 0 for v in e.verts)]
    st = seed[0].verts[0]; lp = [st]; pv = None; cu = st
    while True:
        nx = [e.other_vert(cu) for e in cu.link_edges if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) and e.other_vert(cu) is not pv]
        if nx[0] is st: break
        pv, cu = cu, nx[0]; lp.append(cu)
    rg = {v.index: 0 for v in lp}; front = set(rg)
    for k in range(1, RZ + 1):
        nf = set()
        for i in front:
            for j in adj[i]:
                if j not in rg and not eyev[j]: rg[j] = k; nf.add(j)
        front = nf
    free = sorted(i for i, k in rg.items() if 1 <= k < RZ); fi = {i: n for n, i in enumerate(free)}
    L = lil_matrix((len(free), len(free))); b = np.zeros((len(free), 2))
    for i in free:
        r = fi[i]; ws = 0
        for j in adj[i]:
            if eyev[j]: continue
            w = 1.0 / max(np.linalg.norm(CO[i] - CO[j]), 1e-5) if E("INVLEN", 1) else 1.0; ws += w
            if j in fi: L[r, fi[j]] -= w
            else: b[r] += w * P2[j]
        L[r, r] += ws
    L = L.tocsr(); X = np.c_[spsolve(L, b[:, 0]), spsolve(L, b[:, 1])]
    newP = P2.copy(); newP[free] = X
    # проверка выворота (треугольники колец ≤ RZ)
    nflip = 0; nflip0 = 0
    for f, m in zip(Fs, Fm):
        if m in eyem or not all(i in rg for i in f): continue
        for t in range(1, len(f) - 1):
            for PP, cnt in ((newP, 1), (P2, 0)):
                A0, B0, C0_ = PP[f[0]], PP[f[t]], PP[f[t + 1]]; cr = (B0[0] - A0[0]) * (C0_[1] - A0[1]) - (B0[1] - A0[1]) * (C0_[0] - A0[0])
                if cr > 1e-4:
                    if cnt: nflip += 1
                    else: nflip0 += 1
    poly = np.r_[np.array(CJ[str(sg)]["up"]), np.array(CJ[str(sg)]["lo"])[::-1]]; ins = Path(poly).contains_points(newP[free]).sum()
    # глубина: кромка (кольца ≤ RM) — как была; остальным — глубина исходной кожи в новой точке
    newT = depth(C).copy(); got = np.zeros(N, bool)
    for i in free:
        if rg[i] <= RM: got[i] = True; continue
        o = unproj(newP[i:i + 1], np.array([-0.3]))[0]; h = bvh0.ray_cast(Vector(o), Vector(fwd))
        if h[0] is not None and h[1].dot(Vector(fwd)) < 0: newT[i] = depth(np.array(h[0][:])[None])[0]; got[i] = True
    miss = [i for i in free if not got[i]]
    for _ in range(200):
        for i in miss: newT[i] = np.mean([newT[j] for j in adj[i] if not eyev[j]])
    dd = np.array([abs(newT[i] - depth(C[i:i + 1])[0]) for i in free])
    for i in free: C[i] = unproj(newP[i:i + 1], np.array([newT[i]]))[0]
    mv = np.linalg.norm(newP[free] - P2[free], axis=1)
    print("глаз %s: свободных вершин %d; вывернутых треугольников было %d, стало %d; внутри контура %d; сдвиг в кадре сред %.2f px, макс %.2f px; глубина изменена сред %.2f мм, макс %.2f мм; без луча %d" % ("её правый" if sg < 0 else "её левый", len(free), nflip0, nflip, ins, mv.mean(), mv.max(), dd.mean() * 1e3, dd.max() * 1e3, len(miss)))
me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[2])
