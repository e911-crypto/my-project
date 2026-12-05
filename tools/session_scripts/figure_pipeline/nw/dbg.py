import bpy, numpy as np
S="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S+"nw/figure_new.blend")
for o in bpy.data.objects: print(o.name, o.type, o.hide_render, o.parent.name if o.parent else None, [m.name if m else None for m in getattr(o.data,'materials',[])][:4])
d=bpy.data.objects.get("decal_L")
if d:
    co=np.array([(d.matrix_world@v.co)[:] for v in d.data.vertices]); e=bpy.data.objects["eye_L"]; c=np.array(e.matrix_world.translation)
    print("decal r mm", (np.linalg.norm(co-c,axis=1)*1000).round(3)[:5], "eye r", np.linalg.norm(np.array(e.data.vertices[0].co))*1000, "scale",e.scale[:], d.scale[:])
    print("decal bbox",co.min(0).round(4),co.max(0).round(4)); uv=np.array([l.uv[:] for l in d.data.uv_layers[0].data]); print("uv",uv.min(0),uv.max(0))
    img=d.data.materials[0].node_tree.nodes; print([ (n.type, getattr(n,'image',None) and (n.image.size[:], n.image.alpha_mode, n.image.channels)) for n in img])
