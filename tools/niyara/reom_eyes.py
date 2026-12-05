"""Глаза: простые физичные материалы (склера, прозрачная роговица, радужка в цвет глаз с изображения, зрачок); волосы темнее.
python reom_eyes.py -- src.blend dst.blend"""
import bpy, sys, json, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
S = "/tmp/claude-0/s/704453742176/scratchpad/"; R = "/home/user/ext/CharMorph-db/characters/reom/textures/4K/"
a = sys.argv[sys.argv.index("--") + 1:]
import os
EMI = float(os.environ.get("EMI", 0.5))          # доля собственного свечения: свет на изображении уже учтён в пикселях
D = json.load(open(S + "nw/lm.json")); lm = np.array(D["lm"]); W, H = D["w"], D["h"]
im = np.asarray(Image.open(S + "nw/photo.jpg").convert("RGB")).astype(np.float32) / 255
cols = []
for c, ring in ((468, (469, 470, 471, 472)), (473, (474, 475, 476, 477))):
    cx, cy = lm[c, 0] * W, lm[c, 1] * H; r = np.mean([np.hypot(lm[i, 0] * W - cx, lm[i, 1] * H - cy) for i in ring])
    yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot(xx - cx, yy - cy); m = (d > 0.5 * r) & (d < 0.85 * r) & (np.abs(yy - cy) < 0.45 * r)   # кольцо радужки без зрачка, бликов сверху и век
    cols.append(im[m])
iris = np.array([92.0, 83.0, 56.0]) / 255                 # оливково-серая радужка: замер по исходному кадру (кольцо радужки без зрачка, блика и теней век)
print("цвет радужки (sRGB)", (iris * 255).round())
it = np.asarray(Image.open(R + "Iris_BaseColor_Edit.jpg").convert("RGB").resize((2048, 2048), Image.LANCZOS)).astype(np.float32) / 255
lum = it @ np.array([0.3, 0.59, 0.11]); yy, xx = np.mgrid[0:2048, 0:2048]; rr = np.hypot(xx - 1024, yy - 1024) / 2048
ring = (rr > 0.14) & (rr < 0.36); g = lum / lum[ring].mean()                         # рисунок волокон радужки — из текстуры модели
it2 = np.clip(g[..., None] ** 0.8 * iris[None, None, :], 0, 1)
sm_ = lambda x, a_, b_: np.clip((x - a_) / (b_ - a_), 0, 1) ** 2 * (3 - 2 * np.clip((x - a_) / (b_ - a_), 0, 1))
it2 *= (1 - 0.80 * sm_(rr, 0.335, 0.400))[..., None]            # радиус радужки 6,4 мм, как на изображении                                  # тёмный лимб по краю видимой радужки
it2 *= (0.80 + 0.25 * sm_(rr, 0.13, 0.22))[..., None]                                # у зрачка чуть темнее
it2 *= sm_(rr, 0.112, 0.128)[..., None]                                              # зрачок ≈ 4,3 мм
Image.fromarray((it2 * 255).astype(np.uint8)).save(S + "reom/iris.png")
bpy.ops.wm.open_mainfile(filepath=a[0])
o = bpy.data.objects["cm_reom"]
def mat(name): m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]
m, nt, b = mat("ny_sclera"); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(R + "EyeSclera_BaseColor.jpg")
mx = nt.nodes.new("ShaderNodeMixRGB"); mx.inputs[0].default_value = 0.70; mx.inputs[2].default_value = (0.66, 0.64, 0.62, 1); nt.links.new(tx.outputs[0], mx.inputs[1]); nt.links.new(mx.outputs[0], b.inputs["Base Color"])
op = nt.nodes.new("ShaderNodeTexImage"); op.image = bpy.data.images.load(R + "EyeSclera_Cornea_Opacity.jpg"); op.image.colorspace_settings.name = "Non-Color"
# роговица: прозрачная с бликом
gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.03; tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mc = nt.nodes.new("ShaderNodeMixShader"); fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.376; nt.links.new(fr.outputs[0], mc.inputs[0])
nt.links.new(tr.outputs[0], mc.inputs[1]); nt.links.new(gl.outputs[0], mc.inputs[2])
ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(op.outputs[0], ms.inputs[0]); nt.links.new(mc.outputs[0], ms.inputs[1]); nt.links.new(b.outputs[0], ms.inputs[2])
nt.links.new(ms.outputs[0], nt.nodes["Material Output"].inputs[0]); b.inputs["Roughness"].default_value = 0.25
o.data.materials[0] = m
m, nt, b = mat("ny_iris"); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(S + "reom/iris.png"); nt.links.new(tx.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.4
o.data.materials[1] = m
m, nt, b = mat("ny_pupil"); b.inputs["Base Color"].default_value = (0.002, 0.002, 0.002, 1); b.inputs["Roughness"].default_value = 0.5; o.data.materials[2] = m
# ---- глаза с изображения: радужка, зрачок, блик и тени век переносятся на поверхность глаза в пределах глазной щели
Qc = np.load(S + "reom/Qc.npy"); qi = np.load(S + "reom/Qidx.npy"); Aq, *_ = np.linalg.lstsq(np.c_[Qc, np.ones(len(Qc))], lm[qi, :2], rcond=None); RESq = lm[qi, :2] - np.c_[Qc, np.ones(len(Qc))] @ Aq
def projq(X, sig=0.010):
    out = np.c_[X, np.ones(len(X))] @ Aq; d2 = ((X[:, None, :] - Qc[None]) ** 2).sum(-1); Wt = np.exp(-d2 / (2 * sig * sig)); return out + (Wt @ RESq) / (Wt.sum(1, keepdims=True) + 0.05)
me_ = o.data; uvp = me_.uv_layers.get("eyeproj") or me_.uv_layers.new(name="eyeproj"); cov = np.array([v.co[:] for v in me_.vertices]); ev_ = set()
for p_ in me_.polygons:
    if p_.material_index <= 2: ev_.update(p_.vertices)
ev_ = np.array(sorted(ev_)); uvs = np.zeros((len(cov), 2)); uvs[ev_] = projq(cov[ev_])
for l_ in me_.loops: uvp.data[l_.index].uv = (uvs[l_.vertex_index, 0], 1 - uvs[l_.vertex_index, 1])
me_.uv_layers["UVMap"].active = True; me_.uv_layers["UVMap"].active_render = True
sm_ = bpy.data.materials["ny_sclera"]; nt = sm_.node_tree; out_ = nt.nodes["Material Output"]; prev = out_.inputs[0].links[0].from_socket
uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "eyeproj"
pt = nt.nodes.new("ShaderNodeTexImage"); pt.image = bpy.data.images.load(S + "nw/photo.jpg"); pt.extension = 'EXTEND'; nt.links.new(uvn.outputs[0], pt.inputs[0])
mt = nt.nodes.new("ShaderNodeTexImage"); mt.image = bpy.data.images.load(S + "reom/eyemask.png"); mt.image.colorspace_settings.name = "Non-Color"; mt.extension = 'CLIP'; nt.links.new(uvn.outputs[0], mt.inputs[0])
pb = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(pt.outputs[0], pb.inputs["Base Color"]); nt.links.new(pt.outputs[0], pb.inputs["Emission Color"]); pb.inputs["Emission Strength"].default_value = EMI; pb.inputs["Roughness"].default_value = 0.35; pb.inputs["Specular IOR Level"].default_value = 0.1
bs = nt.nodes.new("ShaderNodeMixRGB"); bs.blend_type = 'MULTIPLY'; bs.inputs[0].default_value = 1.0; bs.inputs[2].default_value = (1 - EMI, 1 - EMI, 1 - EMI, 1); nt.links.new(pt.outputs[0], bs.inputs[1]); nt.links.new(bs.outputs[0], pb.inputs["Base Color"])
mxf = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(mt.outputs[0], mxf.inputs[0]); nt.links.new(prev, mxf.inputs[1]); nt.links.new(pb.outputs[0], mxf.inputs[2]); nt.links.new(mxf.outputs[0], out_.inputs[0])
hm = bpy.data.materials.get("ny_hair")
if hm:
    for n in hm.node_tree.nodes:
        if n.bl_idname == "ShaderNodeMixRGB": n.inputs[1].default_value = (0.012, 0.0085, 0.007, 1)
        if n.bl_idname == "ShaderNodeMapRange": n.inputs[3].default_value = 0.25; n.inputs[4].default_value = 1.25
    hm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.42; hm.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.45
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
