# Сечение всех сеток плоскостью w = 0 (Blender y = 0): отрезки (тег, u0, v0, u1, v1) в JSON для наложения на разрез мануала.
# BLEND=<.blend> OUT=<json> python3 section_slice.py
import bpy, bmesh, os, json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
segs = []
for o in bpy.data.objects:
    if o.type != "MESH": continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    ys = [v.co.y for v in bm.verts]
    if not ys or min(ys) > 0 or max(ys) < 0: bm.free(); continue
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 1, 0))
    tag = o.name.split("@")[0]
    for e in r["geom_cut"]:
        if isinstance(e, bmesh.types.BMEdge):
            a, b = e.verts[0].co, e.verts[1].co
            segs.append((tag, a.x, a.z, b.x, b.z))
    bm.free()
json.dump(segs, open(os.environ["OUT"], "w"))
print("SEGS", len(segs))
