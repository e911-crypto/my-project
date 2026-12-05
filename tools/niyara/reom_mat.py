import bpy, os
S = "/tmp/claude-0/s/704453742176/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + os.environ.get("SRC", "reom/fit.blend"))
o = bpy.data.objects["cm_reom"]
# ---- затенение под подбородком и на шее (как на изображении: свет сверху-спереди, челюсть закрывает шею): доля открытого неба по вершинам
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
me = o.data; co = np.array([v.co[:] for v in me.vertices]); nrm = np.array([v.normal[:] for v in me.vertices]); me.calc_loop_triangles()
tri = np.array([t.vertices[:] for t in me.loop_triangles]); tmat = np.array([t.material_index for t in me.loop_triangles]); bvh = BVHTree.FromPolygons(co.tolist(), tri[tmat >= 3].tolist())
eyes = co[np.unique(tri[tmat <= 2])]; ZE = float(eyes[:, 2].mean()); L = np.array([0.0, -0.45, 0.89]); rng = np.random.default_rng(1); dirs = []
while len(dirs) < 40:
    d = rng.normal(size=3); d /= np.linalg.norm(d)
    if d @ L > 0.55: dirs.append(d)
ao = np.ones(len(co)); zone = np.nonzero((co[:, 2] < ZE - 0.085) & (co[:, 2] > ZE - 0.26) & (co[:, 1] < 0.10))[0]
for i in zone:
    p_ = Vector(co[i] + nrm[i] * 0.002); free = sum(1 for d in dirs if bvh.ray_cast(p_, Vector(d), 0.25)[0] is None); ao[i] = free / len(dirs)
ao = 0.50 + 0.50 * ao ** 0.8; ca = me.color_attributes.get("ao") or me.color_attributes.new("ao", 'FLOAT_COLOR', 'POINT')
for i, d_ in enumerate(ca.data): d_.color = (ao[i], ao[i], ao[i], 1.0)
print("затенение под подбородком: вершин %d, самая тёмная %.2f, средняя в зоне %.2f" % (len(zone), ao[zone].min(), ao[zone].mean()))
def skin(name, path):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path)
    EMI = float(os.environ.get("EMI", 0.5)); mu = nt.nodes.new("ShaderNodeMixRGB"); mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.0; mu.inputs[2].default_value = (1 - EMI, 1 - EMI, 1 - EMI, 1)
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "ao"; ma = nt.nodes.new("ShaderNodeMixRGB"); ma.blend_type = 'MULTIPLY'; ma.inputs[0].default_value = 1.0; nt.links.new(tx.outputs[0], ma.inputs[1]); nt.links.new(at.outputs["Color"], ma.inputs[2])
    nt.links.new(ma.outputs[0], mu.inputs[1]); nt.links.new(mu.outputs[0], b.inputs["Base Color"]); nt.links.new(ma.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = EMI      # свет с изображения уже в текстуре
    b.inputs["Roughness"].default_value = 0.62; b.inputs["Specular IOR Level"].default_value = 0.22; b.inputs["Subsurface Weight"].default_value = 0.12; b.inputs["Subsurface Radius"].default_value = (0.012, 0.006, 0.004); b.inputs["Subsurface Scale"].default_value = 0.3
    return m
for i, (n, p) in {3: ("ny_face", "reom/face_albedo.png"), 4: ("ny_torso", "reom/torso_albedo.jpg"), 5: ("ny_arms", "reom/arms_albedo.jpg"), 6: ("ny_legs", "reom/legs_albedo.jpg")}.items():
    o.data.materials[i] = skin(n, S + p)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=S + os.environ.get("DST", "reom/niyara_v1.blend"))
