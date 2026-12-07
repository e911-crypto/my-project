"""Ошибка проекционной развёртки на сглаженной сетке: для каждой точки сглаженной сетки — UV «photoproj» (в px фото) против проекции её
положения камерой фото. Печать по зонам (вокруг глаз, всё лицо): средняя / 95% / макс ошибка в px. python uv_err.py -- model.blend [uv_smooth]"""
import bpy, sys, json, numpy as np
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
sub = bo.modifiers["sub"]; print("uv_smooth было:", sub.uv_smooth, "boundary_smooth:", sub.boundary_smooth, "levels", sub.levels, sub.render_levels, "порядок модификаторов:", [m.name + ":" + m.type for m in bo.modifiers])
if len(a) > 1: sub.uv_smooth = a[1]
sub.levels = sub.render_levels
for m in bo.modifiers:
    if m.type == 'ARMATURE': m.show_viewport = False                      # покой (как при расчёте проекции)
dg = bpy.context.evaluated_depsgraph_get(); ev = bo.evaluated_get(dg); m = ev.to_mesh()
V = np.array([v.co[:] for v in m.vertices]); lv = np.array([l.vertex_index for l in m.loops]); uv = np.zeros(len(m.loops) * 2); m.uv_layers["photoproj"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
pu = np.c_[uv[:, 0] * PW, (1 - uv[:, 1]) * PH]; pp = proj(V[lv]); err = np.linalg.norm(pu - pp, axis=1)
allp = np.concatenate([np.array(v["up"] + v["lo"]) for v in CJ.values()]); ex0, ey0 = allp.min(0) - 25; ex1, ey1 = allp.max(0) + 25
face = V[lv][:, 2] > 1.60; front = (V[lv] - Xc) @ np.cross(-dn, rgt) < -0.02
near = face & (pp[:, 0] > ex0) & (pp[:, 0] < ex1) & (pp[:, 1] > ey0) & (pp[:, 1] < ey1) & front
for nm, msk in (("вокруг глаз", near), ("лицо спереди", face & front)):
    e = err[msk]; print("%s (%s): ошибка UV сред %.2f px, 95%% %.2f px, макс %.2f px" % (nm, sub.uv_smooth, e.mean(), np.percentile(e, 95), e.max()))
dep = (V[lv] - Xc) @ np.cross(-dn, rgt)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
Fp = [p_.vertices[:] for p_ in m.polygons]; bvh = BVHTree.FromPolygons(V.tolist(), Fp); fwd_ = np.cross(-dn, rgt)
for key, v in CJ.items():
    U = np.array(v["up"]); Lw = np.array(v["lo"])
    for nm, sgn, lim in (("верх 0-12px", -1, 12), ("низ 0-10px", 1, 10)):
        errs = []
        for x in np.arange(U[0, 0] + 3, U[-1, 0] - 3, 0.5):
            y0_ = np.interp(x, U[:, 0], U[:, 1]) if sgn < 0 else np.interp(x, Lw[:, 0], Lw[:, 1])
            for d in np.arange(0.5, lim, 0.5):
                q = np.array([x, y0_ + sgn * d]); o = Xc + (q[0] - PW / 2) / s * rgt + (q[1] - PH / 2) / s * dn - fwd_ * 0.5
                h = bvh.ray_cast(Vector(o), Vector(fwd_))
                if h[0] is None: continue
                f = m.polygons[h[2]]; ids = list(f.loop_indices); P3 = V[lv[ids]]; Puv = pu[ids]
                # UV в точке попадания: барицентрика по ближайшему треугольнику веера
                hp = np.array(h[0][:]); best = None
                for k in range(1, len(ids) - 1):
                    T = P3[[0, k, k + 1]]; M_ = np.c_[T[1] - T[0], T[2] - T[0]]; bc, *_ = np.linalg.lstsq(M_, hp - T[0], rcond=None)
                    if best is None or (bc.min() >= -1e-3 and bc.sum() <= 1 + 1e-3): best = (k, bc)
                k, bc = best; uvh = Puv[0] + bc[0] * (Puv[k] - Puv[0]) + bc[1] * (Puv[k + 1] - Puv[0]); errs.append(np.linalg.norm(uvh - q))
        e = np.array(errs); print("глаз %s, %s: лучей %d, ошибка фото в точке попадания сред %.2f px, 95%% %.2f px, макс %.2f px" % ("её правый" if key == "-1" else "её левый", nm, len(e), e.mean(), np.percentile(e, 95), e.max()))
