"""Кожа тела «Female hunter» тем же материалом, что наша кожа (копия ny_torso: тот же свет/SSS/свечение), вместо текстуры — тон
нашей кожи (медиана текстуры торса) и мелкие поры; лицо и стопы — наши текстуры. python hunter_skin.py -- in.blend out.blend"""
import bpy, sys, os, numpy as np
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=S + a[0])
t = np.asarray(Image.open(S + "reom/torso_albedo_uni.png").convert("RGB").resize((512, 512))).astype(np.float32) / 255; m = t.mean(-1) > 0.15
srgb = np.median(t[m], 0); lin = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
mat = bpy.data.materials["ny_torso"].copy(); mat.name = "hunter_skin"; nt = mat.node_tree
for n in list(nt.nodes):
    if n.type == 'TEX_IMAGE':
        isC = "ChannelPack" not in n.image.name; rgb = nt.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value = (*lin, 1) if isC else (0.5, 0.5, 0.5, 1)
        for l in list(n.outputs["Color"].links): nt.links.new(rgb.outputs[0], l.to_socket)
        nt.nodes.remove(n); continue
    if n.type == 'ATTRIBUTE' and n.attribute_name in ("ao", "cmask"):          # у нового тела этих слоёв нет: ao → 1, cmask → 0
        v = nt.nodes.new("ShaderNodeValue"); v.outputs[0].default_value = 1.0 if n.attribute_name == "ao" else 0.0
        for out in n.outputs:
            for l in list(out.links): nt.links.new(v.outputs[0], l.to_socket)
        nt.nodes.remove(n); continue
b = nt.nodes["Principled BSDF"]
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1200.0; nz.inputs["Detail"].default_value = 4.0
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = E("PORE", 0.08); bp.inputs["Distance"].default_value = 0.0003; nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
if not b.inputs["Normal"].is_linked: nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
bo = bpy.data.objects["body_hunter"]; me = bo.data
for i, mm in enumerate(me.materials):
    if mm and mm.name in ("UV_test", "Skin mat", "hunter_skin"): me.materials[i] = mat
print("тон кожи тела (sRGB):", np.round(srgb * 255), "; материал как у нашей кожи")
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
