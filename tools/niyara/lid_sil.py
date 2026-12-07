"""Разрез глаз по видимому силуэту: камерой фото снимается маска видимого глазного яблока (Workbench, плоский цвет, с подразделением как
в кадре); вдоль нормали к контуру фото (reom/eye_contour.json, отмечен заказчиком) в 200+200 точках на глаз ищется граница видимого глаза;
разница (контур − граница) — сдвиг в плоскости кадра. Кожа века вокруг глаза (кольца рёбер от края отверстия: 0–RF — полностью,
дальше до RZ — затухание) сдвигается по полю этих сдвигов (гаусс по расстоянию в кадре). Повтор до сходимости.
Печатает по проходам: совпадение разреза (IoU), расхождение края (px фото). python lid_sil.py -- in.blend out.blend  env: IT, RF, RZ, SIG, K"""
import bpy, bmesh, sys, os, json, numpy as np
from mathutils import Vector, Matrix
from PIL import Image
from matplotlib.path import Path
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); up = -dn; fwd = np.cross(up, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene; bo = bpy.data.objects["body_hunter"]; me = bo.data
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVES') and o != bo: o.hide_render = True
C = np.array([v.co[:] for v in me.vertices]); N = len(C)
Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
# кольца от края отверстия века (по сетке), отдельно для каждого глаза
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
eyev = np.zeros(N, bool)
for f in bm.faces:
    if f.material_index in eyem:
        for v in f.verts: eyev[v.index] = True
RZ = int(E("RZ", 9)); RF = int(E("RF", 4)); rings = {}
for sg in (-1, 1):
    rim = {v.index for e in bm.edges if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) for v in e.verts if abs(v.co.x) > 0.008 and 1.66 < v.co.z < 1.76 and v.co.y < 0.0 and sg * v.co.x > 0}
    rg = {i: 0 for i in rim}; front = set(rim)
    for k in range(1, RZ + 1):
        nf = set()
        for i in front:
            for e in bm.verts[i].link_edges:
                j = e.other_vert(bm.verts[i]).index
                if j not in rg and not eyev[j]: rg[j] = k; nf.add(j)
        front = nf
    rings[sg] = rg
# камера маски
allp = np.concatenate([np.array(v["up"] + v["lo"]) for v in CJ.values()]); x0, y0 = allp.min(0) - 16; x1, y1 = allp.max(0) + 16
K = int(E("K", 6)); Wr, Hr = int((x1 - x0) * K), int((y1 - y0) * K); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
ctr = Xc + (cx - PW / 2) / s * rgt + (cy - PH / 2) / s * dn
Mr = Matrix((rgt.tolist(), up.tolist(), (-fwd).tolist())).transposed(); cam.matrix_world = Matrix.Translation(Vector(ctr - fwd * 2.0)) @ Mr.to_4x4(); cam.data.ortho_scale = (x1 - x0) / s
sc.render.resolution_x, sc.render.resolution_y = Wr, Hr; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'MATERIAL'
w_ = bpy.data.worlds.new("w"); sc.world = w_; w_.color = (0, 0, 0); sc.view_settings.view_transform = 'Standard'
saved = {m.name: tuple(m.diffuse_color) for m in me.materials if m}
for m in me.materials:
    if m: m.diffuse_color = (1, 1, 1, 1) if m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil") else (0, 0, 0, 1)
def render_mask():
    sc.render.filepath = S + "reom/_lidsil.png"; bpy.ops.render.render(write_still=True); return np.asarray(Image.open(sc.render.filepath).convert("L")) > 127
def to_px(P): return np.c_[(P[:, 0] - x0) * K - .5, (P[:, 1] - y0) * K - .5]
cont = {}
for key, v in CJ.items():
    U = np.array(v["up"]); Lw = np.array(v["lo"]); poly = np.r_[U, Lw[::-1]]; c0 = poly.mean(0)
    pts = np.r_[U[1:-1], Lw[1:-1]]; tg = np.r_[np.gradient(U, axis=0)[1:-1], np.gradient(Lw, axis=0)[1:-1]]; tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    nr = np.c_[-tg[:, 1], tg[:, 0]]; nr *= np.sign(((pts - c0) * nr).sum(1))[:, None]          # наружу
    cont[int(key)] = (poly, pts, nr)
yy, xx = np.mgrid[0:Hr, 0:Wr]; PP = np.c_[(xx.ravel() + .5) / K + x0, (yy.ravel() + .5) / K + y0]
Tm = {sg: Path(cont[sg][0]).contains_points(PP).reshape(Hr, Wr) for sg in cont}
def measure(M):
    out = {}
    for sg, (poly, pts, nr) in cont.items():
        T = Tm[sg]; bb = ndi.binary_dilation(T, iterations=int(8 * K)); Mi = M & bb
        iou = (Mi & T).sum() / max(1, (Mi | T).sum()); eT = T ^ ndi.binary_erosion(T); eM = Mi ^ ndi.binary_erosion(Mi)
        d = ndi.distance_transform_edt(~eT)[eM] / K if eM.any() else np.array([99.])
        out[sg] = (iou, d.mean(), np.percentile(d, 95))
    return out
tt = np.arange(-E("SR", 10), E("SR", 10) + 1e-6, 1.0 / K)
for it in range(int(E("IT", 8)) + 1):
    me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update()
    M = render_mask(); ms = measure(M)
    print("проход %d: " % it + "; ".join("%s — совпадение %.3f, край сред %.2f px, 95%% %.2f px" % ("её правый" if sg < 0 else "её левый", *ms[sg]) for sg in (-1, 1)), flush=True)
    if it == int(E("IT", 8)): break
    Mf = ndi.gaussian_filter(M.astype(np.float32), 0.7 * K / 6)
    for sg, (poly, pts, nr) in cont.items():
        dd = np.zeros(len(pts)); ok = np.zeros(len(pts), bool)
        for j in range(len(pts)):
            Q = pts[j] + nr[j] * tt[:, None]; q = to_px(Q); val = ndi.map_coordinates(Mf, [q[:, 1], q[:, 0]], order=1)
            cr = np.nonzero(np.diff(np.sign(val - 0.5)))[0]
            if len(cr) == 0: continue
            k_ = cr[np.argmin(np.abs(tt[cr]))]; t0 = tt[k_] + (0.5 - val[k_]) / (val[k_ + 1] - val[k_] + 1e-9) * (tt[1] - tt[0])
            dd[j] = -t0; ok[j] = True                                              # граница видимого глаза в t0 → сдвиг кожи −t0 по нормали
        if ok.sum() < 10: continue
        Dp = (dd[ok, None] * nr[ok])                                                # сдвиг в пикселях кадра
        idx = np.array(sorted(rings[sg])); rk = np.array([rings[sg][i] for i in idx])
        pv = proj(C[idx]); sig = E("SIG", 3.0)
        d2 = ((pv[:, None, :] - pts[ok][None]) ** 2).sum(-1); W = np.exp(-d2 / (2 * sig * sig)); Dv = (W @ Dp) / (W.sum(1, keepdims=True) + 1e-9)
        near = np.clip(np.sqrt(d2.min(1)) / E("NEAR", 12.0), 0, 1)                    # дальше от контура — слабее
        rw = np.where(rk <= RF, 1.0, np.clip(1 - (rk - RF) / (RZ - RF + 1), 0, 1)) * (1 - near) * E("STEP", 0.8)
        C[idx] += ((Dv[:, 0:1] * rgt + Dv[:, 1:2] * dn) / s) * rw[:, None]
me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update()
for m in me.materials:
    if m and m.name in saved: m.diffuse_color = saved[m.name]
bpy.data.objects.remove(cam); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
