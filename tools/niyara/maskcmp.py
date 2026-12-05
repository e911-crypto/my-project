"""Сверка масок «волосы / кожа» модели и изображения в ракурсе изображения (анфас): модель снимается плоскими цветами из
камеры изображения, маски изображения переносятся в кадр модели аффинно по опорным точкам лица. Печатает совпадение (IoU)
и расстояние между границами в миллиметрах. python maskcmp.py -- model.blend outdir [вид 0|3]"""
import bpy, sys, os, json, numpy as np
from mathutils import Matrix, Vector
S = "/tmp/claude-0/s/704453742176/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]; vi = int(a[2]) if len(a) > 2 else 0; os.makedirs(a[1], exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=a[0])
G = np.load(S + "nw/views_G.npy")[vi]; OS = 0.40; RES = 1024
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = RES; sc.render.resolution_y = RES; sc.cycles.max_bounces = 0; sc.cycles.transparent_max_bounces = 8
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
def emit(col):
    m = bpy.data.materials.new("e"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o_ = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); nt.links.new(e.outputs[0], o_.inputs[0]); return m
mh, ms, mo = emit((1, 0, 1)), emit((0, 1, 0)), emit((0, 0, 1))
for ob in bpy.data.objects:
    if ob.type not in ("MESH", "CURVES", "CURVE"): continue
    mat = mh if ob.name in ("hair_strands", "scalp_cap", "hair") else (ms if ob.name in ("cm_reom", "brows", "lashes") else mo)
    if ob.name == "hair" and ob.data.materials and ob.data.materials[0].node_tree.nodes.get("Image Texture"):      # оболочка волос с прозрачностью из текстуры
        img_ = ob.data.materials[0].node_tree.nodes["Image Texture"].image; mat = bpy.data.materials.new("eh"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        o_ = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1, 0, 1, 1); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img_; gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
        nt.links.new(tx.outputs["Alpha"], gt.inputs[0]); nt.links.new(gt.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs[0])
    for i in range(len(ob.data.materials)): ob.data.materials[i] = mat
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = OS
tb = lambda v: Vector((v[0], -v[2], v[1])); ctr = Vector((0.0, 0.05, 1.70)); X, Y, Z = tb(G[0]), tb(G[1]), tb(G[2])
M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = ctr + Z * 1.0; cam.matrix_world = M
sc.render.filepath = os.path.join(a[1], "mask_v%d.png" % vi); bpy.ops.render.render(write_still=True)
# ---- сравнение
from PIL import Image
from scipy import ndimage as ndi
r = np.asarray(Image.open(sc.render.filepath).convert("RGB")).astype(np.float32) / 255
mh_m = (r[..., 0] > 0.5) & (r[..., 2] > 0.5) & (r[..., 1] < 0.5); ms_m = (r[..., 1] > 0.5) & (r[..., 0] < 0.5)
D = json.load(open(S + "ref/landmarks.json"))["face%d.png" % vi]; lm = np.array(D["lm"]); K = 4
Qc = np.load(S + "reom/Qc.npy"); qi = np.load(S + "reom/Qidx.npy")
if vi != 0: raise SystemExit("для вида %d опорные точки берутся из разметки — пока только анфас" % vi)
rp = np.stack([RES / 2 + ((Qc - np.array(ctr)) @ np.array(X)) / OS * RES, RES / 2 - ((Qc - np.array(ctr)) @ np.array(Y)) / OS * RES], 1)      # точки модели в кадре
pp = lm[qi, :2] * [D["w"] * K, D["h"] * K]                                                                                                     # те же точки на изображении (×4)
A, *_ = np.linalg.lstsq(np.c_[pp, np.ones(len(pp))], rp, rcond=None)                                                                             # изображение → кадр модели
res = np.linalg.norm(np.c_[pp, np.ones(len(pp))] @ A - rp, axis=1) * OS / RES * 1e3
Ai, *_ = np.linalg.lstsq(np.c_[rp, np.ones(len(rp))], pp, rcond=None)                                                                            # кадр модели → изображение
yy, xx = np.mgrid[0:RES, 0:RES]; src = np.c_[xx.ravel(), yy.ravel(), np.ones(RES * RES)] @ Ai
ph = np.load(S + "ref/seg%d_hair.npy" % vi); psk = np.load(S + "ref/seg%d_skin.npy" % vi)
lab, n = ndi.label(psk); nose = (lm[1, :2] * [D["w"] * K, D["h"] * K]).astype(int); psk = lab == lab[nose[1], nose[0]]                          # кожа — связная область с лицом
def warp(m): return ndi.map_coordinates(m.astype(np.float32), [src[:, 1].reshape(RES, RES), src[:, 0].reshape(RES, RES)], order=1, cval=0) > 0.5
ph_w, ps_w = warp(ph), warp(psk)
mm = OS / RES * 1e3
# область сравнения: голова и волосы (ниже подбородка у изображения одежда и шея — не сравниваются)
chin_y = int((np.r_[lm[152, :2] * [D["w"] * K, D["h"] * K], 1] @ A)[1]); roi = yy < chin_y + int(8 / mm)
def iou(a_, b_): a_, b_ = a_ & roi, b_ & roi; return (a_ & b_).sum() / max(1, (a_ | b_).sum())
def bdist(a_, b_):
    """Среднее и 95-й процентиль расстояния от границы a до границы b, мм."""
    ea = a_ ^ ndi.binary_erosion(a_); eb = b_ ^ ndi.binary_erosion(b_); dt = ndi.distance_transform_edt(~eb); d = dt[ea & roi] * mm; return d.mean(), np.percentile(d, 95)
print("привязка изображения к кадру модели: остаток %.2f мм" % res.mean())
print("ВОЛОСЫ: совпадение площади (IoU) %.3f; граница модели → изображения: средн. %.1f мм, p95 %.1f мм; изображения → модели: средн. %.1f мм, p95 %.1f мм" % (iou(mh_m, ph_w), *bdist(mh_m, ph_w), *bdist(ph_w, mh_m)))
print("ОТКРЫТАЯ КОЖА ЛИЦА: совпадение площади (IoU) %.3f; граница модели → изображения: средн. %.1f мм, p95 %.1f мм" % (iou(ms_m, ps_w), *bdist(ms_m & roi, ps_w & roi)))
for nm, cond in (("волосы есть на модели, но на изображении их нет", mh_m & ~ph_w & roi), ("волосы есть на изображении, но на модели их нет", ph_w & ~mh_m & roi)):
    print("  %s: %.1f см²" % (nm, cond.sum() * mm * mm / 100))
vis = np.zeros((RES, RES, 3), np.float32); vis[..., 0] = ph_w; vis[..., 1] = mh_m; vis[..., 2] = ps_w * 0.5 + ms_m * 0.5
Image.fromarray((vis * 255).astype(np.uint8)).save(os.path.join(a[1], "maskcmp_v%d.png" % vi))
np.save(os.path.join(a[1], "photo_hair_in_render.npy"), ph_w); np.save(os.path.join(a[1], "photo_skin_in_render.npy"), ps_w)
