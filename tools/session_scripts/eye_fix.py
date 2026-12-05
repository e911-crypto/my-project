import bpy
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_fix.blend")
def lin(c): return tuple(((v/12.92) if v <= 0.04045 else ((v+0.055)/1.055)**2.4) for v in c)
iris = lin((0.42, 0.55, 0.67)); limb = lin((0.22, 0.32, 0.42))
for m in bpy.data.materials:
    if m.name in ("iris_L", "iris_R"):
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*iris, 1.0)
        print("set", m.name)
    if m.name in ("limbus_L", "limbus_R"):
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*limb, 1.0)
        print("set", m.name)
bpy.ops.wm.save_as_mainfile(filepath=S + "figure_head_eyes.blend")
print("saved")
