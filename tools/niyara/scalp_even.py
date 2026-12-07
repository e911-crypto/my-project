"""Темя ровное: выше линии лба кожа — размытая прежняя текстура (без пробора и пятен), плавный переход (атрибут scalp).
python scalp_even.py -- in.blend out.blend   env: SIG (px), ZOFF (м — где начинается переход относительно верха фото-зоны), ZW"""
import bpy, sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data; N = len(me.vertices)
nt = bpy.data.materials["ny_face"].node_tree; n = nt.nodes; L = nt.links
oldimg = [x.image for x in n if x.type == 'TEX_IMAGE' and x.image and x.image.name.startswith("head_merged")][0]
src = bpy.path.abspath(oldimg.filepath); dst = src.replace(".png", "_scalp.png")
im = np.asarray(Image.open(src).convert("RGB")).astype(np.float32); sg = E("SIG", 60)
bl = np.stack([ndi.gaussian_filter(im[..., c], sg) for c in range(3)], -1); Image.fromarray(np.clip(bl, 0, 255).astype(np.uint8)).save(dst)
C = np.array([v.co[:] for v in me.vertices]); pw = np.zeros(N, np.float32); me.attributes["pw"].data.foreach_get("value", pw)
fr = (pw > 0.5) & (np.abs(C[:, 0]) < 0.03) & (C[:, 1] < 0.0); zh = C[fr, 2].max() + E("ZOFF", -0.012)
t = np.clip((C[:, 2] - zh) / E("ZW", 0.025), 0, 1); w = t * t * (3 - 2 * t) * (C[:, 2] > 1.5)
if "scalp" in me.attributes: me.attributes.remove(me.attributes["scalp"])
at = me.attributes.new("scalp", 'FLOAT', 'POINT'); at.data.foreach_set("value", w.astype(np.float32))
uvn = n.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"; tx = n.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(dst); L.new(uvn.outputs["UV"], tx.inputs["Vector"])
mul = [x for x in n if x.type == 'MIX_RGB' and x.blend_type == 'MULTIPLY' and x.outputs["Color"].links and x.outputs["Color"].links[0].to_node.name in ("mirror_mix", "photo_mix") and not x.inputs["Color2"].is_linked][0]
k = n.new("ShaderNodeMixRGB"); k.blend_type = 'MULTIPLY'; k.inputs["Fac"].default_value = 1; k.inputs["Color2"].default_value = mul.inputs["Color2"].default_value; L.new(tx.outputs["Color"], k.inputs["Color1"])
pm = n["photo_mix"]; nm_ = n["neck_mix"]; aw = n.new("ShaderNodeAttribute"); aw.attribute_name = "scalp"; mx = n.new("ShaderNodeMixRGB"); mx.name = "scalp_mix"
L.new(aw.outputs["Fac"], mx.inputs["Fac"]); L.new(pm.outputs["Color"], mx.inputs["Color1"]); L.new(k.outputs["Color"], mx.inputs["Color2"]); L.new(mx.outputs["Color"], nm_.inputs["Color1"])
print("темя: переход от z %.3f, вершин %d" % (zh, int((w > 0.5).sum())))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
