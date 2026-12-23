"""bb.py <blend> <regex> — габарит деталей в осях двигателя (x; y вверх; z к L.H.), мм."""
import bpy, sys, re, numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update(); r=re.compile(sys.argv[2])
for o in sorted(bpy.data.objects,key=lambda o:o.name):
    if o.type=="MESH" and r.search(o.name):
        v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",v); v=v.reshape(-1,3)@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3]
        a,b=v.min(0)*1e3,v.max(0)*1e3; print("%-52s x %6.0f…%-6.0f y %6.0f…%-6.0f z %6.0f…%-6.0f"%(o.name[:52],a[0],b[0],a[2],b[2],-b[1],-a[1]))
