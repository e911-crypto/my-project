import bpy, sys
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
facepng, hairpng, out = sys.argv[sys.argv.index("--")+1:][:3]
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_best.blend")
img = bpy.data.images["head_a_photo"]
if img.packed_file: img.unpack(method='REMOVE')
img.filepath = S + facepng; img.source = 'FILE'; img.reload(); img.colorspace_settings.name = 'sRGB'; img.pack()
hi = bpy.data.images.load(S + hairpng); hi.alpha_mode = 'STRAIGHT'; hi.colorspace_settings.name = 'sRGB'; hi.pack(); hi.use_fake_user = True
h = bpy.data.objects["Hair_long01"]; m = h.data.materials[0]
m.use_nodes = True; nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
t = nt.nodes.new("ShaderNodeTexImage"); t.image = hi; t.interpolation = 'Cubic'
nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
try: m.surface_render_method = 'DITHERED'
except Exception as e: print("srm", e)
m.use_backface_culling = False
bpy.ops.wm.save_as_mainfile(filepath=S + out); print("built", out)
