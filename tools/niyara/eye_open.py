"""Открыть разрез: грани кожи век, которые в кадре фото лежат внутри контура заказчика (складки «перемычки» в уголках, оставшиеся от
старого, более короткого разреза), удаляются. Грань считается внутри, если внутри контура (сжатого на MARG px) больше FR её точек
(вершины, середины рёбер, центр). Только кожа колец 1..RZ от края отверстия; кромка (кольца 0..KEEP) не трогается. Висящие вершины удаляются.
Печать: число удалённых граней по глазам и кольцам. python eye_open.py -- in.blend out.blend"""
import bpy, bmesh, sys, os, json, numpy as np
from PIL import Image
from matplotlib.path import Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); N = len(C); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
eyev = np.zeros(N, bool)
for f in bm.faces:
    if f.material_index in eyem:
        for v in f.verts: eyev[v.index] = True
RZ = int(E("RZ", 9)); KEEP = int(E("KEEP", 1)); MARG = E("MARG", 0.5); FR = E("FR", 0.5)
kill = []
for sg in (-1, 1):
    seed = [e for e in bm.edges if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) and all(abs(v.co.x) > 0.008 and 1.66 < v.co.z < 1.76 and v.co.y < 0.0 and sg * v.co.x > 0 for v in e.verts)]
    st = seed[0].verts[0]; loop = [st]; prev = None; cur = st
    while True:
        nx = [e.other_vert(cur) for e in cur.link_edges if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) and e.other_vert(cur) is not prev]
        if nx[0] is st: break
        prev, cur = cur, nx[0]; loop.append(cur)
    rg = {v.index: 0 for v in loop}; front = set(rg)
    for k in range(1, RZ + 1):
        nf = set()
        for i in front:
            for e in bm.verts[i].link_edges:
                j = e.other_vert(bm.verts[i]).index
                if j not in rg and not eyev[j]: rg[j] = k; nf.add(j)
        front = nf
    poly = np.r_[np.array(CJ[str(sg)]["up"]), np.array(CJ[str(sg)]["lo"])[::-1]]; cen = poly.mean(0)
    polyI = cen + (poly - cen) * (1 - MARG / np.linalg.norm(poly - cen, axis=1, keepdims=True)); pth = Path(polyI)
    stat = {}
    for f in bm.faces:
        if f.material_index in eyem: continue
        ids = [v.index for v in f.verts]
        if not all(i in rg for i in ids) or max(rg[i] for i in ids) <= KEEP: continue
        Q = proj(C[ids]); smp = []                                               # точки по площади грани (веер треугольников)
        for t_ in range(1, len(Q) - 1):
            for u_ in np.linspace(0.05, 0.95, 8):
                for v_ in np.linspace(0.05, 0.95, 8):
                    if u_ + v_ < 1: smp.append(Q[0] + u_ * (Q[t_] - Q[0]) + v_ * (Q[t_ + 1] - Q[0]))
        smp = np.array(smp)
        if pth.contains_points(smp).mean() > FR:
            kill.append(f); key = tuple(sorted(rg[i] for i in ids)); stat[key] = stat.get(key, 0) + 1
    print("глаз %s: удаляется граней %d — по кольцам %s" % ("её правый" if sg < 0 else "её левый", sum(stat.values()), dict(sorted(stat.items()))))
kv = {v for f in kill for v in f.verts}; bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
loose = [v for v in kv if v.is_valid and not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS'); print("висящих вершин удалено: %d" % len(loose))
bm.to_mesh(me); me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
