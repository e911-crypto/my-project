import bpy, os, numpy as np
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/all.blend"); bpy.context.view_layer.update(); import hd785_tx_case as C
def geo(o):
    me=o.data; n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get("co",v); m=np.array(o.matrix_world); P=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]; return np.stack([P[:,0],P[:,2],-P[:,1]],1)*1e3
for u0 in (154,354,1000):
    T=[]
    for o in bpy.data.objects:
        if o.type!="MESH" or o.users_collection[0].name not in("inner","tx") or o.name.startswith(("tx_case","tx_rear_case")): continue
        P=geo(o); k=abs(P[:,0]-u0)<11
        if k.any(): r=np.hypot(P[k,1],P[k,2]); T.append((r.max(),o.name[:46],P[k,0].min(),P[k,0].max()))
    print("датчик u",u0,[("%.1f"%a,b,"u %.0f…%.0f"%(c,d)) for a,b,c,d in sorted(T,reverse=True)[:5]])
h=[o for o in bpy.data.objects if o.name.startswith("wiring_harness")][0]; P=geo(h); f=C.rear_field(P); k=f<-.5; print("жгут в заднем корпусе",k.sum(),"наиб %.1f"%f.min(),P[k].min(0).round(0),P[k].max(0).round(0))
