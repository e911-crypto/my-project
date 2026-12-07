"""Быстрые виды позы (Workbench, серый) или Cycles (кожа): несколько ракурсов в один лист.
python pose_views.py -- in.blend out.png "az:el,az:el,..."  (az 0 — спереди, со стороны лица; 90 — левый бок)
env: ENG=WB|CY, SPP, RES, DIST, FLOOR=1, LEGG=1 (лосины цветом), TOP=1 (топ цветом)"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.open_mainfile(filepath=a[0]); sc = bpy.context.scene
bo = bpy.data.objects["body_hunter"]; dg = bpy.context.evaluated_depsgraph_get()
P = np.array([bo.matrix_world @ v.co for v in bo.evaluated_get(dg).data.vertices]); lo, hi = P.min(0), P.max(0); c = Vector(((lo + hi) / 2).tolist())
R = float(np.linalg.norm(hi - lo)) / 2
if E("FLOOR", "1") == "1":
    bpy.ops.mesh.primitive_plane_add(size=6, location=(c.x, c.y, lo[2] - 0.0005)); fl = bpy.context.object
    m = bpy.data.materials.new("floor"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.36, 0.42, 1) if E("ENG", "WB") == "CY" else (0.5, 0.5, 0.5, 1); fl.data.materials.append(m)
if E("MARK", "0") == "1" and os.path.exists(a[0] + ".bad.json"):
    import json; bad = json.load(open(a[0] + ".bad.json")); em = bo.evaluated_get(dg).data if False else bo.data
    vv = [bo.matrix_world @ v.co for v in em.vertices]; fs = [em.polygons[i].vertices[:] for i in bad]
    mk = bpy.data.meshes.new("mark"); mk.from_pydata([tuple(v) for v in vv], [], fs); mo = bpy.data.objects.new("mark", mk); sc.collection.objects.link(mo); mo.color = (1, 0, 0, 1)
    mo.show_in_front = True
eng = E("ENG", "WB"); res = int(E("RES", "560"))
if eng == "WB":
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.8, 0.8, 0.8); sh.show_cavity = True; sh.show_shadows = True
    if E("MARK", "0") == "1": sh.color_type = 'OBJECT'; bo.color = (0.8, 0.8, 0.8, 1)
    if E("NOHAIR", "0") == "1" and "hair_bob" in bpy.data.objects: bpy.data.objects["hair_bob"].hide_render = True
    if "hair_bob" in bpy.data.objects: pass
else:
    sc.render.engine = 'CYCLES'; sc.cycles.samples = int(E("SPP", "64")); sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
    if E("LEGG", "0") == "1" or E("TOP", "0") == "1":
        import importlib.util; sp = importlib.util.spec_from_file_location("outfit", S + "work/outfit_mat.py"); md = importlib.util.module_from_spec(sp); sp.loader.exec_module(md); md.apply(bo, legg=E("LEGG", "0") == "1", top=E("TOP", "0") == "1")
sc.render.resolution_x = res; sc.render.resolution_y = int(res * 0.75); sc.render.film_transparent = False
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
views = [tuple(float(x) for x in v.split(":")) for v in a[2].split(",")]; ims = []
for az, el in views:
    t, e = math.radians(az), math.radians(el); D = float(E("DIST", str(R * 3.2)))
    pos = c + Vector((math.sin(t) * math.cos(e) * D, -math.cos(t) * math.cos(e) * D, math.sin(e) * D))
    cam.location = pos; cam.rotation_euler = (c - pos).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
    sc.render.filepath = S + "reom/_pv.png"; bpy.ops.render.render(write_still=True)
    im = Image.open(S + "reom/_pv.png").convert("RGB"); ImageDraw.Draw(im).text((8, 8), "%d/%d" % (az, el), fill=(0, 0, 0)); ims.append(im)
n = len(ims); cols = min(n, int(E("COLS", "3"))); rows = (n + cols - 1) // cols; W, H = ims[0].size
sheet = Image.new("RGB", (W * cols, H * rows), (255, 255, 255))
for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * W, (i // cols) * H))
sheet.save(a[1]); print("сохранено", a[1], sheet.size)
