"""Материал лица как у тела: итоговый цвет T (прежняя текстура → фото по весу pw → тон тела у шеи по neckw) идёт и в основу (×0,3),
и в свечение (как в материале тела) — шов шеи и тон лица совпадают. python face_mat_fix.py -- in.blend out.blend  env: GR GG GB — яркость фото"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False)
m = bpy.data.materials["ny_face"]; nt = m.node_tree; n = nt.nodes; L = nt.links
b = n["Principled BSDF"]; mx = n["Mix (Legacy)"]; m1 = n["Mix (Legacy).001"]; pm = n["photo_mix"]; nm_ = n["neck_mix"]; g = n["Mix (Legacy).003"]
for l in list(L):
    if l.to_node in (pm, mx, b) and l.to_socket.name in ("Color1", "Base Color", "Emission Color"): L.remove(l)
L.new(m1.outputs["Color"], pm.inputs["Color1"])                 # прежняя текстура (в «пространстве T»)
L.new(nm_.outputs["Color"], mx.inputs["Color1"]); L.new(mx.outputs["Color"], b.inputs["Base Color"]); L.new(nm_.outputs["Color"], b.inputs["Emission Color"])
g.inputs["Color2"].default_value = (E("GR", 0.8), E("GG", 0.8), E("GB", 0.8), 1)
tone = [x for x in bpy.data.materials["hunter_skin"].node_tree.nodes if x.type == 'RGB' and x.name == "Color"][0].outputs[0].default_value[:]
nm_.inputs["Color2"].default_value = tone
print("материал лица: фото и шея — в основе и свечении; яркость фото %s" % ([E("GR", 0.8), E("GG", 0.8), E("GB", 0.8)]))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
