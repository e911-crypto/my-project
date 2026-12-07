"""Кожа века не заходит внутрь разреза: вершины кожи (кольца 1..RZ от края отверстия века), которые в кадре фото лежат внутри контура
заказчика (reom/eye_contour.json) или ближе к нему, чем k·MPX px (k — номер кольца, не больше KMAX), выводятся наружу — на ближайшую
точку контура + k·MPX px наружу; глубина сохраняется. Край отверстия (кольцо 0) и кромка (кольца 1..RM) не трогаются, если уже снаружи.
Остальная кожа век подтягивается диффузией сдвигов (затухание к кольцу RZ). Повтор, пока нарушителей нет.
Печать: число вершин внутри контура до/после по каждому глазу. python eye_clear.py -- in.blend out.blend"""
import bpy, bmesh, sys, os, json, numpy as np
from PIL import Image
from matplotlib.path import Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); N = len(C); C0 = C.copy()
Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
eyev = np.zeros(N, bool)
for f in bm.faces:
    if f.material_index in eyem:
        for v in f.verts: eyev[v.index] = True
adj = [[] for _ in range(N)]
for e in me.edges: i, j = e.vertices; adj[i].append(j); adj[j].append(i)
RM, RZ = int(E("RM", 2)), int(E("RZ", 9)); MPX = E("MPX", 0.6); KMAX = E("KMAX", 4)
rings = {}
for sg in (-1, 1):
    rim = sorted({v.index for e in bm.edges if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) for v in e.verts if abs(v.co.x) > 0.008 and 1.66 < v.co.z < 1.76 and v.co.y < 0.0 and sg * v.co.x > 0})
    rg = {i: 0 for i in rim}; front = set(rim)
    for k in range(1, RZ + 1):
        nf = set()
        for i in front:
            for j in adj[i]:
                if j not in rg and not eyev[j]: rg[j] = k; nf.add(j)
        front = nf
    rings[sg] = rg
def seg_near(poly, q):                                                   # ближайшая точка замкнутого контура
    A = poly; B = np.roll(poly, -1, 0); d = B - A; t = np.clip(((q - A) * d).sum(1) / (d * d).sum(1).clip(1e-12), 0, 1); P = A + d * t[:, None]
    k = np.argmin(np.linalg.norm(P - q, axis=1)); return P[k]
polys = {sg: np.r_[np.array(CJ[str(sg)]["up"]), np.array(CJ[str(sg)]["lo"])[::-1][1:-1]] for sg in (-1, 1)}
def violators(Cx):
    out = {}
    for sg, rg in rings.items():
        poly = polys[sg]; pth = Path(poly); idx = np.array([i for i, k in rg.items() if k >= 1]); kk = np.array([rg[i] for i in idx]); P = proj(Cx[idx])
        ins = pth.contains_points(P); dist = np.array([np.linalg.norm(seg_near(poly, p) - p) for p in P]); m = np.minimum(kk, KMAX) * MPX
        bad = ins | (dist < m - 0.05)
        out[sg] = (idx[bad], kk[bad], P[bad], ins[bad])
    return out
v0 = violators(C)
for sg in v0: print("глаз %s: кожа внутри контура — %d вершин (кольца %s), ближе допуска к контуру снаружи — %d" % ("её правый" if sg < 0 else "её левый", v0[sg][3].sum(), sorted(set(v0[sg][1][v0[sg][3]].tolist())), (~v0[sg][3]).sum()))
fixed = np.zeros(N, bool)
for sg, rg in rings.items():
    for i, k in rg.items():
        if k <= RM or k >= RZ: fixed[i] = True
fixed |= ~np.isin(np.arange(N), np.array([i for rg in rings.values() for i in rg]))
moved = {}
for it in range(int(E("IT", 12))):
    vi = violators(C); nbad = sum(len(v[0]) for v in vi.values())
    if nbad == 0: break
    for sg, (idx, kk, P, ins) in vi.items():
        poly = polys[sg]
        for i, k, p, inside in zip(idx, kk, P, ins):
            q = seg_near(poly, p); dvec = q - p; nrm = np.linalg.norm(dvec)
            if nrm < 1e-6: cen = poly.mean(0); dvec = p - cen; nrm = np.linalg.norm(dvec)
            out_dir = dvec / nrm if inside else -dvec / nrm
            tgt = q + out_dir * min(k, KMAX) * MPX; dpx = tgt - p
            C[i] = C[i] + (dpx[0] * rgt + dpx[1] * dn) / s; moved[i] = True; fixed[i] = True
    free = np.where(~fixed)[0]; D = C - C0; nb = [np.array(adj[i]) for i in free]
    for _ in range(int(E("DIFF", 60))): D[free] = np.array([D[n].mean(0) for n in nb])
    C = C0 + D
    print("проход %d: выведено вершин %d" % (it, nbad), flush=True)
v1 = violators(C)
for sg in v1: print("итог, глаз %s: внутри контура %d, ближе допуска %d; всего сдвинуто %d вершин, наибольший сдвиг %.2f мм" % ("её правый" if sg < 0 else "её левый", v1[sg][3].sum(), (~v1[sg][3]).sum(), sum(1 for i in moved if i in rings[sg]), max([np.linalg.norm(C[i] - C0[i]) for i in moved if i in rings[sg]] + [0]) * 1e3))
me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
