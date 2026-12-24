import bpy, os, numpy as np
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/all.blend"); bpy.context.view_layer.update()
def get(n): 
    o=next(o for o in bpy.data.objects if n in o.name); P=np.array([(o.matrix_world@v.co)[:] for v in o.data.vertices])*1e3; return o.name,P
for n in ("71040-C1","72121@","tx_out_shaft@","71050-C1"):
    nm,P=get(n); r=np.hypot(P[:,1],P[:,2]); u=P[:,0]; print(nm,"u",u.min().round(1),u.max().round(1))
    for a in np.arange(700,860,6.):
        q=r[(u>=a)&(u<a+6)]
        if len(q): print("  %d: r %.1f…%.1f (%d)"%(a,q.min(),q.max(),len(q)),end="")
    print()
