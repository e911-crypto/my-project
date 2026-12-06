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
    buf = np.empty(N * N * 4, np.float32); tgt.pixels.foreach_get(buf); a = buf.reshape(N, N, 4)[::-1, :, :3].copy(); del buf
    im_ = tx.image; bpy.data.images.remove(tgt); bpy.data.images.remove(im_); me.materials.clear(); bpy.data.materials.remove(m)          # память: запечённые карты не накапливаются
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
_GV3 = np.load(S + "nw/views_G.npy")[3]; _tb3 = lambda v: np.array([v[0], -v[2], v[1]]); _Xg, _Yg = _tb3(_GV3[0]), _tb3(_GV3[1])          # камера кадра 3 (поворот уточнён), а не свободная аффинная: глубина у лица мала, и ухо при экстраполяции уезжало
_rp3 = np.c_[Qc @ _Xg, -(Qc @ _Yg)]; _M3, *_ = np.linalg.lstsq(np.c_[_rp3[near], np.ones(near.sum())], pp3[near], rcond=None); A3 = np.vstack([np.c_[_Xg, -_Yg] @ _M3[:2], _M3[2]]); RES3 = pp3[near] - np.c_[Qc[near], np.ones(near.sum())] @ A3; Qn = Qc[near]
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
base = low + float(os.environ.get("BASEDET", 0.18)) * (base - low)          # мелкий рисунок базовой кожи (шея сзади, плечи) приглушён: на теле кожа гладкая, иначе на спине видна граница «шея — тело»                             # пятнистость базовой кожи приглушена: на изображении кожа ровная
based = np.clip(base * gain, 0, 1)
rg = np.clip((based[..., 0] - based[..., 1] - 0.115) / 0.07, 0, 1)[..., None]            # красные глазницы базовой текстуры → цвет края века
lidc = np.array(photo[band].mean(0)) * np.array([0.80, 0.66, 0.64]); based = based * (1 - rg) + lidc * rg
# губы и розовые веки базовой текстуры вне маски не нужны — остаются под маской лица
_em = (earuv > 0.5) & (mk > 0.85)
if _em.sum() > 200:
    _tone = np.median(photo[_em], axis=0); _w = np.clip(earuv * 1.6, 0, 1)[..., None]; based = based * (1 - _w) + (_tone * 0.94) * _w; print("ухо: ровный тон кожи вне покрытия кадром:", (_tone * 255).round())
res = based * (1 - mk[..., None]) + photo * mk[..., None]
# ухо: целиком с кадра в повороте (камера видит всё ухо); пиксели вне кожи изображения (волосы у края раковины) заменены ближайшей кожей,
# без отбора по повороту поверхности — иначе на складках получались светлые/тёмные «контуры» и тёмные штрихи
_sk = np.load(S + "ref/seg3_skin.npy"); _lb, _n = ndi.label(_sk); _sk = _lb == _lb[nose3[1], nose3[0]]; _sk = ndi.binary_erosion(_sk, iterations=3)
_im = np.asarray(im3).copy(); _ix = ndi.distance_transform_edt(~_sk, return_distances=False, return_indices=True); _im = _im[_ix[0], _ix[1]]
Image.fromarray(_im).save(S + "nw/photo3_fill.jpg", quality=97, subsampling=0)
_p3f = np.clip(lin2s(bake(S + "nw/photo3_fill.jpg", "b_photo3f", False, uvname="proj3")) * g3, 0, 1); _we = np.clip((earuv - 0.55) / 0.25, 0, 1)[..., None]          # только сама раковина: вокруг уха (кожа головы под волосами) — ровная кожа, без кусков фото
res = res * (1 - _we) + _p3f * _we; print("ухо: текстура с кадра в повороте на %.2f %% текстуры лица" % (100 * (_we[..., 0] > 0.5).mean()))
# ================= кадры без волос: кожа всей головы (кроме середины лица, она с анфаса) — попиксельно с них,
# каждый участок — с тех кадров, которые видят его прямее (вес по углу и видимости, плавное смешение, тон приведён к анфасу)
if os.path.exists(S + "ref3/cams.json") and not os.environ.get("NOBALD"):
    CB = json.load(open(S + "ref3/cams.json")); accC = np.zeros((N, N, 3), np.float32); accW = np.zeros((N, N), np.float32); mk_keep = ndi.gaussian_filter(np.clip((mk_front - 0.55) / 0.4, 0, 1) * np.clip((mk_front - 0.55) / 0.4, 0, 1), N / 90.0)          # широкий плавный переход «лицо с анфаса ↔ кожа с кадров без волос» (без шва по линии волос)
    ORDER = [k for k in ("b4panelA_0", "b34L", "bprofR", "b4panelA_3", "bprofL", "bbelow1", "bbelow2", "b3panel_1") if k in CB]; earX = np.clip((earuv - 0.2) / 0.2, 0, 1)
    for bn in ORDER:
        cb = CB[bn]
        Xb, Yb, Zb = np.array(cb["X"]), np.array(cb["Y"]), np.array(cb["Z"]); ub = (co @ Xb * cb["s"] + cb["tx"]) / cb["w"]; vb = (-(co @ Yb) * cb["s"] + cb["ty"]) / cb["h"]
        lay = me.uv_layers.get("pb") or me.uv_layers.new(name="pb")
        for l in me.loops: lay.data[l.index].uv = (ub[l.vertex_index], 1 - vb[l.vertex_index])
        me.uv_layers["UVMap"].active = True; me.uv_layers["UVMap"].active_render = True
        vb_ = me.color_attributes.get("visb") or me.color_attributes.new("visb", 'FLOAT_COLOR', 'POINT'); zvb = Vector(Zb)
        for v in me.vertices:
            f_ = 0.0 if bvf.ray_cast(v.co + zvb * 0.0015, zvb)[0] is not None else 1.0; vb_.data[v.index].color = (f_, f_, f_, 1.0)
        pr_ = np.load(S + "ref3/seg_%s_prob.npy" % bn).astype(np.float32); skb = (pr_[2] + pr_[3]) > 0.5; skb = ndi.binary_erosion(skb, iterations=max(2, int(0.004 * cb["w"])))
        mb_ = np.clip(ndi.gaussian_filter(skb.astype(np.float32), 0.004 * cb["w"]) * 1.3 - 0.15, 0, 1); Image.fromarray((np.stack([mb_] * 3, -1) * 255).astype(np.uint8)).save(S + "reom/_mb.png")
        imb = np.asarray(Image.open(S + "ref3/%s.png" % bn).convert("RGB")); ixb = ndi.distance_transform_edt(~skb, return_distances=False, return_indices=True); Image.fromarray(imb[ixb[0], ixb[1]]).save(S + "reom/_pb.jpg", quality=96)
        ph_ = lin2s(bake(S + "reom/_pb.jpg", "b_pb_" + bn, False, uvname="pb")); wb_ = np.clip(lin2s(bake(S + "reom/_mb.png", "b_mb_" + bn, True, uvname="pb", zdir=Zb, rng_=(0.25, 0.8), vis="visb"))[..., 0], 0, 1)
        wb_ = wb_ * (1 - earX)                                  # ухо — не с этих кадров (его форма у модели другая: проекция ложится мимо)
        # тон: плавное поле поправки (освещение на снимках разное) — по перекрытию с уже собранной кожей (лицо с анфаса + предыдущие кадры)
        ref_ = np.where((accW > 0.05)[..., None], accC / np.maximum(accW, 1e-4)[..., None], res); rel = ((wb_ > 0.5) & ((mk > 0.9) | (accW > 0.3))).astype(np.float32)
        sg = N / 40.0
        if rel.sum() > 500:
            g0 = np.median(ref_[rel > 0], 0) / np.maximum(np.median(ph_[rel > 0], 0), 1e-3)
            num = np.stack([ndi.gaussian_filter(ref_[..., k] * rel, sg) for k in range(3)], -1); den = np.stack([ndi.gaussian_filter(ph_[..., k] * rel, sg) for k in range(3)], -1); cw = ndi.gaussian_filter(rel, sg)[..., None]
            gfield = np.where(cw > 0.02, num / np.maximum(den, 1e-4), g0); gfield = np.clip(gfield, g0 * 0.8, g0 * 1.25); ph_ = np.clip(ph_ * gfield, 0, 1); gb = g0
        else: gb = np.ones(3)
        wb_ = ndi.gaussian_filter(wb_, 6.0); accC += ph_ * (wb_ ** 3)[..., None]; accW += wb_ ** 3; print("кадр без волос %s: покрывает %.1f %% текстуры головы; тон ×%s" % (bn, 100 * (wb_ > 0.5).mean(), np.round(gb, 2)))
    bald = accC / np.maximum(accW, 1e-4)[..., None]; covb = np.clip(accW ** (1 / 3) * 1.6, 0, 1) * (1 - mk_keep)
    covb = ndi.gaussian_filter(covb, 8.0); res = res * (1 - covb[..., None]) + bald * covb[..., None]; mk = np.maximum(mk, covb)
    print("кожа головы с кадров без волос: %.1f %% текстуры" % (100 * (covb > 0.5).mean()))
Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(S + "reom/face_albedo.png")
Image.fromarray((mk * 255).astype(np.uint8)).save(S + "reom/face_mask_uv.png")
for part in ("Torso", "Arms", "Legs"):
    b = np.asarray(Image.open(R + "4K/LightSkin_%s_BaseColor.jpg" % part).convert("RGB")).astype(np.float32) / 255
    Image.fromarray((np.clip(b * gain, 0, 1) * 255).astype(np.uint8)).save(S + "reom/%s_albedo.jpg" % part.lower(), quality=95)
json.dump({"gain": gain.tolist()}, open(S + "reom/tone.json", "w"))
Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024)).save(S + "reom/face_albedo_prev.png")
