"""Источник формы тела: присланная модель Freya.blend — сетка Body в позе покоя и суставы из metarig → reom/src_freya.npz"""
import bpy, sys, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "dl/userbody2/x/Blend/Freya.blend", use_scripts=False)
o = bpy.data.objects["Body"]; M = np.array(o.matrix_world); P = np.array([v.co[:] for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3]; F = [list(p.vertices) for p in o.data.polygons]
mr = bpy.data.objects["metarig"]; Mm = np.array(mr.matrix_world); B = mr.data.bones; names = [b.name for b in B]
w = lambda v: np.array(v[:]) @ Mm[:3, :3].T + Mm[:3, 3]
print("кости metarig (без лица и пальцев):", [n for n in names if not any(k in n for k in ("lid", "brow", "lip", "nose", "cheek", "ear", "f_", "thumb", "palm", "jaw", "chin", "forehead", "temple", "teeth", "tongue", "eye", "face"))])
J = {}
for sd in (".L", ".R"):
    J["thigh" + sd + "_head"] = w(B["thigh" + sd].head_local); J["thigh" + sd + "_tail"] = w(B["thigh" + sd].tail_local); J["shin" + sd + "_tail"] = w(B["shin" + sd].tail_local)
    J["upper_arm" + sd + "_head"] = w(B["upper_arm" + sd].head_local); J["upper_arm" + sd + "_tail"] = w(B["upper_arm" + sd].tail_local); J["forearm" + sd + "_tail"] = w(B["forearm" + sd].tail_local)
J["spine.003_tail"] = w(B["spine.003"].tail_local)
H = P[:, 2].max() - P[:, 2].min(); print("вершин %d, граней %d, рост %.3f м; лицом к %s" % (len(P), len(F), H, "−Y" if w(B["thigh.L"].head_local)[0] > 0 else "?"))
for k, v in J.items():
    if ".R" not in k: print("  %-18s %s (в долях роста z %.3f)" % (k, v.round(3), (v[2] - P[:, 2].min()) / H))
arm = J["upper_arm.L_tail"] - J["upper_arm.L_head"]; print("рука: угол от вертикали %.0f°" % np.degrees(np.arctan2(abs(arm[0]), -arm[2])))
np.savez(S + "reom/src_freya.npz", P=P, F=np.array(F, dtype=object), names=np.array(list(J)), J=np.array([J[k] for k in J]), H=H)
