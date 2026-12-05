import bpy, os
S = "/tmp/claude-0/s/704453742176/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + os.environ.get("SRC", "reom/fit.blend"))
o = bpy.data.objects["cm_reom"]
def skin(name, path):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path); nt.links.new(tx.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.48; b.inputs["Subsurface Weight"].default_value = 0.12; b.inputs["Subsurface Radius"].default_value = (0.012, 0.006, 0.004); b.inputs["Subsurface Scale"].default_value = 0.3
    return m
for i, (n, p) in {3: ("ny_face", "reom/face_albedo.png"), 4: ("ny_torso", "reom/torso_albedo.jpg"), 5: ("ny_arms", "reom/arms_albedo.jpg"), 6: ("ny_legs", "reom/legs_albedo.jpg")}.items():
    o.data.materials[i] = skin(n, S + p)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=S + os.environ.get("DST", "reom/niyara_v1.blend"))
