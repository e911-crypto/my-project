"""Перспективный вид помещения простыми материалами: view.py <geo.pkl> <signs.png> <вывод.png> x y z tx ty tz [fov] [ширина высота] — только проверка геометрии."""
import sys, os, pickle, math, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bpy, importlib; from mathutils import Vector
import rm_mats, rm_tools
try: import rm_shop_parts, rm_store_parts
except ImportError: pass
Z = np.load(sys.argv[1]); e = Vector(list(map(float, sys.argv[4:7]))); t = Vector(list(map(float, sys.argv[7:10]))); fov = float(sys.argv[10]) if len(sys.argv) > 10 else 70.0; W, H = (int(sys.argv[11]), int(sys.argv[12])) if len(sys.argv) > 12 else (1920, 1080)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; img = bpy.data.images.load(sys.argv[2]); B = lambda P: np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); mats = []
for k in Z['names'].tolist():
    m = bpy.data.materials.new(k); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; M = rm_mats.MATS.get(k, {}); c = (0.35, 0.33, 0.3) if k.startswith("scan_") else tuple(float(q) ** 2.2 for q in M.get("c", (0.5, 0.5, 0.5))); p.inputs["Base Color"].default_value = (*c, 1); p.inputs["Roughness"].default_value = max(0.3, M.get("r", 0.6)); 
    if k.startswith("signa"): x = m.node_tree.nodes.new("ShaderNodeTexImage"); x.image = img; m.node_tree.links.new(x.outputs[0], p.inputs["Base Color"])
    if M.get("glass"): p.inputs["Alpha"].default_value = 0.25
    if M.get("e"): p.inputs["Emission Color"].default_value = (*c, 1); p.inputs["Emission Strength"].default_value = float(M["e"])
    mats.append(m)
P, F, M, U = Z['P'], Z['F'], Z['M'], Z['U']; me = bpy.data.meshes.new("a"); me.vertices.add(len(P)); me.vertices.foreach_set("co", B(P).astype("f4").ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype("i4").ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype="i4")); me.polygons.foreach_set("material_index", M.astype("i4")); [me.materials.append(m) for m in mats]
l = me.uv_layers.new(name="u"); uv = U[F.ravel()].copy(); uv[:, 1] = 1 - uv[:, 1]; l.data.foreach_set("uv", uv.astype("f4").ravel()); me.update(); sc.collection.objects.link(bpy.data.objects.new("a", me))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.9, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
b = lambda v: Vector((v[0], -v[2], v[1])); c = bpy.data.cameras.new("c"); c.angle = math.radians(fov); c.clip_start = 0.02; co = bpy.data.objects.new("c", c); co.location = b(e); co.rotation_euler = (b(t) - b(e)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = 16; cy.max_bounces = 3; cy.diffuse_bounces = 2; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = float(os.environ.get("EV", "1.0")); sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.threads_mode = "FIXED"; sc.render.threads = 2; V_ = [q.split(":") for q in os.environ.get("CAMS", "").split() if q]          # CAMS="имя:x,y,z,tx,ty,tz,fov …" — несколько видов за один запуск
if not V_: sc.render.filepath = sys.argv[3]; bpy.ops.render.render(write_still=True)
for nm, q in V_:
    v = list(map(float, q.split(","))); e, t = Vector(v[:3]), Vector(v[3:6]); c.angle = math.radians(v[6] if len(v) > 6 else fov); co.location = b(e); co.rotation_euler = (b(t) - b(e)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = os.path.join(os.path.dirname(sys.argv[3]), "v_%s.png" % nm); bpy.ops.render.render(write_still=True)
