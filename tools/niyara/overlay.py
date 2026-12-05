"""Наложение изображения ИИ на модель в ракурсе кадра (0 — анфас, 3 — поворот): полупрозрачное наложение и карта расхождений
масок «волосы / кожа». Печатает площади расхождений и расстояния между границами в мм.
python overlay.py -- model.blend shot.png вид out.png"""
import bpy, sys, os, json, numpy as np
from mathutils import Matrix, Vector
S = "/tmp/claude-0/s/704453742176/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]; shot, vi, out = a[1], int(a[2]), a[3]
bpy.ops.wm.open_mainfile(filepath=a[0])
if "hair_t" in bpy.data.objects:                          # анфасы (наклон головы вперёд) — причёска со свесом; поворот — ровная
    bpy.data.objects["hair_t"].hide_render = vi == 3; bpy.data.objects["hair"].hide_render = vi != 3
G = np.load(S + "nw/views_G.npy")[vi]; OS = 0.40; RES = 1024
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = RES; sc.render.resolution_y = RES; sc.cycles.max_bounces = 0; sc.cycles.transparent_max_bounces = 8
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
def emit(col):
    m = bpy.data.materials.new("e"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o_ = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); nt.links.new(e.outputs[0], o_.inputs[0]); return m
ms, mo = emit((0, 1, 0)), emit((0, 0, 1))
for ob in bpy.data.objects:
    if ob.type not in ("MESH", "CURVES", "CURVE"): continue
    mat = ms if ob.name in ("cm_reom", "brows", "lashes") else mo
    if ob.name in ("hair", "hair_t"):                                    # оболочка волос: прозрачность из её текстур (наружная и изнанка)
        nt0 = ob.data.materials[0].node_tree; imgs = [n.image for n in nt0.nodes if n.type == 'TEX_IMAGE']
        mat = bpy.data.materials.new("eh"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        o_ = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1, 0, 1, 1); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = [i for i in imgs if "in" not in i.name][0]; gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
        nt.links.new(tx.outputs["Alpha"], gt.inputs[0]); nt.links.new(gt.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs[0])
    for i in range(len(ob.data.materials)): ob.data.materials[i] = mat
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = OS
tb = lambda v: Vector((v[0], -v[2], v[1])); ctr = Vector((0.0, 0.05, 1.70)); X, Y, Z = tb(G[0]), tb(G[1]), tb(G[2])
M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = ctr + Z * 1.0; cam.matrix_world = M
sc.render.filepath = out + ".id.png"; bpy.ops.render.render(write_still=True)
from PIL import Image, ImageDraw, ImageFont
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
from scipy import ndimage as ndi
r = np.asarray(Image.open(sc.render.filepath).convert("RGB")).astype(np.float32) / 255
mh_m = (r[..., 0] > 0.5) & (r[..., 2] > 0.5) & (r[..., 1] < 0.5); ms_m = (r[..., 1] > 0.5) & (r[..., 0] < 0.5)
D = json.load(open(S + "ref/landmarks.json"))["face%d.png" % vi]; lm = np.array(D["lm"]); K = 4
Qc = np.load(S + "reom/Qc.npy"); qi = np.load(S + "reom/Qidx.npy")
rp = np.stack([RES / 2 + ((Qc - np.array(ctr)) @ np.array(X)) / OS * RES, RES / 2 - ((Qc - np.array(ctr)) @ np.array(Y)) / OS * RES], 1)
pp = lm[qi, :2] * [D["w"] * K, D["h"] * K]
if vi == 3:
    P = np.load(S + "reom/P478.npy"); left = P[qi, 0] < P[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0] * D["w"] * K).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0] * D["w"] * K).mean(); m = left if wl > wr else ~left
else: m = np.ones(len(qi), bool)
Ai, *_ = np.linalg.lstsq(np.c_[rp[m], np.ones(m.sum())], pp[m], rcond=None)
yy, xx = np.mgrid[0:RES, 0:RES]; src = np.c_[xx.ravel(), yy.ravel(), np.ones(RES * RES)] @ Ai
ph = np.load(S + "ref/seg%d_hair.npy" % vi); psk = np.load(S + "ref/seg%d_skin.npy" % vi)
lab, n = ndi.label(psk); nose = (lm[1, :2] * [D["w"] * K, D["h"] * K]).astype(int); psk = lab == lab[nose[1], nose[0]]
def warp(m_, o=1): return ndi.map_coordinates(m_.astype(np.float32), [src[:, 1].reshape(RES, RES), src[:, 0].reshape(RES, RES)], order=o, cval=0)
ph_w, ps_w = warp(ph) > 0.5, warp(psk) > 0.5
pr_ = np.load(S + "ref/seg%d_prob.npy" % vi); cloth_w = warp(pr_.argmax(0) >= 4) > 0.3; cloth_w = ndi.binary_dilation(cloth_w, iterations=4)       # одежда на изображении (на модели её нет) — вне сравнения
img = np.asarray(Image.open(S + "ref/face%d.png" % vi).convert("RGB").resize((D["w"] * K, D["h"] * K), Image.LANCZOS)).astype(np.float32) / 255
photo = np.stack([warp(img[..., k_]) for k_ in range(3)], -1); inside = (src[:, 0].reshape(RES, RES) > 0) & (src[:, 0].reshape(RES, RES) < D["w"] * K - 1) & (src[:, 1].reshape(RES, RES) > 0) & (src[:, 1].reshape(RES, RES) < D["h"] * K - 1)
model = np.asarray(Image.open(shot).convert("RGB")).astype(np.float32) / 255
mm = OS / RES * 1e3; A_, *_ = np.linalg.lstsq(np.c_[pp[m], np.ones(m.sum())], rp[m], rcond=None)
chin_y = int((np.r_[lm[152, :2] * [D["w"] * K, D["h"] * K], 1] @ A_)[1]); roi = (yy < chin_y + int(30 / mm)) & inside & ~cloth_w
def iou(a_, b_): a_, b_ = a_ & roi, b_ & roi; return (a_ & b_).sum() / max(1, (a_ | b_).sum())
def bdist(a_, b_):
    ea = a_ ^ ndi.binary_erosion(a_); eb = b_ ^ ndi.binary_erosion(b_); dt = ndi.distance_transform_edt(~eb); d = dt[ea & roi] * mm; return d.mean(), np.percentile(d, 95)
print("ВИД %d. ВОЛОСЫ: совпадение площади %.3f; граница модели → изображения: средн. %.1f мм, p95 %.1f мм" % (vi, iou(mh_m, ph_w), *bdist(mh_m, ph_w)))
print("ВИД %d. КОЖА: совпадение площади %.3f; граница модели → изображения: средн. %.1f мм, p95 %.1f мм" % (vi, iou(ms_m, ps_w), *bdist(ms_m, ps_w)))
cls = (("волосы есть на изображении, на модели нет", ph_w & ~mh_m & roi, (0.1, 0.35, 1.0)), ("волосы есть на модели, на изображении нет", mh_m & ~ph_w & roi, (1.0, 0.1, 0.1)),
       ("кожа есть на изображении, на модели нет", ps_w & ~ms_m & ~mh_m & roi, (0.0, 0.9, 0.9)), ("кожа есть на модели, на изображении нет", ms_m & ~ps_w & ~ph_w & roi, (1.0, 0.6, 0.0)))
gray = (photo @ np.array([0.3, 0.59, 0.11]))[..., None] * np.ones(3) * 0.75 + 0.2; dm = gray.copy()
for nm, c_, col in cls:
    print("  %s: %.1f см²" % (nm, c_.sum() * mm * mm / 100)); dm[c_] = 0.35 * dm[c_] + 0.65 * np.array(col)
blend = 0.5 * photo + 0.5 * model; blend[~inside] = model[~inside]
tiles = [photo, blend, dm]; box = (130, 90, 894, 900); W_ = box[2] - box[0]; H_ = box[3] - box[1]
sh = Image.new("RGB", (W_ * 3 + 12, H_ + 34), (255, 255, 255)); d = ImageDraw.Draw(sh)
for k_, (t, cap) in enumerate(zip(tiles, ("изображение ИИ", "наложение 50/50: изображение + модель", "расхождения: синий/красный - волосы, голубой/оранжевый - кожа"))):
    sh.paste(Image.fromarray((np.clip(t, 0, 1) * 255).astype(np.uint8)).crop(box), (k_ * (W_ + 6), 34)); d.text((k_ * (W_ + 6) + 8, 7), cap, fill=(0, 0, 0), font=FONT)
sh.save(out); np.save(out + ".masks.npy", np.stack([ph_w, mh_m, ps_w, ms_m, roi]))
