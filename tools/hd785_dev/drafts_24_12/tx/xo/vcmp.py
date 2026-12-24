import bpy, bmesh, sys
def rd(f):
    with bpy.data.libraries.load(f) as (a, b): b.collections = ["cooling"]
    r = {}
    for o in b.collections[0].all_objects:
        bm = bmesh.new(); bm.from_mesh(o.data); P = [o.matrix_basis @ v.co for v in bm.verts]
        r[o.name if not o.name in r else o.name] = (bm.calc_volume(signed=True) * 1e6, [f(p[i] for p in P) for i in range(3) for f in (min, max)]); bm.free()
    return r
a = rd(sys.argv[1]); import gc
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
b = rd(sys.argv[2]); print("деталей", len(a), len(b), "имена совпали", set(a) == set(b)); n = 0
for k in sorted(set(a) & set(b)):
    dv = b[k][0] - a[k][0]; dl = max(abs(x - y) for x, y in zip(a[k][1], b[k][1])) * 1e3
    if abs(dv) > max(0.05, 0.002 * abs(a[k][0])) or dl > 0.05:
        n += 1
        if n < 30: print("%-46s объём %.2f -> %.2f см³, габарит до %.2f мм" % (k, a[k][0], b[k][0], dl))
print("отличаются", n)
