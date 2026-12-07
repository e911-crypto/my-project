"""Распутать кожу век в уголках: в кадре фото (камера образца) треугольники кожи возле разреза не должны быть вывернуты (вывернутый в проекции
треугольник = видна изнанка или складка), и кожа не должна заходить внутрь контура заказчика. Свободные вершины (кольца 1..RZ−1 от края
отверстия) двигаются только в плоскости кадра (глубина сохраняется): вершины вывернутых треугольников — к центру соседей (сглаживание),
вершины внутри контура или ближе k·MPX px к нему — наружу. Повтор до нуля нарушений. Учитываются треугольники колец ≤ UR в пределах D px
от контура. Печать: вывернутых треугольников и вершин внутри контура до/после. python eye_untangle.py -- in.blend out.blend"""
import bpy, bmesh, sys, os, json, numpy as np
from PIL import Image
from matplotlib.path import Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); N = len(C); C0 = C.copy(); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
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
RZ = int(E("RZ", 9)); UR = int(E("UR", 6)); D = E("D", 15.0); MPX = E("MPX", 0.6); KMAX = E("KMAX", 4)
def seg_near(poly, q):
    A = poly; B = np.roll(poly, -1, 0); d = B - A; t = np.clip(((q - A) * d).sum(1) / (d * d).sum(1).clip(1e-12), 0, 1); P = A + d * t[:, None]
    k = np.argmin(np.linalg.norm(P - q, axis=1)); return P[k]
eyes = {}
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
    poly = np.r_[np.array(CJ[str(sg)]["up"]), np.array(CJ[str(sg)]["lo"])[::-1][1:-1]]
    tris = []
    for f in bm.faces:
        if f.material_index in eyem: continue
        ids = [v.index for v in f.verts]
        if not all(i in rg for i in ids) or min(rg[i] for i in ids) > UR: continue
        for t in range(1, len(ids) - 1): tris.append((ids[0], ids[t], ids[t + 1]))
    eyes[sg] = dict(rg=rg, poly=poly, tris=np.array(tris), pth=Path(poly))
def to2(Cx): return proj(Cx)
def set2(i, q):                                                           # сдвиг вершины в плоскости кадра (px), глубина та же
    p = proj(C[i:i + 1])[0]; d = q - p; C[i] = C[i] + (d[0] * rgt + d[1] * dn) / s
def check():
    out = {}
    for sg, I in eyes.items():
        P = to2(C); T = I["tris"]; a_, b_, c_ = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
        cr = (b_[:, 0] - a_[:, 0]) * (c_[:, 1] - a_[:, 1]) - (b_[:, 1] - a_[:, 1]) * (c_[:, 0] - a_[:, 0])
        cen = (a_ + b_ + c_) / 3; near = np.array([np.linalg.norm(seg_near(I["poly"], q) - q) for q in cen]) < D
        flip = T[(cr > 1e-4) & near]
        idx = np.array([i for i, k in I["rg"].items() if 1 <= k < RZ]); kk = np.array([I["rg"][i] for i in idx]); Pi = P[idx]
        ins = I["pth"].contains_points(Pi); dist = np.array([np.linalg.norm(seg_near(I["poly"], q) - q) for q in Pi])
        close = ins | (dist < np.minimum(kk, KMAX) * MPX - 0.05)
        out[sg] = (flip, idx[close], ins.sum())
    return out
c0 = check()
for sg in c0: print("было, глаз %s: вывернутых треугольников %d, вершин внутри контура %d, ближе допуска %d" % ("её правый" if sg < 0 else "её левый", len(c0[sg][0]), c0[sg][2], len(c0[sg][1]) - c0[sg][2]))
for it in range(int(E("IT", 400))):
    ch = check(); nb = sum(len(v[0]) + len(v[1]) for v in ch.values())
    if nb == 0: print("проход %d: нарушений нет" % it); break
    for sg, (flip, close, _) in ch.items():
        I = eyes[sg]; free = {i for i in np.unique(flip.ravel()) if 1 <= I["rg"].get(i, 0) < RZ}
        P = to2(C)
        for i in free:                                                     # к центру соседей
            q = P[adj[i]].mean(0); set2(i, P[i] + E("W", 0.6) * (q - P[i]))
        P = to2(C)
        for i in close:
            k = min(I["rg"][i], KMAX); p = P[i]; q = seg_near(I["poly"], p); inside = I["pth"].contains_points(p[None])[0]
            dv = q - p; nrm = np.linalg.norm(dv)
            if nrm < 1e-6: dv = p - I["poly"].mean(0); nrm = np.linalg.norm(dv); inside = False
            od = dv / nrm if inside else -dv / nrm; set2(i, q + od * k * MPX)
    if it % 20 == 0: print("проход %d: нарушений %d" % (it, nb), flush=True)
c1 = check()
for sg in c1:
    mv = [np.linalg.norm(C[i] - C0[i]) for i in eyes[sg]["rg"]]
    print("стало, глаз %s: вывернутых треугольников %d, вершин внутри контура %d, ближе допуска %d; сдвинуто вершин %d, наибольший сдвиг %.2f мм" % ("её правый" if sg < 0 else "её левый", len(c1[sg][0]), c1[sg][2], len(c1[sg][1]) - c1[sg][2], sum(1 for m in mv if m > 1e-6), max(mv) * 1e3))
me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
