"""Подготовка присланной модели тела (CG Cookie Female Body Character Basemesh, CC-BY) как источника формы: сетка целиком
(зеркало + сглаживание), ориентация как у Нияры (лицом к −Y), оценка суставов по геометрии. Результат: reom/src_cgc.npz"""
import bpy, sys, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "dl/userbody/cgc_character_female_basemesh.blend", use_scripts=False)
o = bpy.data.objects["female_body_basemesh"]
for md in o.modifiers:
    if md.type == 'SUBSURF': md.levels = 2; md.render_levels = 2
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); M = np.array(o.matrix_world)
P = np.array([v.co[:] for v in ev.vertices]) @ M[:3, :3].T + M[:3, 3]; F = [list(p.vertices) for p in ev.polygons]
P[:, 2] -= P[:, 2].min(); H = P[:, 2].max(); P[:, 0] -= 0.5 * (P[:, 0].min() + P[:, 0].max())
print("вершин %d, граней %d, высота %.3f ед., размах по x %.3f, по y %.3f..%.3f" % (len(P), len(F), H, np.ptp(P[:, 0]), P[:, 1].min(), P[:, 1].max()))
# профиль по высоте: ширина центральной части (|x| < 0.12H) — видно, есть ли голова
for f in (0.98, 0.95, 0.92, 0.89, 0.87, 0.85, 0.83, 0.80, 0.75, 0.70, 0.60, 0.50, 0.47, 0.44, 0.30, 0.10, 0.04):
    m = np.abs(P[:, 2] - f * H) < 0.008 * H
    if m.sum(): print("  z=%.2fH: x %.3f..%.3f H, y %.3f..%.3f H, вершин %d" % (f, P[m, 0].min() / H, P[m, 0].max() / H, P[m, 1].min() / H, P[m, 1].max() / H, m.sum()))
feet = P[P[:, 2] < 0.03 * H]; ank = P[np.abs(P[:, 2] - 0.06 * H) < 0.01 * H]
print("стопы: y центр %.3f H; лодыжки: y центр %.3f H (носки %s)" % (feet[:, 1].mean() / H, ank[:, 1].mean() / H, "к −Y" if feet[:, 1].mean() < ank[:, 1].mean() else "к +Y"))
np.savez(S + "reom/src_cgc_raw.npz", P=P, F=np.array(F, dtype=object), H=H)
