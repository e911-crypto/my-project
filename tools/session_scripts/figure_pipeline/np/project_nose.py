import bpy, numpy as np, json, cv2
from PIL import Image
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
SRC = "/root/.claude/uploads/83ff0ee6-57b6-59a3-9e42-da0c7213531e/a76fae24-image.jpg"
photo = np.asarray(Image.open(SRC).convert("RGB")); PH, PW = photo.shape[:2]
P = json.load(open(S + "np/photo_pts.json")); corr = json.load(open(S + "np/corr.json"))
mid = np.array(P["mid"]); ipd = P["ipd"]; roll = P["roll"]
# ориентиры фото в выровненной системе (доли IPD)
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=S + "face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=photo))
lmp = np.array([[p.x * PW, p.y * PH] for p in r.face_landmarks[0]], np.float64)
c, s = np.cos(-roll), np.sin(-roll)
def derot(p):
    d = np.asarray(p) - mid; return np.array([(d[0] * c - d[1] * s) / ipd, (d[0] * s + d[1] * c) / ipd])
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_best.blend")
face = bpy.data.objects["face"]; me = face.data; uv = me.uv_layers.active.data
img = bpy.data.images["head_a_photo"]; W, H = img.size
src = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[::-1, :, :3]          # сверху вниз, 0..1
# аффинное соответствие: фото(u,v) -> сетка(x,z)
ids = [1, 2, 98, 327, 129, 358, 6, 168, 195, 197, 5, 4, 19, 94, 97, 326]
A = []; B = []
for i in ids:
    u, v = derot(lmp[i]); m = corr[str(i)]; A.append([u, v, 1.0]); B.append([m[0], m[2]])
eL = bpy.data.objects["eye_L"].matrix_world.translation; eR = bpy.data.objects["eye_R"].matrix_world.translation
for i, e in ((468, eR), (473, eL)):                                           # радужки фото <-> центры глаз сетки
    u, v = derot(lmp[i]); A.append([u, v, 1.0]); B.append([e.x, e.z])
A = np.array(A); B = np.array(B)
M, *_ = np.linalg.lstsq(A, B, rcond=None)                                      # 3x2
res = np.linalg.norm(A @ M - B, axis=1) * 1000
print("affine residual mm: mean %.2f max %.2f" % (res.mean(), res.max()))
Minv = np.linalg.inv(np.vstack([M.T, [0, 0, 1]]).T[:, :]) if False else None
# обратное: сетка(x,z) -> фото(u,v)
L = np.hstack([M[:2, :], np.zeros((2, 1))])
Mx = np.array([[M[0, 0], M[1, 0]], [M[0, 1], M[1, 1]]])                        # [x z]^T = Mx [u v]^T + t
t = M[2, :]
Mi = np.linalg.inv(Mx)
def mesh_to_photo(x, z):
    uvv = Mi @ (np.array([x, z]) - t); u, v = uvv
    d = np.array([u * ipd, v * ipd]); cc, ss = np.cos(roll), np.sin(roll)
    return mid[0] + d[0] * cc - d[1] * ss, mid[1] + d[0] * ss + d[1] * cc
# растеризация треугольников носа в UV-пространство текстуры
vpos = np.array([(face.matrix_world @ v.co)[:] for v in me.vertices])
Xb = np.full((H, W), np.nan, np.float32); Zb = np.full((H, W), np.nan, np.float32)
n = 0
for tri in me.loop_triangles:
    vi = list(tri.vertices); p = vpos[vi]; cen = p.mean(0)
    if not (-0.024 < cen[0] < 0.024 and -0.054 < cen[2] < -0.006 and cen[1] < -0.082): continue
    li = list(tri.loops); q = np.array([[uv[l].uv[0] * (W - 1), (1 - uv[l].uv[1]) * (H - 1)] for l in li])
    x0, x1 = int(np.floor(q[:, 0].min())), int(np.ceil(q[:, 0].max())); y0, y1 = int(np.floor(q[:, 1].min())), int(np.ceil(q[:, 1].max()))
    xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, W - 1) + 1), np.arange(max(y0, 0), min(y1, H - 1) + 1))
    den = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
    if abs(den) < 1e-9: continue
    a = ((q[1, 1] - q[2, 1]) * (xs - q[2, 0]) + (q[2, 0] - q[1, 0]) * (ys - q[2, 1])) / den
    b = ((q[2, 1] - q[0, 1]) * (xs - q[2, 0]) + (q[0, 0] - q[2, 0]) * (ys - q[2, 1])) / den
    cg = 1 - a - b; inside = (a >= -0.02) & (b >= -0.02) & (cg >= -0.02)
    Xb[ys[inside], xs[inside]] = (a * p[0, 0] + b * p[1, 0] + cg * p[2, 0])[inside]
    Zb[ys[inside], xs[inside]] = (a * p[0, 2] + b * p[1, 2] + cg * p[2, 2])[inside]
    n += 1
cov = ~np.isnan(Xb)
print("triangles", n, "covered px", int(cov.sum()))
ys, xs = np.nonzero(cov)
mapx = np.zeros((H, W), np.float32); mapy = np.zeros((H, W), np.float32)
for y, x in zip(ys, xs):
    px, py = mesh_to_photo(Xb[y, x], Zb[y, x]); mapx[y, x] = px; mapy[y, x] = py
patch = cv2.remap(photo.astype(np.float32) / 255.0, mapx, mapy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
# маска: покрытие, у границы и сверху растушёвка; цветовое согласование по кольцу вокруг области
mask = cv2.GaussianBlur(cv2.erode(cov.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 2.5)
zfade = np.clip((-(np.nan_to_num(Zb, nan=0.0)) - 0.008) / 0.012, 0, 1)         # у переносицы плавно в исходную текстуру
mask = mask * np.where(cov, zfade, 0).astype(np.float32)
core = (mask > 0.5).astype(np.uint8); ring = cv2.dilate(core, np.ones((25, 25), np.uint8)) - core
lab_s = cv2.cvtColor((src * 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
lab_p = cv2.cvtColor((patch.clip(0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
ms, ss_ = lab_s[ring > 0].mean(0), lab_s[ring > 0].std(0) + 1e-3
mp_, sp_ = lab_p[core > 0].mean(0), lab_p[core > 0].std(0) + 1e-3
lab_a = np.clip((lab_p - mp_) * np.clip(ss_ / sp_, 0.6, 1.4) * 0.6 + (lab_p - mp_) * 0.4 + ms, 0, 255)
patch_rgb = cv2.cvtColor(lab_a.astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32) / 255.0
out = src * (1 - mask[..., None]) + patch_rgb * mask[..., None]
Image.fromarray((out.clip(0, 1) * 255).astype(np.uint8)).save(S + "np/tex_nosephoto.png")
rgba = np.dstack([out.clip(0, 1), np.ones((H, W), np.float32)])[::-1].reshape(-1)
img.pixels = rgba.tolist(); img.update()
bpy.ops.wm.save_as_mainfile(filepath=S + "np/figure_head_nosephoto.blend")
print("saved")
