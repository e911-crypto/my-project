"""Шов шеи: цвет головы над швом плавно переходит в тон тела (атрибут neckw: 1 у шва → 0 на 4 см выше), граница не видна.
python neck_blend.py -- in.blend out.blend"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); ZO = E("ZO", 1.559); t = np.clip((C[:, 2] - (ZO + E("Z1", 0.004))) / E("ZW", 0.04), 0, 1); w = 1 - t * t * (3 - 2 * t)
if "neckw" in me.attributes: me.attributes.remove(me.attributes["neckw"])
at = me.attributes.new("neckw", 'FLOAT', 'POINT'); at.data.foreach_set("value", w.astype(np.float32))
tone = [n for n in bpy.data.materials["hunter_skin"].node_tree.nodes if n.type == 'RGB' and n.name == "Color"][0].outputs[0].default_value[:]
m = bpy.data.materials["ny_face"]; nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; inp = b.inputs["Base Color"]
src = inp.links[0].from_socket; atn = nt.nodes.new("ShaderNodeAttribute"); atn.attribute_name = "neckw"; mx = nt.nodes.new("ShaderNodeMixRGB"); mx.name = "neck_mix"
mx.inputs["Color2"].default_value = tone; nt.links.new(atn.outputs["Fac"], mx.inputs["Fac"]); nt.links.new(src, mx.inputs["Color1"]); nt.links.new(mx.outputs["Color"], inp)
print("шея: переход к тону тела %s, вершин в зоне %d" % (np.round(tone[:3], 3), int((w > 0.01).sum())))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
