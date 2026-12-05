import bpy, sys
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
src, png, out = sys.argv[sys.argv.index("--")+1:][:3]
bpy.ops.wm.open_mainfile(filepath=S + src)
img = bpy.data.images["head_a_photo"]
img.unpack(method='REMOVE') if img.packed_file else None
img.filepath = S + png; img.source = 'FILE'; img.reload(); img.colorspace_settings.name = 'sRGB'; img.pack()
print("size", img.size[:], "packed", img.packed_file is not None)
bpy.ops.wm.save_as_mainfile(filepath=S + out)
