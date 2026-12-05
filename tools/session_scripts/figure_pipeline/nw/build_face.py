"""Новая голова фигуры с нуля: сетка лица по 3D-точкам MediaPipe с полного фото, выровненная в анфас; текстура — само фото."""
import bpy, bmesh, json, math, sys, numpy as np
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
D = json.load(open(S + "nw/lm.json")); w, h = D["w"], D["h"]
lm = np.array(D["lm"]); M = np.array(D["M"])
E = json.load(open(S + "landmarks.json"))["_tess"]
# треугольники из рёбер: все тройки попарно соединённых вершин
nb = {}
for a, b in E: nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
tris = set()
for a in nb:
    for b in nb[a]:
        if b <= a: continue
        for c in nb[a] & nb[b]:
            if c > b: tris.add((a, b, c))
tris = sorted(tris); print("triangles", len(tris))
# точки в пикселях → система камеры (x вправо, y вверх, z к зрителю) → анфас обратным поворотом головы
P = np.stack([lm[:, 0] * w, -lm[:, 1] * h, -lm[:, 2] * w], 1)
R = M[:3, :3]; R = R / np.cbrt(abs(np.linalg.det(R)))
C = (P - P[:468].mean(0)) @ R                        # = R^T (P - c) для каждой точки
# симметрия: доворот по крену (линия глаз горизонтальна) и рысканию (глубина зеркальных точек одинакова)
def rot(ax, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({"z": [[c, -s, 0], [s, c, 0], [0, 0, 1]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "x": [[1, 0, 0], [0, c, -s], [0, s, c]]}[ax])
il, ir = C[468], C[473]
roll = math.atan2(ir[1] - il[1], ir[0] - il[0]); C = C @ rot("z", roll)       # глаза на одной высоте
pairs = [(33, 263), (133, 362), (61, 291), (234, 454), (132, 361), (58, 288), (93, 323), (127, 356), (50, 280), (205, 425)]
dz = np.mean([C[b][2] - C[a][2] for a, b in pairs]); dx = np.mean([C[b][0] - C[a][0] for a, b in pairs])
yaw = math.atan2(dz, dx); C = C @ rot("y", -yaw) if abs(yaw) < 0.3 else C
print("fix roll %.2f deg, yaw %.2f deg" % (math.degrees(roll), math.degrees(yaw)))
il, ir = C[468], C[473]; ipd = np.linalg.norm(ir - il); sc = 0.0616 / ipd
mid = (il + ir) / 2
Q = (C - mid) * sc
V = np.stack([Q[:, 0], -Q[:, 2], Q[:, 1]], 1)        # X вправо на портрете, лицо в −Y, Z вверх
np.save(S + 'nw/face_V478.npy', V); V = V[:468]
for nm, i in (("tip", 1), ("chin", 152), ("forehead", 10), ("cheekL", 234), ("cheekR", 454), ("mouthL", 61), ("mouthR", 291), ("eyeinL", 133)):
    print(nm, "x %.4f y %.4f z %.4f" % tuple(V[i]))
np.save(S + "nw/face_V.npy", V)
# ---- сцена
bpy.ops.wm.read_factory_settings(use_empty=True)
me = bpy.data.meshes.new("face")
T = [t for t in tris if max(t) < 468]
# ориентация: нормаль к зрителю (в −Y)
F = []
for a, b, c in T:
    n = np.cross(V[b] - V[a], V[c] - V[a])
    F.append((a, b, c) if n[1] < 0 else (a, c, b))
me.from_pydata([tuple(v) for v in V], [], F); me.update()
uvl = me.uv_layers.new(name="UVMap")
for p in me.polygons:
    p.use_smooth = True
    for li, vi in zip(p.loop_indices, p.vertices): uvl.data[li].uv = (lm[vi, 0], 1 - lm[vi, 1])
ob = bpy.data.objects.new("face", me); bpy.context.scene.collection.objects.link(ob)
sub = ob.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2; sub.boundary_smooth = 'PRESERVE_CORNERS'
mat = bpy.data.materials.new("face"); mat.use_nodes = True
img = bpy.data.images.load(S + "nw/photo.jpg"); img.pack()
tn = mat.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = img; tn.extension = 'EXTEND'
mat.node_tree.links.new(tn.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
me.materials.append(mat)
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/head1.blend"); print("saved")
