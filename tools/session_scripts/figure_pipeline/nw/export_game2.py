import bpy, os, sys
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "nw/figure_sit_game.blend")
OUT = "/home/user/my-project/game/assets/heads/figure_sit.glb"
src = open(S + "nw/export_game.py").read(); a = src.index("CHAIR = os.environ.get"); b = src.index("bpy.ops.wm.save_as_mainfile(filepath=S + \"nw/figure_sit_game.blend\")")
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = False; o.hide_set(False)
exec(src[a:b])
