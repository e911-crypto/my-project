import bpy
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_eyes.blend")
img = bpy.data.images["head_a_photo"]
new = bpy.data.images.load(S + "head_a_nose_v4.png")
new.scale(img.size[0], img.size[1])
img.scale(img.size[0], img.size[1])
img.pixels = new.pixels[:]
img.update()
bpy.ops.wm.save_as_mainfile(filepath=S + "figure_head_final_v4.blend")
print("saved", img.size[:])
