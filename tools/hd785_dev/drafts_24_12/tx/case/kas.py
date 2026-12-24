import bpy,os,numpy as np
from mathutils import Vector
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/all3.blend"); dg=bpy.context.evaluated_depsgraph_get()
O={o.name:o for o in bpy.data.objects if o.type=="MESH"}
def P(o): v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",v); m=np.array(o.matrix_world); v=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]; return np.c_[v[:,0],v[:,2],-v[:,1]]*1000
case=P(O["tx_case@561-15-81031@F3300-008018A"]); rc=np.hypot(case[:,1],case[:,2])
for n in ("collar@561-15-71261@F3300-008013","plate@561-15-71160@F3300-008011"):
    p=P(O[n]); r=np.hypot(p[:,1],p[:,2]); print(n[:20],"u %.2f…%.2f r %.2f…%.2f"%(p[:,0].min(),p[:,0].max(),r.min(),r.max()))
m=(abs(case[:,0]-275.2)<6)&(rc<116)&(rc>95); print("корпус у обоймы: u",case[m,0].min().round(2) if m.any() else "",case[m,0].max().round(2) if m.any() else "","r",rc[m].min().round(2) if m.any() else "")
b=(abs(case[:,1]+57.9)<4)&(abs(case[:,2]+89.2)<4)&(case[:,0]>268)&(case[:,0]<283); print("точки корпуса рядом:",np.c_[case[b],rc[b]].round(2)[:8].tolist())
m=(rc>268)&(rc<292)&(case[:,0]>410)&(case[:,0]<428); h=np.histogram(case[m,0],bins=np.arange(410,428.5,.5)); print("u у посадки 71160:",[(float(a),int(c)) for a,c in zip(h[1],h[0]) if c>200])
