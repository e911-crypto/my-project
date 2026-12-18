# Толщина тела пересечения пары (≈ 2V/S): посадка/огранка — доли мм, конфликт — мм и больше.
# BLEND=<.blend> PAIRS="a|b;c|d" python3 overlap_thickness.py
import bpy, bmesh, os, sys
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
pairs = [l.split("|") for l in os.environ["PAIRS"].split(";")]
for a, b in pairs:
    A, B = bpy.data.objects[a], bpy.data.objects[b]
    c = A.copy(); c.data = A.data.copy(); bpy.context.scene.collection.objects.link(c)
    m = c.modifiers.new("i", "BOOLEAN"); m.operation = "INTERSECT"; m.object = B; m.solver = "EXACT"
    dg = bpy.context.evaluated_depsgraph_get(); e = c.evaluated_get(dg)
    bm = bmesh.new(); bm.from_mesh(e.to_mesh()); bm.transform(c.matrix_world)
    v = abs(bm.calc_volume()) * 1e9; s = sum(f.calc_area() for f in bm.faces) * 1e6
    print("TH %-34s %-34s V %7.1f mm3  S %8.0f mm2  t %.3f mm" % (a[:34], b[:34], v, s, 2 * v / s if s else 0))
