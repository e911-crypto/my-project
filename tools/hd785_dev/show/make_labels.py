"""Надписи, таблички, наклейки для игры — все, из полной сцены, без общего упрощения: python3 make_labels.py <show_vNN.blend (кузов опущен)> <папка GLB>
Части: labels (рама, облицовка, агрегаты), labels_body (кузов, от оси шарнира), labels_door (левая дверь, от оси петель). Салонные надписи (int_*) — в части cabin.
Отдельно, потому что толщина печати 0…0,1 мм: общий допуск стирал её (замечание заказчика «все надписи пропали», 24.12.2026)."""
import bpy, os, sys, json
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lite_mesh as LM
import glb_write as GW
from paint_lib import apply as paint, COLL
src, out = sys.argv[1:3]; bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(src) as (s, d): d.objects = [n for n in s.objects if LM.FINE.search(n) and not n.startswith("int_")]
C = bpy.data.collections.new("labels")
for o in d.objects:
    if o is not None and o.type == "MESH" and not o.hide_render: C.objects.link(o)
bpy.context.scene.collection.children.link(C); bpy.context.view_layer.update(); L = list(C.objects); cen = lambda o: sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8
for o in L: COLL[o.name] = "exterior"
meta = json.load(open(os.path.join(out, "hd785_v2_meta.json"))); G2B = lambda v: Vector((v[0], -v[2], v[1])); paint(bpy, L); a, b = LM.run(L, 0.0025, 0.02); print("надписей %d, треугольников %.2f → %.2f млн" % (len(L), a / 1e6, b / 1e6)); g = {"labels": [], "labels_body": [], "labels_door": []}
for o in L:
    c = cen(o); g["labels_body" if "U0100-044001" in o.name and abs(c.x) > 2.5 and c.z > 3.6 else "labels_door" if o.name.startswith("cab_mark_komatsu") and c.x > 2.6 else "labels"].append(o)
for k, org in (("labels", (0, 0, 0)), ("labels_body", meta["piv"]), ("labels_door", meta["door"])):
    n, m = GW.write(g[k], Matrix.Translation(-G2B(org)), os.path.join(out, "hd785_v2_%s.glb" % k), "v2_" + k); print(k, "деталей", len(g[k]), "треуг.", n, "материалов", m)
