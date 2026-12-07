"""Уголки глаз (слёзное мясцо, складка слизистой): там, где разрез на фото (контур заказчика) шире видимого глазного яблока, добавляется
поверхность в составе сетки головы (материал лица — цвет потом берётся с фото): область = контур, расширенный на EXP px (уходит под веко),
минус диск яблока, сжатый на IN px; глубина — плоскость центра яблока + BACK (за краем яблока, под кромкой века). Края поверхности — жёсткие
(складка рёбер), чтобы сглаживание не стягивало. Вес скелета — кость головы. Проверка — лучи: что видно внутри разреза.
python eye_corner.py -- in.blend out.blend"""
import bpy, bmesh, sys, os, json, numpy as np
from PIL import Image
from matplotlib.path import Path
from scipy.spatial import Delaunay
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
def unproj(uv, t): return Xc + ((uv[:, 0:1] - PW / 2) / s) * rgt + ((uv[:, 1:2] - PH / 2) / s) * dn + t[:, None] * fwd
mi = {m.name.split(".")[0]: i for i, m in enumerate(me.materials) if m}
sclv = np.zeros(len(C), bool)
for p in me.polygons:
    if p.material_index == mi["ny_sclera"]: sclv[list(p.vertices)] = True
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
dl = bm.verts.layers.deform.verify(); head_g = bo.vertex_groups["DEF-spine.006"].index
ce = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
new_faces = 0
for sg in (-1, 1):
    key = str(sg); U = np.array(CJ[key]["up"]); Lw = np.array(CJ[key]["lo"]); poly = np.r_[U, Lw[::-1]]
    Sc = C[sclv & (sg * C[:, 0] > 0)]; Am = np.c_[2 * Sc, np.ones(len(Sc))]; x, *_ = np.linalg.lstsq(Am, (Sc ** 2).sum(1), rcond=None); c = x[:3]; R = np.sqrt(x[3] + c @ c)
    cc = proj(c[None])[0]; Rp = R * s; tcen = (c - Xc) @ fwd
    # область: контур, расширенный на EXP px, минус диск яблока (сжатый на IN px)
    cen = poly.mean(0); polyE = cen + (poly - cen) * (1 + E("EXP", 3.0) / np.linalg.norm(poly - cen, axis=1, keepdims=True))
    x0, y0 = polyE.min(0) - 1; x1, y1 = polyE.max(0) + 1; st = E("STEP", 1.0)
    gx, gy = np.meshgrid(np.arange(x0, x1, st), np.arange(y0, y1, st)); G = np.c_[gx.ravel(), gy.ravel()]
    inE = Path(polyE).contains_points(G); dd = np.linalg.norm(G - cc, axis=1); reg = inE & (dd > Rp - E("IN", 3.0))
    pts = G[reg]
    if len(pts) < 10: continue
    tri = Delaunay(pts); T = tri.simplices; cent = pts[T].mean(1)
    keep = Path(polyE).contains_points(cent) & (np.linalg.norm(cent - cc, axis=1) > Rp - E("IN", 3.0) - 0.5)
    T = T[keep]
    t = np.full(len(pts), tcen + E("BACK", 0.0005)); P3 = unproj(pts, t)
    vs = [bm.verts.new(p) for p in P3]
    for v in vs: v[dl][head_g] = 1.0
    fs = []
    for tr in T:
        try:
            f = bm.faces.new([vs[tr[0]], vs[tr[1]], vs[tr[2]]]); f.material_index = mi["ny_face"]; f.smooth = True; fs.append(f)
        except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    for f in fs:                                                         # лицом к камере
        if f.normal.dot(-__import__("mathutils").Vector(fwd)) < 0: f.normal_flip()
    for e in {e for f in fs for e in f.edges}:
        if e.is_boundary: e[ce] = 1.0
    new_faces += len(fs)
    print("глаз %s: уголки — точек %d, граней %d; глубина: центр яблока +%.1f мм" % ("её правый" if sg < 0 else "её левый", len(pts), len(fs), E("BACK", 0.0005) * 1e3))
bm.to_mesh(me); me.update()
sub = bo.modifiers.get("sub")
if sub: sub.use_creases = True
bpy.ops.wm.save_as_mainfile(filepath=S + a[1]); print("добавлено граней уголков: %d" % new_faces)
