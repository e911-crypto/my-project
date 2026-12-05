"""Низ носа: чистая поверхность в тон кожи + чёткие ноздри. Фото снято сверху, низа носа на нём нет (текстура там растянута),
поэтому на эту зону кладётся накладка nose_base с плавным переходом в фототекстуру. figure_new.blend -> figure_new.blend"""
import bpy, math, os, cv2, numpy as np
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "nw/figure_new.blend")
for o in [o for o in bpy.data.objects if o.name.startswith("nose_base")]: bpy.data.objects.remove(o)
f = bpy.data.objects["face"]
dg = bpy.context.evaluated_depsgraph_get(); ev = f.evaluated_get(dg); me = ev.to_mesh()
co = np.array([ev.matrix_world @ v.co for v in me.vertices]); no = np.array([v.normal[:] for v in me.vertices])
uvl = me.uv_layers[0]; uv = np.zeros((len(co), 2))
for lp in me.loops: uv[lp.vertex_index] = uvl.data[lp.index].uv
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
cdir = np.array([0.03, -0.98, 0.19]); cdir /= np.linalg.norm(cdir); vis = no @ cdir          # насколько поверхность видна на фото
mid = np.abs(co[:, 0]) < 0.004; tip = co[np.where(mid)[0][np.argmin(co[mid, 1])]]
box0 = (np.abs(co[:, 0]) < 0.03) & (co[:, 2] < tip[2] - 0.004) & (co[:, 2] > tip[2] - 0.016) & (co[:, 1] < tip[1] + 0.02) & (no[:, 2] < -0.3)
x0 = 0.5 * (co[box0, 0].min() + co[box0, 0].max())
X = co[:, 0] - x0; Y = co[:, 1] - tip[1]; Z = co[:, 2] - tip[2]; AX = np.abs(X)
ymax = 0.0180 + 0.0050 * sm((AX - 0.006) / 0.008)
abox = sm((ymax - Y) / 0.0030) * sm((0.0235 - AX) / 0.004) * sm((Z + 0.0165) / 0.0030) * sm((-0.0025 - Z) / 0.003)
alpha = sm((0.40 - vis) / 0.28) * abox
# снизу закрывается и тень под носом с фото (на виде спереди накладки нет вовсе — она включается только при взгляде снизу)
shz = sm((Z + float(os.environ.get("NS_ZB", 0.0215))) / 0.004) * sm((-0.0035 - Z) / 0.004) * sm((0.031 - AX) / 0.007) * sm((Y - 0.003) / 0.004) * sm((0.036 - Y) / 0.006)
alpha = np.maximum(alpha, 0.96 * shz)
# цвет кожи: с хорошо видимой на фото кожи вокруг (кончик, крылья, губа), без тёмных пятен
ph = cv2.GaussianBlur(cv2.imread(S + "nw/photo_fix.jpg").astype(np.float32), (0, 0), 3.0)[..., ::-1]; IH, IW = ph.shape[:2]
def sample(i): return ph[np.clip(((1 - uv[i, 1]) * IH).astype(int), 0, IH - 1), np.clip((uv[i, 0] * IW).astype(int), 0, IW - 1)]
ring = np.where((AX < 0.026) & (Z > -0.020) & (Z < 0.002) & (Y < 0.026) & (vis > 0.55) & (vis < 0.9))[0]
rc_ = sample(ring); lum = rc_.mean(1); okc = lum >= np.percentile(lum, 45); ring = ring[okc]; rc_ = rc_[okc]
pv = np.where(alpha > 0.004)[0]
D = np.linalg.norm(co[pv][:, None, :] - co[ring][None, :, :], axis=2)
Wd = 1.0 / (D + 0.004) ** 2; col = (Wd @ rc_) / Wd.sum(1, keepdims=True)
col = 0.5 * col + 0.5 * np.median(rc_, 0)                       # ровный тон
allr = np.where((AX < 0.024) & (Z > -0.018) & (Z < -0.004) & (Y > 0.006) & (Y < 0.028))[0]; sa = sample(allr); ls = sa.mean(1)
shadow_c = np.median(sa[ls <= np.percentile(ls, 30)], 0); ratio = np.clip(shadow_c / np.median(rc_, 0), 0.6, 1.0)
KSH = float(os.environ.get("NS_SH", 0.5)); tint = 1 - KSH * (1 - ratio)
dn = sm((-no[pv, 2] - 0.10) / 0.65)[:, None]                      # 0 — смотрит вперёд, 1 — смотрит вниз
col = col * (1 - dn * (1 - tint[None, :]))
print("under-nose shade ratio", ratio.round(2), "tint", tint.round(2))
print("tip", tip.round(4), "x0 %.4f" % x0, "patch verts", len(pv), "ring", len(ring), "skin rgb", np.median(rc_, 0).round(0))
idx = -np.ones(len(co), int); idx[pv] = np.arange(len(pv))
polys = [tuple(idx[list(p.vertices)]) for p in me.polygons if all(idx[v] >= 0 for v in p.vertices)]
V = co[pv] + no[pv] * 0.0002
nm = bpy.data.meshes.new("nose_base"); nm.from_pydata([tuple(v) for v in V], [], polys); nm.update()
for p in nm.polygons: p.use_smooth = True
BOX = 0.05
ul = nm.uv_layers.new(name="UVMap")
for lp in nm.loops:
    i = pv[lp.vertex_index]; ul.data[lp.index].uv = (X[i] / BOX + 0.5, Y[i] / BOX)
def lin(c): c = np.asarray(c, float) / 255; return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
ca = nm.color_attributes.new("pc", 'FLOAT_COLOR', 'POINT'); cb = nm.color_attributes.new("pa", 'FLOAT_COLOR', 'POINT')
for j, i in enumerate(pv):
    ca.data[j].color = (*lin(col[j]), 1.0); a_ = float(alpha[i]); cb.data[j].color = (a_, a_, a_, 1.0)
# рисунок ноздрей: каплевидные овалы, чёткий край, внутри плавное затемнение вглубь
N = 2048; yy, xx = np.mgrid[0:N, 0:N]; px = (xx + 0.5) / N; py = 1 - (yy + 0.5) / N
xm = np.abs(px - 0.5) * BOX; ym = py * BOX
CX, CY = float(os.environ.get("NS_CX", 0.0074)), float(os.environ.get("NS_CY", 0.0122)); A_, B_ = float(os.environ.get("NS_A", 0.0047)), float(os.environ.get("NS_B", 0.0020)); TH = math.radians(float(os.environ.get("NS_ANG", 52)))
p_ = (xm - CX) * math.sin(TH) + (ym - CY) * math.cos(TH); q_ = (xm - CX) * math.cos(TH) - (ym - CY) * math.sin(TH)
bq = B_ * (1 + 0.20 * np.clip(p_ / A_, -1, 1))                  # к заднему краю шире
fld = np.sqrt((p_ / A_) ** 2 + (q_ / bq) ** 2)
edge = 0.035
inside = sm((1 + edge - fld) / (2 * edge))
depth = np.clip(1 - fld, 0, 1) ** 0.55                         # 0 у края, 1 в глубине
rim = np.array([176, 118, 104], np.float32); deep = np.array([104, 62, 56], np.float32)
rgb = rim[None, None, :] * (1 - depth[..., None]) + deep[None, None, :] * depth[..., None]
halo = (0.13 * np.exp(-np.clip(fld - 1, 0, 9) / 0.22) + 0.10 * np.exp(-np.clip(fld - 1, 0, 9) / 0.9)) * (fld > 1)   # лёгкое естественное затемнение у самого края
a_img = np.maximum(inside, halo)
img = np.dstack([rgb[..., ::-1], a_img * 255]).astype(np.uint8); cv2.imwrite(S + "nw/nostril_tex.png", img)
bimg = bpy.data.images.load(S + "nw/nostril_tex.png"); bimg.alpha_mode = 'CHANNEL_PACKED'; bimg.pack()
m = bpy.data.materials.new("nose_base"); m.use_nodes = True; nt = m.node_tree; nd = nt.nodes; lk = nt.links
for n in list(nd): nd.remove(n)
outn = nd.new("ShaderNodeOutputMaterial"); em = nd.new("ShaderNodeEmission"); tr = nd.new("ShaderNodeBsdfTransparent"); ms = nd.new("ShaderNodeMixShader")
tx = nd.new("ShaderNodeTexImage"); tx.image = bimg; tx.extension = 'EXTEND'; tx.interpolation = 'Cubic'
uvn = nd.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"; lk.new(uvn.outputs[0], tx.inputs[0])
apc = nd.new("ShaderNodeAttribute"); apc.attribute_name = "pc"; apa = nd.new("ShaderNodeAttribute"); apa.attribute_name = "pa"
mx = nd.new("ShaderNodeMix"); mx.data_type = 'RGBA'; lk.new(tx.outputs["Alpha"], mx.inputs[0]); lk.new(apc.outputs["Color"], mx.inputs[6]); lk.new(tx.outputs["Color"], mx.inputs[7])
nz = nd.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2600.0; nz.inputs["Detail"].default_value = 3.0      # зерно кожи, как на остальном лице
mr = nd.new("ShaderNodeMapRange"); lk.new(nz.outputs["Fac"], mr.inputs[0]); mr.inputs[3].default_value = 0.955; mr.inputs[4].default_value = 1.045
mg = nd.new("ShaderNodeMix"); mg.data_type = 'RGBA'; mg.blend_type = 'MULTIPLY'; mg.inputs[0].default_value = 1.0; lk.new(mx.outputs[2], mg.inputs[6]); lk.new(mr.outputs[0], mg.inputs[7])
lk.new(mg.outputs[2], em.inputs[0]); em.inputs[1].default_value = 1.0
# накладка видна только при взгляде снизу: анфас/профиль на уровне глаз остаются как на фото
geo = nd.new("ShaderNodeNewGeometry"); sx = nd.new("ShaderNodeSeparateXYZ"); lk.new(geo.outputs["Incoming"], sx.inputs[0])
vr = nd.new("ShaderNodeMapRange"); vr.interpolation_type = 'SMOOTHSTEP'; lk.new(sx.outputs["Z"], vr.inputs[0])
vr.inputs[1].default_value = float(os.environ.get("NS_V0", -0.16)); vr.inputs[2].default_value = float(os.environ.get("NS_V1", -0.46)); vr.inputs[3].default_value = 0.0; vr.inputs[4].default_value = 1.0
va = nd.new("ShaderNodeMath"); va.operation = 'MULTIPLY'; lk.new(apa.outputs["Fac"], va.inputs[0]); lk.new(vr.outputs[0], va.inputs[1])
lk.new(va.outputs[0], ms.inputs[0]); lk.new(tr.outputs[0], ms.inputs[1]); lk.new(em.outputs[0], ms.inputs[2]); lk.new(ms.outputs[0], outn.inputs[0])
nm.materials.append(m)
ob = bpy.data.objects.new("nose_base", nm); bpy.context.scene.collection.objects.link(ob)
ob.visible_shadow = False
ev.to_mesh_clear()
import json
json.dump({"tip": tip.tolist(), "x0": float(x0)}, open(S + "nw/nose.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/figure_new.blend"); print("saved nose_base", len(V), len(polys))
