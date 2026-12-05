import bpy
S="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S+"nw/figure_new.blend")
bpy.data.objects["lashes"].hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=S+"nw/tmp_nolash.blend")
