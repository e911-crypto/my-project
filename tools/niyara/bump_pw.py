"""Рельеф исходной кожи (карта высот в старой развёртке) — только вне зоны фото: сила рельефа × (1 − pw). В зоне фото поры и складки уже
есть на самом фото, а старая карта на перестроенных веках растянута (полосы). python bump_pw.py -- in.blend out.blend"""
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False)
m = bpy.data.materials["ny_face"]; nt = m.node_tree; bp = [n for n in nt.nodes if n.type == 'BUMP'][0]
s0 = bp.inputs["Strength"].default_value
at = [n for n in nt.nodes if n.type == 'ATTRIBUTE' and n.attribute_name == "pw"][0]
sb = nt.nodes.new("ShaderNodeMath"); sb.operation = 'SUBTRACT'; sb.inputs[0].default_value = 1.0; nt.links.new(at.outputs["Fac"], sb.inputs[1])
mu = nt.nodes.new("ShaderNodeMath"); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = s0; nt.links.new(sb.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], bp.inputs["Strength"])
print("рельеф: сила %.3f × (1 − pw)" % s0); bpy.ops.wm.save_as_mainfile(filepath=a[1])
