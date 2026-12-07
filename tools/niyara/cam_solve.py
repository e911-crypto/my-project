"""Камера фото ИИ по 478 точкам лица для текущей головы: фронтальный рендер головы → точки → лучом на сетку → аффинная проекция в фото.
python cam_solve.py -- in.blend photo.jpg out.json"""
import bpy, sys, math, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
def lms(im):
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(im.convert("RGB"))))); return np.array([[q.x * im.width, q.y * im.height] for q in r.face_landmarks[0]])
ph = Image.open(S + a[1]); Lp = lms(ph)
bpy.ops.wm.open_mainfile(filepath=S + a[0]); sc = bpy.context.scene; bo = bpy.data.objects["body_hunter"]
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVES') and o != bo: o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
w = bpy.data.worlds.new("w"); sc.world = w; w.color = (0.5, 0.5, 0.5)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh(); bvh = BVHTree.FromPolygons([v.co[:] for v in em.vertices], [p.vertices[:] for p in em.polygons])
P = np.array([v.co[:] for v in em.vertices]); Hh = P[P[:, 2] > 1.55]; hc = Vector((0.5 * (Hh[:, 0].max() + Hh[:, 0].min()), Hh[:, 1].min() - 0.5, 0.5 * (Hh[:, 2].max() + 1.55)))
R0 = 900; sc.render.resolution_x = sc.render.resolution_y = R0; os0 = 0.34; cam.data.ortho_scale = os0; cam.location = hc; cam.rotation_euler = (math.radians(90), 0, 0); bpy.context.view_layer.update()
sc.render.filepath = S + "reom/_cs_front.png"; bpy.ops.render.render(write_still=True); L0 = lms(Image.open(sc.render.filepath))
Q = np.full((478, 3), np.nan); px = os0 / R0
for i, (u, v) in enumerate(L0):
    o = hc + Vector(((u - R0 / 2) * px, 0, -(v - R0 / 2) * px)); h = bvh.ray_cast(o, Vector((0, 1, 0)))
    if h[0] is not None: Q[i] = h[0][:]
ok = ~np.isnan(Q[:, 0]) & (np.arange(478) < 468); A_, *_ = np.linalg.lstsq(np.c_[Q[ok], np.ones(ok.sum())], Lp[ok], rcond=None)
res = np.linalg.norm(np.c_[Q[ok], np.ones(ok.sum())] @ A_ - Lp[ok], axis=1); print("камера %s: точек %d, ошибка %.1f px" % (a[1], ok.sum(), res.mean()))
json.dump({"A": A_.tolist()}, open(S + a[2], "w"))
