"""ПАЗ-3205, шаг 1: чистый автобус из сцены disk43d → оси игры в осях Blender (x — влево, −y — вперёд… храним: X влево, Y назад, Z вверх), метры"""
import bpy, sys, math, numpy as np
from mathutils import Vector, Matrix
SRC, OUT = sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
B = (-1110, -1500, -290, 70, -980, 240); keep = []
for o in list(bpy.context.scene.objects):
    if o.type != "MESH": continue
    q = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8
    if all(B[i] <= q[i] <= B[i + 3] for i in range(3)): keep.append(o)
def ctr(pre):
    P = [o.matrix_world @ Vector(c) for o in keep if o.name.startswith(pre) for c in o.bound_box]; P = np.array(P); return (P.min(0) + P.max(0)) / 2
WL = ctr("Wheel.026"), ctr("Wheel.016"); WR = ctr("Wheel.003"), ctr("Wheel.006"); FL = ctr("Cylinder.065"); FR = [o for o in keep if "Pattern" in o.name]
for o in FR: print(o.name, np.round(ctr(o.name.split("_")[0]), 1))
ax = WL[0] - WR[0]; ax[2] = 0; ax /= np.linalg.norm(ax)            # влево
fw = np.array([ax[1], -ax[0], 0.0])                                  # вперёд
fr = [ctr(o.name.split("_")[0]) for o in FR if o.name.split("_")[0] not in ("Wheel.026", "Wheel.016", "Wheel.003", "Wheel.006")]
mr = (WL[0] + WR[0]) / 2; mf = sum(fr) / len(fr); base = float(np.dot(mf - mr, fw)); k = 3.6 / base; print("база", base, "масштаб", k, "угол", math.degrees(math.atan2(fw[1], fw[0])), "снос", float(np.dot(mf - mr, ax)) * k)
zmin = min((o.matrix_world @ Vector(c)).z for o in FR for c in o.bound_box); c = (mr + mf) / 2; c[2] = zmin
R = Matrix((list(ax) + [0], list(-fw) + [0], [0, 0, 1, 0], [0, 0, 0, 1])); T = Matrix.Scale(k, 4) @ R @ Matrix.Translation(-Vector(c))
for o in list(bpy.context.scene.objects):
    if o not in keep: continue
    M = T @ o.matrix_world; me = o.data.copy(); me.transform(M); 
    if M.determinant() < 0: me.flip_normals()
    n = bpy.data.objects.new("p_" + o.name, me); bpy.context.scene.collection.objects.link(n)
for o in list(bpy.context.scene.objects):
    if not o.name.startswith("p_"): bpy.data.objects.remove(o)
L = []
for o in bpy.context.scene.objects:
    P = np.array([v.co for v in o.data.vertices]); L.append((o.name[2:], o.data.materials[0].name, len(o.data.polygons), P.min(0).round(3), P.max(0).round(3)))
A = np.array([l[3] for l in L]).min(0), np.array([l[4] for l in L]).max(0); print("габарит", A)
with open(OUT + ".txt", "w") as f:
    for l in sorted(L, key=lambda l: (l[1], l[0])): f.write("%-42s %-20s %6d  %s %s\n" % (l[0], l[1], l[2], l[3], l[4]))
bpy.ops.wm.save_as_mainfile(filepath=OUT + ".blend")
