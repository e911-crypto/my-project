# Вид спереди узла ГТР (F3300-008002…008010) орто в масштабе вида 9JB03517 (966 пкс/м, ось входа (455,8; 552,4) в кропе 998×1018):
# маска силуэта (альфа) или серый рендер (SHADE=1). python3 overlay_tc_front_render.py <tc.blend> <out.png>
# Вид спереди узла ГТР (группы F3300-008002…008010), орто, 966 пкс/м, центр входа → (455.8, 552.4) в front_w.png
import bpy, sys, os, math
bpy.ops.wm.open_mainfile(filepath=sys.argv[-2]); OUT = sys.argv[-1]
KEEP = ("F3300-008002", "F3300-008003", "F3300-008004A", "F3300-008005", "F3300-008010")
for o in list(bpy.data.objects):
    if o.type == "MESH" and not any("@" + k in o.name for k in KEEP):
        bpy.data.objects.remove(o)
W, H, PX = 998, 1018, 966.0
scn = bpy.context.scene
scn.render.engine = "CYCLES"; scn.cycles.samples = 4; scn.cycles.device = "CPU"
scn.render.film_transparent = True
SHADE = os.environ.get("SHADE")
scn.render.resolution_x, scn.render.resolution_y = W, H; scn.render.resolution_percentage = 100
scn.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); scn.collection.objects.link(cam); scn.camera = cam
cd.type = "ORTHO"; cd.ortho_scale = max(W, H) / PX; cd.clip_end = 10
dx, dy = 455.8 - W / 2, 552.4 - H / 2
# камера смотрит вдоль +X (Blender X = u), право изображения = +w = −Y, верх = +Z (v)
cam.location = (-3.0, dx / PX, dy / PX)
cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
if W != H:   # ortho_scale по большей стороне — сдвиг считается в м от центра кадра
    pass
if SHADE:
    w = bpy.data.worlds.new("w"); scn.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    scn.cycles.samples = 16
    mt = bpy.data.materials.new("g"); mt.diffuse_color = (0.8, 0.8, 0.8, 1)
    for o in bpy.data.objects:
        if o.type == "MESH": o.data.materials.clear(); o.data.materials.append(mt)
scn.render.image_settings.color_mode = "RGBA"; scn.render.filepath = OUT; bpy.ops.render.render(write_still=True)
