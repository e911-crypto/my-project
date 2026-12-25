"""Обзор обстановки без потолка (Cycles, процессор): preview.py <geo.pkl> <signs.png> <вывод.png> x0 x1 z0 z1 [наклон°] [azim°] — 2560×1440, вид сверху под углом."""
import sys, os, pickle, math, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bpy, rm_mats, rm_tools; from mathutils import Vector
G = pickle.load(open(sys.argv[1], "rb")); x0, x1, z0, z1 = map(float, sys.argv[4:8]); tilt = float(sys.argv[8]) if len(sys.argv) > 8 else 28.0; az = float(sys.argv[9]) if len(sys.argv) > 9 else 0.0; R = G["R"]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; img = bpy.data.images.load(sys.argv[2])
B = lambda P: np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); mats = []
for k in R.mats:
    m = bpy.data.materials.new(k); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; M = rm_mats.MATS.get(k, {})
    if k.startswith("scan_"): c = (0.35, 0.33, 0.3)
    else: c = tuple(float(q) ** 2.2 for q in M.get("c", (0.5, 0.5, 0.5)))
    if k.startswith("scan_") and any(q in k for q in ("pachira", "anthur", "calath", "fern")): c = (0.08, 0.17, 0.05)
    p.inputs["Base Color"].default_value = (*c, 1); p.inputs["Roughness"].default_value = 0.6
    if k.startswith("signa"): t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.links.new(t.outputs[0], p.inputs["Base Color"])
    if M.get("glass"): p.inputs["Alpha"].default_value = 0.25
    mats.append(m)
pad = 0.4; n = 0; P_, F_, M_, U_ = [], [], [], []
for c in R.items:
    if c["kind"] == "ceil" or c["name"].startswith(("потолок", "каркас потолка", "светильник", "лоток кабельный")): continue
    q = c["P"]; f = c["F"].astype(int)
    if c["kind"] == "arch": q = np.array(q, float); fl0 = 3.43 if q[:, 1].min() > 3.0 else 0.39; q[:, 1] = np.minimum(q[:, 1], fl0 + 1.15)      # стены срезаны на 1,15 м — не загораживают
    k = q[f].mean(1); s = (k[:, 0] > x0 - pad) & (k[:, 0] < x1 + pad) & (k[:, 2] > z0 - pad) & (k[:, 2] < z1 + pad)
    if not s.any(): continue
    P_.append(q); F_.append(f[s] + n); M_.append(c["M"][s].astype(int)); U_.append(c["UV"]); n += len(q)
P = np.concatenate(P_); F = np.concatenate(F_); M = np.concatenate(M_); U = np.concatenate(U_); me = bpy.data.meshes.new("a"); me.vertices.add(len(P)); me.vertices.foreach_set("co", B(P).astype("f4").ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype("i4").ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype="i4")); me.polygons.foreach_set("material_index", M.astype("i4")); [me.materials.append(m) for m in mats]
l = me.uv_layers.new(name="u"); uv = U[F.ravel()].copy(); uv[:, 1] = 1 - uv[:, 1]; l.data.foreach_set("uv", uv.astype("f4").ravel()); me.update(); sc.collection.objects.link(bpy.data.objects.new("a", me))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.95, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
s = bpy.data.lights.new("s", "SUN"); s.energy = 2.6; s.angle = 0.02; o = bpy.data.objects.new("s", s); o.rotation_euler = (math.radians(28), math.radians(-24), 0); sc.collection.objects.link(o)
c = bpy.data.cameras.new("c"); c.type = "ORTHO"; W, H = x1 - x0, z1 - z0; t = math.radians(tilt); c.ortho_scale = max(W, (H * math.cos(t) + 2.8 * math.sin(t)) * 16 / 9) * 1.02; co = bpy.data.objects.new("c", c); y = P[:, 1].min() + 1.2; q = Vector(((x0 + x1) / 2, -(z0 + z1) / 2, y)); d = Vector((0, -math.sin(t), math.cos(t))); co.rotation_euler = (t, 0, math.radians(az))
import mathutils; d.rotate(mathutils.Euler((0, 0, math.radians(az)))); co.location = q + d * 40; c.clip_end = 100; sc.collection.objects.link(co); sc.camera = co
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = 10; cy.max_bounces = 2; cy.diffuse_bounces = 1; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; sc.view_settings.view_transform = "Standard"; sc.render.resolution_x, sc.render.resolution_y = 2560, 1440; crop = [float(v) for v in sys.argv[10].split(",")] if len(sys.argv) > 10 else None      # вырезка в родном размере: доли кадра x0,x1,y0,y1 (y снизу)
if crop: sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = crop
cy.use_auto_tile = True; cy.tile_size = 512; sc.render.use_persistent_data = False; sc.render.threads_mode = "FIXED"; sc.render.threads = 2; sc.render.filepath = sys.argv[3]; bpy.ops.render.render(write_still=True); print("готово", len(F))
