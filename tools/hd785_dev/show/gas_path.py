"""Сквозной проход газа в кузове: python3 gas_path.py <body.blend>. Ломаная от короба приёмника до окна у хвоста (оси машины) не должна встретить металл ни на одном
отрезке; вокруг каждой точки — расстояние до ближайшей стенки. Печатает «ПРОХОД ЕСТЬ» или место, где путь закрыт."""
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bmesh
import hd785_body_build as BB
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
o = [k for k in bpy.data.objects if k.name.startswith("body_struct")][0]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); T = BVHTree.FromBMesh(bm)
low = lambda z: (2.612 + 2.926) / 2 if z > 0.9 else (BB.Ey(z) + 3.112 - 0.195 * z) / 2
zf = BB.zf; P = [(-2.40, 3.545, zf(3.545) - 0.15), (-2.40, 3.20, zf(3.2) - 0.18), (-2.655, 3.20, zf(3.2) - 0.18), (-2.655, 3.04, 0.90), (-2.655, 2.80, 0.88)]
P += [(-2.655, low(z), z) for z in (0.5, -0.5, -1.5, -2.5, -3.5, -4.2, -4.5)] + [(-2.655, 3.112 + 0.195 * 4.5, -4.5), (-2.655, 4.10, -4.45), (-2.655, 4.06, -3.835), (-2.90, 4.06, -3.835)]
B = lambda p: Vector((p[0], -p[2], p[1])); bad = 0
for a, b in zip(P[:-1], P[1:]):
    A, C = B(a), B(b); d = C - A; h = T.ray_cast(A, d.normalized(), d.length); near = T.find_nearest(A)[3] * 1000
    print("(%.3f; %.3f; %.3f) до стенки %3.0f мм → %s" % (*a, near, "свободно" if h[0] is None else "ЗАКРЫТО на (%.3f; %.3f; %.3f)" % (h[0].x, h[0].z, -h[0].y))); bad += h[0] is not None
print("ПРОХОД ЕСТЬ" if not bad else "ПРОХОД ЗАКРЫТ, мест %d" % bad); e = [len(x.link_faces) for x in bm.edges]; print("рёбра body_struct:", {k: e.count(k) for k in sorted(set(e))})
