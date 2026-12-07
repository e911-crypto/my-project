"""Белок глаза — с анфас-снимка ИИ (b4panelA_0) под текущую геометрию: UV проекции через камеру снимка, маска — глазная щель
по точкам MediaPipe этого снимка, сжатая от век, без радужки (радужка остаётся своей чёткой).  python eyes_reproj.py -- in.blend out.blend"""
import bpy, sys, os, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
BN = os.environ.get("BN", "b4panelA_0"); cb = json.load(open(S + os.environ.get("CAMS", "ref3/cams_fig.json")))[BN]; photo = S + "ref3/%s.png" % BN
im = Image.open(photo).convert("RGB"); Wp, Hp = im.size
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
L = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(im))).face_landmarks[0]; P = np.array([[q.x * Wp, q.y * Hp] for q in L])
SC = 4; mk = Image.new("L", (Wp * SC, Hp * SC), 0); dr = ImageDraw.Draw(mk)
for ring, ic, ir in (([33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163, 7], 468, (469, 470, 471, 472)), ([263, 466, 388, 387, 386, 385, 384, 398, 362, 382, 381, 380, 374, 373, 390, 249], 473, (474, 475, 476, 477))):
    dr.polygon([tuple(P[i] * SC) for i in ring], fill=255)
m = np.asarray(mk) > 127; m = ndi.binary_erosion(m, iterations=int(E("ER", 1.2) * SC))          # от края век (ресницы) — отступ
yy, xx = np.mgrid[0:Hp * SC, 0:Wp * SC]
for ic, ir in ((468, (469, 470, 471, 472)), (473, (474, 475, 476, 477))):
    r = np.mean([np.linalg.norm(P[i] - P[ic]) for i in ir]) * E("IRR", 1.15); m &= np.hypot(xx / SC - P[ic, 0], yy / SC - P[ic, 1]) > r
mf = ndi.gaussian_filter(m.astype(np.float32), SC * 0.8); Image.fromarray((mf * 255).astype(np.uint8)).resize((Wp, Hp), Image.LANCZOS).save(S + "reom/eyemask_A0.png")
print("маска белка: %d px снимка" % (mf.sum() / SC / SC))
bpy.ops.wm.open_mainfile(filepath=S + a[0]); o = bpy.data.objects["cm_reom"]; me = o.data
X, Y = np.array(cb["X"]), np.array(cb["Y"]); co = np.array([v.co[:] for v in me.vertices]) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
u = (co @ X * cb["s"] + cb["tx"]) / Wp; v = (-(co @ Y) * cb["s"] + cb["ty"]) / Hp
uvp = me.uv_layers.get("eyeproj") or me.uv_layers.new(name="eyeproj")
for l_ in me.loops: uvp.data[l_.index].uv = (u[l_.vertex_index], 1 - v[l_.vertex_index])
me.uv_layers["UVMap"].active = True; me.uv_layers["UVMap"].active_render = True
nt = bpy.data.materials["ny_sclera"].node_tree; k = 0
for n in nt.nodes:
    if n.type == 'TEX_IMAGE' and n.image and ("photo" in n.image.name or "eyemask" in n.image.name):
        isM = "eyemask" in n.image.name; n.image = bpy.data.images.load(S + ("reom/eyemask_A0.png" if isM else "ref3/%s.png" % BN))
        if isM: n.image.colorspace_settings.name = "Non-Color"
        k += 1
    if n.type == 'MIX_SHADER' and not n.inputs[0].is_linked and n.inputs[0].default_value == 0.0:
        for t in nt.nodes:
            if t.type == 'TEX_IMAGE' and t.image and "eyemask" in t.image.name: nt.links.new(t.outputs[0], n.inputs[0])
print("подменено текстур:", k); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
