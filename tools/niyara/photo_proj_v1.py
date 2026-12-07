"""Лицо и глаза прямо с фото ИИ 1: развёртка «photoproj» — проекция камерой фото; вес «pw» на вершинах — часть видна на фото
(обращена к камере, не заслонена), лежит в коже/глазах по разметке фото и не под волосами фото; края веса плавные.
В материалах лица и глаз цвет = смесь прежней текстуры и фото по весу (глаза — радужка, зрачок, белки и блики с фото).
python photo_proj.py -- in.blend out.blend   env: GAIN (поправка яркости фото), SPECEYE"""
import bpy, sys, os, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage as ndi
from matplotlib.path import Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r.face_landmarks[0]])
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"])
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); Nv = np.array([v.normal[:] for v in me.vertices]); N = len(C)
Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
# проекция ортокамерой фото (та же, что в рендере сравнения)
u = PW / 2 + ((C - Xc) @ rgt) * s; v = PH / 2 + ((C - Xc) @ dn) * s
if "photoproj" in me.uv_layers: me.uv_layers.remove(me.uv_layers["photoproj"])
uvl = me.uv_layers.new(name="photoproj"); lv = np.array([l.vertex_index for l in me.loops])
uvl.data.foreach_set("uv", np.c_[u[lv] / PW, 1 - v[lv] / PH].astype(np.float32).ravel())
# видимость: луч к камере не упирается в голову (волосы модели не учитываются)
polys = [p.vertices[:] for p in me.polygons]; bvh = BVHTree.FromPolygons(C.tolist(), polys); tocam = -fwd
mi = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
eye = np.zeros(N, bool)
for p in me.polygons:
    if p.material_index in mi: eye[list(p.vertices)] = True
cand = np.where((C[:, 2] > 1.40) & ((Nv @ tocam > 0.05) | eye))[0]; vis = np.zeros(N)
for i in cand:
    h = bvh.ray_cast(Vector(C[i] + tocam * 0.0006), Vector(tocam))
    vis[i] = 1.0 if h[0] is None else 0.0
# зона на фото: овал лица и шея (кожа по разметке), без волос
hair = np.load(S + "nw/seg_photo_hair.npy"); skin = np.load(S + "nw/seg_photo_skin.npy") if os.path.exists(S + "nw/seg_photo_skin.npy") else None
oval = [10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
ovm = np.zeros((PH, PW), bool); yy, xx = np.mgrid[0:PH:4, 0:PW:4]; inside = Path(Lp[oval]).contains_points(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)
ovm = np.asarray(Image.fromarray(inside.astype(np.uint8) * 255).resize((PW, PH))) > 127
zone = ovm | (skin if skin is not None else False)
zone = zone & ~ndi.binary_dilation(hair, iterations=int(E("HD", 10)))
zf = ndi.gaussian_filter(zone.astype(np.float32), E("ZB", 6))
ui = np.clip(u, 0, PW - 1).astype(int); vi = np.clip(v, 0, PH - 1).astype(int); inimg = (u > 0) & (u < PW - 1) & (v > 0) & (v < PH - 1)
cosv = np.clip(Nv @ tocam, 0, 1)
w = vis * inimg * zf[vi, ui] * np.where(eye, 1.0, np.clip((cosv - E("C0", 0.25)) / E("CW", 0.35), 0, 1))
adj = [[] for _ in range(N)]
for e in me.edges: i, j = e.vertices; adj[i].append(j); adj[j].append(i)
for _ in range(int(E("WS", 3))):                                   # мягкий край
    w = np.array([0.5 * w[i] + 0.5 * (w[adj[i]].mean() if adj[i] else w[i]) if not eye[i] else w[i] for i in range(N)])
# глаза целиком с фото (без смешивания двух радужек); веки вокруг — тоже полностью с фото
w[eye] = 1.0
for sgn in (1, -1):
    m_ = eye & (sgn * C[:, 0] > 0)
    if m_.any():
        ec = C[m_].mean(0); near = (~eye) & (np.linalg.norm(C - ec, axis=1) < E("EYER", 0.016))
        w[near] = 1.0
if "pw" in me.attributes: me.attributes.remove(me.attributes["pw"])
at = me.attributes.new("pw", 'FLOAT', 'POINT'); at.data.foreach_set("value", w.astype(np.float32))
print("вершин с фото: %d (глаза %d)" % (int((w > 0.5).sum()), int((w[eye] > 0.5).sum())))
img = bpy.data.images.load(S + os.environ.get("PHIMG", "nw/photo.jpg")); img.colorspace_settings.name = "sRGB"
for m in me.materials:
    if not m or m.name.split(".")[0] not in ("ny_face", "ny_sclera", "ny_iris", "ny_pupil"): continue
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
    if not b: continue
    b = b[0]; inp = b.inputs["Base Color"]; src = inp.links[0].from_socket if inp.is_linked else None
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "photoproj"; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.extension = 'CLIP'; tx.interpolation = 'Cubic'
    nt.links.new(uvn.outputs["UV"], tx.inputs["Vector"])
    gm = nt.nodes.new("ShaderNodeMixRGB"); gm.blend_type = 'MULTIPLY'; gm.inputs["Fac"].default_value = 1.0; gm.inputs["Color2"].default_value = (E("GAINR", 1.0), E("GAING", 1.0), E("GAINB", 1.0), 1)
    nt.links.new(tx.outputs["Color"], gm.inputs["Color1"])
    atn = nt.nodes.new("ShaderNodeAttribute"); atn.attribute_name = "pw"; mx = nt.nodes.new("ShaderNodeMixRGB"); mx.name = "photo_mix"
    nt.links.new(atn.outputs["Fac"], mx.inputs["Fac"])
    if src is not None: nt.links.new(src, mx.inputs["Color1"])
    else: mx.inputs["Color1"].default_value = inp.default_value
    nt.links.new(gm.outputs["Color"], mx.inputs["Color2"]); nt.links.new(mx.outputs["Color"], inp)
    if m.name.split(".")[0] != "ny_face":
        for k in ("Specular IOR Level", "Coat Weight"):
            if k in b.inputs: b.inputs[k].default_value = E("SPECEYE", 0.05)
        if "Emission Color" in b.inputs and False: pass
    print("материал %s: фото подмешано" % m.name)
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
