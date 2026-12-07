"""Выровнять крупную светотень фото по коже головы: на вершинах лица — отношение (прежняя кожа × K) / (фото × GR) в линейном цвете,
по коже без тёмных черт; поле отношений сглаживается по сетке (нормированная диффузия, ~3–4 см) и пишется в атрибут pcorr;
в материале фото умножается на pcorr — мелкие детали фото (веснушки, глаза, губы, брови) остаются, крупный перепад света уходит.
python photo_level.py -- in.blend out.blend   env: IT, KR KG KB, GR"""
import bpy, sys, os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data; N = len(me.vertices)
pw = np.zeros(N, np.float32); me.attributes["pw"].data.foreach_get("value", pw)
nt = bpy.data.materials["ny_face"].node_tree
oldimg = [n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith("head_merged")][0]
phimg = [n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith("photo")][0]
old = np.asarray(Image.open(bpy.path.abspath(oldimg.filepath)).convert("RGB")).astype(np.float32) / 255
ph = np.asarray(Image.open(bpy.path.abspath(phimg.filepath)).convert("RGB")).astype(np.float32) / 255
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
K = np.array([E("KR", 0.76), E("KG", 0.69), E("KB", 0.63)]); G = np.array([E("GR", 1.3), E("GG", 1.3), E("GB", 1.3)])
uvA = me.uv_layers["UVMap"].data; uvP = me.uv_layers["photoproj"].data
so = np.zeros((N, 3)); sp = np.zeros((N, 3)); cnt = np.zeros(N)
fi = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] == "ny_face"}
for p in me.polygons:
    if p.material_index not in fi: continue
    for li in p.loop_indices:
        v = me.loops[li].vertex_index
        if pw[v] < 0.3: continue
        u0, v0 = uvA[li].uv; u1, v1 = uvP[li].uv
        so[v] += old[int((1 - v0) * (old.shape[0] - 1)), int(u0 * (old.shape[1] - 1))]; sp[v] += ph[int(np.clip(1 - v1, 0, 1) * (ph.shape[0] - 1)), int(np.clip(u1, 0, 1) * (ph.shape[1] - 1))]; cnt[v] += 1
ok = cnt > 0; so[ok] /= cnt[ok, None]; sp[ok] /= cnt[ok, None]
Lp = sp.mean(1); r = np.ones((N, 3)); r[ok] = lin(so[ok]) * K / np.maximum(lin(sp[ok]) * G, 1e-4)
adj = [[] for _ in range(N)]
for e in me.edges: i, j = e.vertices; adj[i].append(j); adj[j].append(i)
# надёжные точки: кожа (не тёмные черты, не губы)
med = np.median(Lp[ok]); red = sp[:, 0] - sp[:, 1]
wv = (ok & (Lp > med * 0.8) & (red < 0.20)).astype(np.float64)
num = r * wv[:, None]; den = wv.copy(); idx = np.where(pw > 0.01)[0]
for it in range(int(E("IT", 120))):
    num2 = num.copy(); den2 = den.copy()
    for i in idx:
        n_ = adj[i]
        if n_: num2[i] = 0.5 * num[i] + 0.5 * num[n_].mean(0); den2[i] = 0.5 * den[i] + 0.5 * den[n_].mean()
    num, den = num2, den2
f = np.ones((N, 3)); m_ = den > 1e-4; f[m_] = num[m_] / den[m_, None]; f = np.clip(f, 0.5, 2.0); f[pw < 0.01] = 1
print("выравнивание фото: множитель %s..%s (сред %s)" % (np.round(f[pw > 0.5].min(0), 2), np.round(f[pw > 0.5].max(0), 2), np.round(f[pw > 0.5].mean(0), 2)))
if "pcorr" in me.color_attributes: me.color_attributes.remove(me.color_attributes["pcorr"])
ca = me.color_attributes.new("pcorr", 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set("color", np.c_[f / 2, np.ones(N)].astype(np.float32).ravel())
g = nt.nodes["Mix (Legacy).003"]; pm = nt.nodes["photo_mix"]
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "pcorr"; m2 = nt.nodes.new("ShaderNodeMixRGB"); m2.blend_type = 'MULTIPLY'; m2.inputs["Fac"].default_value = 1
m3 = nt.nodes.new("ShaderNodeMixRGB"); m3.blend_type = 'MULTIPLY'; m3.inputs["Fac"].default_value = 1; m3.inputs["Color2"].default_value = (2, 2, 2, 1)
nt.links.new(g.outputs["Color"], m2.inputs["Color1"]); nt.links.new(at.outputs["Color"], m2.inputs["Color2"]); nt.links.new(m2.outputs["Color"], m3.inputs["Color1"]); nt.links.new(m3.outputs["Color"], pm.inputs["Color2"])
bpy.ops.wm.save_as_mainfile(filepath=a[1])
