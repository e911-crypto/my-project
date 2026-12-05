"""Текстура лица: изображение запекается в развёртку головы модели через проекцию анфас; маска — плавный край, только
обращённые к зрителю поверхности; под маской — кожа модели, приведённая к тону кожи с изображения. Тот же тон — телу."""
import bpy, json, os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
S = "/tmp/claude-0/s/704453742176/scratchpad/"; R = "/home/user/ext/CharMorph-db/characters/reom/textures/"; N = 4096
bpy.ops.wm.open_mainfile(filepath=S + os.environ.get("SRC", "reom/fit.blend"))
o = bpy.data.objects["cm_reom"]
D = json.load(open(S + "nw/lm.json")); lm = np.array(D["lm"]); P = np.load(S + "reom/P478.npy")
Qc = np.load(S + "reom/Qc.npy"); qi = np.load(S + "reom/Qidx.npy")       # точки поверхности модели, соответствующие точкам разметки
A, *_ = np.linalg.lstsq(np.c_[Qc, np.ones(len(Qc))], lm[qi, :2], rcond=None)
RES = lm[qi, :2] - np.c_[Qc, np.ones(len(Qc))] @ A
mmpx = np.linalg.norm(Qc[list(qi).index(263)] - Qc[list(qi).index(33)]) / np.linalg.norm((lm[263, :2] - lm[33, :2]) * [D["w"], D["h"]])
print("проекция изображения: аффинная часть даёт остаток %.2f мм (p90 %.2f мм) — он снимается гладкой поправкой по точкам разметки" % (np.linalg.norm(RES * [D["w"], D["h"]], axis=1).mean() * mmpx * 1e3, np.percentile(np.linalg.norm(RES * [D["w"], D["h"]], axis=1), 90) * mmpx * 1e3))
def proj(X, sig=0.010):
    out = np.c_[X, np.ones(len(X))] @ A
    for a_ in range(0, len(X), 3000):
        d2 = ((X[a_:a_ + 3000, None, :] - Qc[None]) ** 2).sum(-1); Wt = np.exp(-d2 / (2 * sig * sig)); out[a_:a_ + 3000] += (Wt @ RES) / (Wt.sum(1, keepdims=True) + 0.05)
    return out
chk = proj(Qc) - lm[qi, :2]; print("после поправки: точки разметки изображения ложатся на свои точки модели с ошибкой %.2f мм (макс %.2f мм)" % (np.linalg.norm(chk * [D["w"], D["h"]], axis=1).mean() * mmpx * 1e3, np.linalg.norm(chk * [D["w"], D["h"]], axis=1).max() * mmpx * 1e3))
# копия: только грани лица, сглаживание применено
c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); bpy.context.view_layer.objects.active = c
import bmesh
bm = bmesh.new(); bm.from_mesh(c.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != 3], context='FACES'); bm.to_mesh(c.data); bm.free()
bpy.ops.object.modifier_apply(modifier="sub")
me = c.data; pj = me.uv_layers.new(name="proj")
co = np.array([v.co[:] for v in me.vertices]); uv = proj(co)
for l in me.loops: pj.data[l.index].uv = (uv[l.vertex_index, 0], 1 - uv[l.vertex_index, 1])
me.uv_layers["UVMap"].active = True; me.uv_layers["UVMap"].active_render = True
def bake(img_path, name, facing):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(em.outputs[0], out.inputs[0])
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "proj"; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(img_path); tx.extension = 'CLIP'
    nt.links.new(uvn.outputs[0], tx.inputs[0])
    if facing:
        g = nt.nodes.new("ShaderNodeNewGeometry"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["True Normal"], sx.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value = -0.12; mr.inputs[2].default_value = -0.5; mr.inputs[3].default_value = 0; mr.inputs[4].default_value = 1
        nt.links.new(sx.outputs[1], mr.inputs[0]); mu = nt.nodes.new("ShaderNodeMixRGB"); mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1
        nt.links.new(tx.outputs[0], mu.inputs[1]); nt.links.new(mr.outputs[0], mu.inputs[2]); nt.links.new(mu.outputs[0], em.inputs[0])
    else: nt.links.new(tx.outputs[0], em.inputs[0])
    tgt = bpy.data.images.new(name, N, N, alpha=False, float_buffer=True); tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = tgt; nt.nodes.active = tn
    me.materials.clear(); me.materials.append(m)
    for p in me.polygons: p.material_index = 0
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4; sc.render.bake.margin = 8
    bpy.ops.object.bake(type='EMIT')
    a = np.array(tgt.pixels[:], np.float32).reshape(N, N, 4)[::-1, :, :3]
    return a
lin2s = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
photo = lin2s(bake(S + "nw/photo.jpg", "b_photo", False))
Image.open(S + "reom/mask.png").convert("RGB").save(S + "reom/mask_rgb.png")
mk = bake(S + "reom/mask_rgb.png", "b_mask", True); mk = lin2s(mk)[..., 0]
mk = np.clip(mk, 0, 1); mk = mk * mk * (3 - 2 * mk)
base = np.asarray(Image.open(R + "8K/LightSkin_Face_BaseColor.jpg").convert("RGB").resize((N, N), Image.LANCZOS)).astype(np.float32) / 255
band = (mk > 0.25) & (mk < 0.97)
gain = photo[band].mean(0) / base[band].mean(0); print("тон: усиление по каналам", gain.round(3), "точек", band.sum())
# тон базовой кожи: общий коэффициент + мягкая поправка по низким частотам вблизи лица (без пятен на переходе)
from scipy import ndimage as ndi
low = np.stack([ndi.gaussian_filter(base[..., k], 24) for k in range(3)], -1)
base = low + 0.45 * (base - low)                             # пятнистость базовой кожи приглушена: на изображении кожа ровная
based = np.clip(base * gain, 0, 1)
rg = np.clip((based[..., 0] - based[..., 1] - 0.115) / 0.07, 0, 1)[..., None]            # красные глазницы базовой текстуры → цвет края века
lidc = np.array(photo[band].mean(0)) * np.array([0.80, 0.66, 0.64]); based = based * (1 - rg) + lidc * rg
# губы и розовые веки базовой текстуры вне маски не нужны — остаются под маской лица
res = based * (1 - mk[..., None]) + photo * mk[..., None]
Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(S + "reom/face_albedo.png")
Image.fromarray((mk * 255).astype(np.uint8)).save(S + "reom/face_mask_uv.png")
for part in ("Torso", "Arms", "Legs"):
    b = np.asarray(Image.open(R + "4K/LightSkin_%s_BaseColor.jpg" % part).convert("RGB")).astype(np.float32) / 255
    Image.fromarray((np.clip(b * gain, 0, 1) * 255).astype(np.uint8)).save(S + "reom/%s_albedo.jpg" % part.lower(), quality=95)
json.dump({"gain": gain.tolist()}, open(S + "reom/tone.json", "w"))
Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024)).save(S + "reom/face_albedo_prev.png")
