import bpy, bmesh, os, sys
f, pat = sys.argv[1], sys.argv[2]
with bpy.data.libraries.load(f) as (a, b): b.objects = [n for n in a.objects if pat in n]
for o in b.objects:
    bm = bmesh.new(); bm.from_mesh(o.data)
    e = [x for x in bm.edges if len(x.link_faces) != 2]
    print(o.name, "граней", len(bm.faces), "дефектных рёбер", len(e))
    for x in e[:40]:
        p = [o.matrix_basis @ v.co for v in x.verts]
        print("  ", len(x.link_faces), " ".join("(%.4f %.4f %.4f)" % (q.x, q.z, -q.y) for q in p))
