"""Один тон кожи на всей модели — как на фото: прежняя текстура головы и тон тела умножаются на коэффициенты (линейные),
чтобы на границе с лицом с фото цвет совпадал. python tone_unify.py -- in.blend out.blend  env: KR KG KB"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); K = (E("KR", 1), E("KG", 1), E("KB", 1))
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False)
nt = bpy.data.materials["ny_face"].node_tree; m1 = nt.nodes["Mix (Legacy).001"]; pm = nt.nodes["photo_mix"]
mul = nt.nodes.new("ShaderNodeMixRGB"); mul.blend_type = 'MULTIPLY'; mul.inputs["Fac"].default_value = 1; mul.inputs["Color2"].default_value = (*K, 1)
nt.links.new(m1.outputs["Color"], mul.inputs["Color1"]); nt.links.new(mul.outputs["Color"], pm.inputs["Color1"])
rgb = [x for x in bpy.data.materials["hunter_skin"].node_tree.nodes if x.type == 'RGB' and x.name == "Color"][0]; c = rgb.outputs[0].default_value
rgb.outputs[0].default_value = (c[0] * K[0], c[1] * K[1], c[2] * K[2], 1); nt.nodes["neck_mix"].inputs["Color2"].default_value = rgb.outputs[0].default_value
print("тон кожи ×%s → тело %s" % (K, [round(x, 3) for x in rgb.outputs[0].default_value[:3]]))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
