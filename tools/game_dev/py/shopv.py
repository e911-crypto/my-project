"""Глиняный лист предметов цеха: shopv.py <glb> <выход.png> — каждый узел в своей клетке"""
import sys, bpy, numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1]); s = bpy.context.scene
C = dict(yel=(.75,.48,.03,.4), steel=(.42,.43,.45,.3), chrome=(.7,.7,.72,.15), rubber=(.03,.03,.032,.7), red=(.5,.03,.02,.4), wood=(.45,.28,.13,.6), black=(.03,.03,.033,.5), cord=(.02,.02,.02,.5), cordo=(.8,.25,.02,.5), hose=(.05,.16,.5,.45), grey=(.28,.29,.3,.45), lens=(.85,.86,.88,.1), white=(.8,.8,.8,.5), label=(.8,.78,.7,.5), card=(.5,.35,.2,.8), rust=(.25,.1,.05,.8), rag=(.55,.52,.46,.9), ragd=(.2,.22,.3,.9), galv=(.5,.52,.54,.35), oil=(.01,.008,.005,.05), saw=(.65,.48,.28,.95), bristle=(.12,.12,.13,.8), cover=(.02,.05,.2,.6), clear=(.6,.65,.68,.1), screen=(.1,.3,.6,.2))
for m in bpy.data.materials:
    c = C.get(m.name.split(".")[0], (.8,0,.8,.5)); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(b.outputs[0], o.inputs[0]); b.inputs["Base Color"].default_value = (*c[:3], 1); b.inputs["Roughness"].default_value = c[3]; b.inputs["Metallic"].default_value = 1. if m.name.split(".")[0] in ("steel","chrome","galv") else 0.
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.8,.85,.92,1); w.node_tree.nodes["Background"].inputs[1].default_value = .7
l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); l.data.energy = 2.6; l.data.angle = .1; l.rotation_euler = (.7, .1, .6); s.collection.objects.link(l)
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -.001)); g = bpy.context.object; mg = bpy.data.materials.new("gr"); g.data.materials.append(mg); mg.use_nodes = True; mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.35,.35,.35,1)
c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); s.collection.objects.link(co); s.camera = co; c.clip_start = .01; c.angle = .6
s.render.engine = "CYCLES"; s.cycles.samples = 24; s.cycles.use_denoising = False; s.render.resolution_x = 460; s.render.resolution_y = 400; s.view_settings.view_transform = "Standard"
P = [o for o in s.objects if o.type == "MESH" and o is not g]; only = sys.argv[3].split(",") if len(sys.argv) > 3 else None; names = []
root = lambda o: o if o.parent is None or o.parent.type != "MESH" and o.parent.parent is None and o.parent.name == "root" else o
for o in P: o.hide_render = True
grp = {}
for o in P: grp.setdefault((o.parent.name if o.parent and o.parent.type == "EMPTY" else o.name).split(".")[0], []).append(o)
import cv2, os; T = []
for k, L in grp.items():
    if only and k not in only: continue
    for o in L: o.hide_render = False
    B = np.array([o.matrix_world @ Vector(v) for o in L for v in o.bound_box]); a, b = B.min(0), B.max(0); m = (a + b) / 2; r = np.linalg.norm(b - a) / 2; g.location.z = a[2] - .001 if k == "sling" else -.001
    d = Vector((-.62, -1.0, .62)).normalized(); co.location = Vector(m) + d * r / np.sin(.27); co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); s.render.filepath = "/tmp/claude-0/s/718508550657/scratchpad/m48/v/_t.png"; bpy.ops.render.render(write_still=True)
    im = cv2.imread(s.render.filepath); cv2.putText(im, k, (8, 24), 0, .7, (0, 0, 160), 2); T.append(im)
    for o in L: o.hide_render = True
n = 5; T += [np.full_like(T[0], 255)] * (-len(T) % n); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(T[i:i + n]) for i in range(0, len(T), n)]))
