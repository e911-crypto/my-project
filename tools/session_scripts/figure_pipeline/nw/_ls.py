import bpy,sys
S="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S+"nw/figure_grt_168.blend")
for o in bpy.data.objects:
    print(o.name,o.type,len(o.data.vertices) if o.type=='MESH' else '', [m.type for m in o.modifiers], [m.name for m in o.data.materials] if o.type=='MESH' else '')
b=bpy.data.objects["mh_body"]; print([g.name for g in b.vertex_groups])
