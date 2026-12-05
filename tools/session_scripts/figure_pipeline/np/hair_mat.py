import bpy, sys
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
src, out = sys.argv[sys.argv.index("--")+1:][:2]
bpy.ops.wm.open_mainfile(filepath=S + src)
h = bpy.data.objects["Hair_long01"]; m = h.data.materials[0]
m.use_nodes = True; nt = m.node_tree
bsdf = nt.nodes["Principled BSDF"]
t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images["long01_diffuse"]; t.interpolation = 'Cubic'
nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
try: m.surface_render_method = 'DITHERED'
except Exception as e: print("srm", e)
try: m.blend_method = 'HASHED'
except Exception as e: pass
m.use_backface_culling = False
bpy.ops.wm.save_as_mainfile(filepath=S + out)
print("ok")
