# Габарит тела пересечения пары в осях ГТР (u, v, w): где именно пересекаются детали.
# BLEND=<.blend> PAIRS="a|b;c|d" python3 overlap_bbox.py
import bpy, bmesh, os
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
for pr in os.environ["PAIRS"].split(";"):
    a, b = pr.split("|"); A, B = bpy.data.objects[a], bpy.data.objects[b]
    c = A.copy(); c.data = A.data.copy(); bpy.context.scene.collection.objects.link(c)
    m = c.modifiers.new("i", "BOOLEAN"); m.operation = "INTERSECT"; m.object = B; m.solver = "EXACT"
    e = c.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    vs = [c.matrix_world @ v.co for v in me.vertices]
    if not vs: print("IB", a, "empty"); continue
    u = [p.x for p in vs]; w = [-p.y for p in vs]; v = [p.z for p in vs]
    print("IB %s × %s  u %.4f…%.4f  v %.4f…%.4f  w %.4f…%.4f" % (a[:30], b[:30], min(u), max(u), min(v), max(v), min(w), max(w)))
