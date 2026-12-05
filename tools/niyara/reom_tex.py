import os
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
import sys as _s; _s.path.insert(0, S + "work"); import reomlib as _RL        # ухо: анфас на него не проецируется (там на изображении волосы) — только кадр в повороте или базовая кожа
_e = np.zeros(len(c.data.vertices))
for _n, (_i, _w) in _RL.weights().items():
    if _n.startswith("DEF-ear"): _e[_i] += _w
_ea = c.data.color_attributes.new("earw", 'FLOAT_COLOR', 'POINT')
for _k, _d in enumerate(_ea.data): _d.color = (min(1.0, float(_e[_k])),) * 3 + (1.0,)
bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); bpy.context.view_layer.objects.active = c
import bmesh
bm = bmesh.new(); bm.from_mesh(c.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != 3], context='FACES'); bm.to_mesh(c.data); bm.free()
bpy.ops.object.modifier_apply(modifier="sub")
me = c.data; pj = me.uv_layers.new(name="proj")
co = np.array([v.co[:] for v in me.vertices]); uv = proj(co)
for l in me.loops: pj.data[l.index].uv = (uv[l.vertex_index, 0], 1 - uv[l.vertex_index, 1])
me.uv_layers["UVMap"].active = True; me.uv_layers["UVMap"].active_render = True
def bake(img_path, name, facing, uvname="proj", zdir=None, rng_=(0.2, 0.6), vis=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(em.outputs[0], out.inputs[0])
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = uvname; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(img_path); tx.extension = 'CLIP'
    nt.links.new(uvn.outputs[0], tx.inputs[0])
    if facing and zdir is not None:                              # множитель «поверхность обращена к камере кадра» (+ видимость из камеры)
        g = nt.nodes.new("ShaderNodeNewGeometry"); dp = nt.nodes.new("ShaderNodeVectorMath"); dp.operation = 'DOT_PRODUCT'; dp.inputs[1].default_value = tuple(zdir); nt.links.new(g.outputs["True Normal"], dp.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value = rng_[0]; mr.inputs[2].default_value = rng_[1]; mr.inputs[3].default_value = 0; mr.inputs[4].default_value = 1
        nt.links.new(dp.outputs["Value"], mr.inputs[0]); mu = nt.nodes.new("ShaderNodeMixRGB"); mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1
        nt.links.new(tx.outputs[0], mu.inputs[1]); nt.links.new(mr.outputs[0], mu.inputs[2]); last = mu.outputs[0]
        if vis:
            at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = vis; m2 = nt.nodes.new("ShaderNodeMixRGB"); m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1
            nt.links.new(last, m2.inputs[1]); nt.links.new(at.outputs["Color"], m2.inputs[2]); last = m2.outputs[0]
        nt.links.new(last, em.inputs[0])
    elif facing:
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
Image.new("RGB", (8, 8), (255, 255, 255)).save(S + "reom/_white.png")
earuv = np.clip(lin2s(bake(S + "reom/_white.png", "b_ear", True, zdir=(0.0, -1.0, 0.0), rng_=(-3.0, -2.0), vis="earw"))[..., 0], 0, 1); mk = mk * (1 - np.clip(earuv * 1.6, 0, 1)); print("ухо: доля текстуры лица, закрытая от анфаса: %.2f %%" % (100 * (earuv > 0.3).mean()))
# ================= кадр в повороте: боковая часть лица и ухо — попиксельно с него
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
L3 = json.load(open(S + "ref/landmarks.json"))["face3.png"]; lm3 = np.array(L3["lm"])[:, :2]; W3, H3 = L3["w"] * 4, L3["h"] * 4
im3 = Image.open(S + "ref/face3.png").convert("RGB").resize((W3, H3), Image.LANCZOS); im3.save(S + "nw/photo3.jpg", quality=97, subsampling=0)
pp3 = lm3[qi]; left = P[qi, 0] < P[1, 0]; wl = np.abs(pp3[left, 0] - lm3[1, 0]).mean(); wr = np.abs(pp3[~left, 0] - lm3[1, 0]).mean(); near = left if wl > wr else ~left
A3, *_ = np.linalg.lstsq(np.c_[Qc[near], np.ones(near.sum())], pp3[near], rcond=None); RES3 = pp3[near] - np.c_[Qc[near], np.ones(near.sum())] @ A3; Qn = Qc[near]
print("кадр в повороте: аффинная привязка по ближней половине лица — остаток %.2f мм, снимается гладкой поправкой" % (np.linalg.norm(RES3 * [W3, H3], axis=1).mean() * mmpx * 4 / 4 * 1e3 * (D["w"] / W3) * 4))
def proj3(X, sig=0.012):
    out = np.c_[X, np.ones(len(X))] @ A3
    for a_ in range(0, len(X), 3000):
        d2 = ((X[a_:a_ + 3000, None, :] - Qn[None]) ** 2).sum(-1); Wt = np.exp(-d2 / (2 * sig * sig)); out[a_:a_ + 3000] += (Wt @ RES3) / (Wt.sum(1, keepdims=True) + 0.05)
    return out
pj3 = me.uv_layers.new(name="proj3"); uv3 = proj3(co)
for l in me.loops: pj3.data[l.index].uv = (uv3[l.vertex_index, 0], 1 - uv3[l.vertex_index, 1])
me.uv_layers["UVMap"].active = True; me.uv_layers["UVMap"].active_render = True
GV = np.load(S + "nw/views_G.npy"); tb = lambda v: np.array([v[0], -v[2], v[1]]); Z0, Z3 = tb(GV[0][2]), tb(GV[3][2])
# видимость из камеры кадра 3 (нос и щёки заслоняют дальнюю сторону)
dgx = bpy.context.evaluated_depsgraph_get(); fullm = o.evaluated_get(dgx).to_mesh(); fullm.calc_loop_triangles()
bvf = BVHTree.FromPolygons([v.co[:] for v in fullm.vertices], [t.vertices[:] for t in fullm.loop_triangles]); zv = Vector(Z3)
va = me.color_attributes.new("vis3", 'FLOAT_COLOR', 'POINT'); nvis = 0; sgn3 = -1.0 if (wl > wr) else 1.0
for v in me.vertices:
    hit = bvf.ray_cast(v.co + zv * 0.0015, zv)[0]; f_ = 0.0 if hit is not None else 1.0
    lat_ = min(1.0, max(0.0, (sgn3 * (v.co.x - P[1, 0]) - float(os.environ.get('LAT0', 0.048))) / float(os.environ.get('LATW', 0.016)))); f_ *= lat_ * lat_ * (3 - 2 * lat_)          # кадр в повороте — только боковая часть лица (за наружным углом глаза), центр лица — чистый анфас
    va.data[v.index].color = (f_, f_, f_, 1.0); nvis += f_ > 0.5
print("кадр в повороте: вершин лица, видимых из его камеры: %d из %d" % (nvis, len(me.vertices)))
sk3 = np.load(S + "ref/seg3_skin.npy"); lab3, n3 = ndi.label(sk3); nose3 = (lm3[1] * [W3, H3]).astype(int); sk3 = lab3 == lab3[nose3[1], nose3[0]]
chin3 = int(lm3[152, 1] * H3); ramp3 = np.clip((chin3 + 0.035 * H3 - np.arange(H3)) / (0.06 * H3), 0, 1)[:, None]      # ниже подбородка маска плавно сходит на нет (без шва на шее)
sk3 = ndi.binary_erosion(sk3, iterations=5); m3img = np.clip(ndi.gaussian_filter(sk3.astype(np.float32), 5) * 1.25 - 0.125, 0, 1) * ramp3 * ramp3 * (3 - 2 * ramp3)
Image.fromarray((np.stack([m3img] * 3, -1) * 255).astype(np.uint8)).save(S + "reom/mask3_rgb.png")
photo3 = lin2s(bake(S + "nw/photo3.jpg", "b_photo3", False, uvname="proj3"))
mk3 = lin2s(bake(S + "reom/mask3_rgb.png", "b_mask3", True, uvname="proj3", zdir=Z3, rng_=(0.18, 0.55), vis="vis3"))[..., 0]; mk3 = np.clip(mk3, 0, 1)
white = S + "reom/_white.png"; Image.new("RGB", (8, 8), (255, 255, 255)).save(white)
nz0 = lin2s(bake(white, "b_nz0", True, zdir=Z0, rng_=(0.0, 1.0)))[..., 0]; nz3 = lin2s(bake(white, "b_nz3", True, zdir=Z3, rng_=(0.0, 1.0)))[..., 0]
ov = (mk > 0.6) & (mk3 > 0.6); g3 = photo[ov].mean(0) / np.maximum(photo3[ov].mean(0), 1e-3); photo3 = np.clip(photo3 * g3, 0, 1); print("тон кадра в повороте приведён к анфасу: ×", g3.round(3), "; общих точек", int(ov.sum()))
pref3 = np.clip((nz3 - nz0 - 0.02) / 0.22, 0, 1); pref3 = pref3 * pref3 * (3 - 2 * pref3)          # кадр в повороте — только там, где поверхность обращена к его камере заметно сильнее, чем к анфасу
frac3 = mk3 * pref3 / (mk * (1 - pref3) + mk3 * pref3 + 1e-4)
photo_front = photo.copy(); cov = np.maximum(mk, mk3); photo = photo * (1 - frac3[..., None]) + photo3 * frac3[..., None]; mk_front = mk.copy(); mk = cov
print("доля текстуры лица с кадра в повороте: %.1f %% (из покрытых изображениями точек)" % (100 * (frac3[cov > 0.5] > 0.5).mean()))
base = np.asarray(Image.open(R + "8K/LightSkin_Face_BaseColor.jpg").convert("RGB").resize((N, N), Image.LANCZOS)).astype(np.float32) / 255
band = (mk_front > 0.25) & (mk_front < 0.97)
inner = mk_front > 0.97; gain = np.median(photo_front[inner], axis=0) / np.median(base[inner], axis=0)          # тон базовой кожи — по середине лица (не по краю у волос); print("тон базовой кожи: усиление по каналам", gain.round(3))
# тон базовой кожи: общий коэффициент + мягкая поправка по низким частотам вблизи лица (без пятен на переходе)
from scipy import ndimage as ndi
low = np.stack([ndi.gaussian_filter(base[..., k], 24) for k in range(3)], -1)
base = low + 0.45 * (base - low)                             # пятнистость базовой кожи приглушена: на изображении кожа ровная
based = np.clip(base * gain, 0, 1)
rg = np.clip((based[..., 0] - based[..., 1] - 0.115) / 0.07, 0, 1)[..., None]            # красные глазницы базовой текстуры → цвет края века
lidc = np.array(photo[band].mean(0)) * np.array([0.80, 0.66, 0.64]); based = based * (1 - rg) + lidc * rg
# губы и розовые веки базовой текстуры вне маски не нужны — остаются под маской лица
_em = (earuv > 0.5) & (mk > 0.85)
if _em.sum() > 200:
    _tone = np.median(photo[_em], axis=0); _w = np.clip(earuv * 1.6, 0, 1)[..., None]; based = based * (1 - _w) + (_tone * 0.94) * _w; print("ухо: ровный тон кожи вне покрытия кадром:", (_tone * 255).round())
res = based * (1 - mk[..., None]) + photo * mk[..., None]
Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(S + "reom/face_albedo.png")
Image.fromarray((mk * 255).astype(np.uint8)).save(S + "reom/face_mask_uv.png")
for part in ("Torso", "Arms", "Legs"):
    b = np.asarray(Image.open(R + "4K/LightSkin_%s_BaseColor.jpg" % part).convert("RGB")).astype(np.float32) / 255
    Image.fromarray((np.clip(b * gain, 0, 1) * 255).astype(np.uint8)).save(S + "reom/%s_albedo.jpg" % part.lower(), quality=95)
json.dump({"gain": gain.tolist()}, open(S + "reom/tone.json", "w"))
Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024)).save(S + "reom/face_albedo_prev.png")
