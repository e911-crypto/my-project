import bpy,numpy as np,math,sys
import hd785_tx_out as O
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
H=[h for h in O.case_holes() if len(h) in (4,5) and len(np.atleast_1d(h[0]))==3]
def near(p,ax=None):
    r=[]
    for h in H:
        q=np.array(h[0],float); d=np.linalg.norm(np.cross(np.array(p)-q,np.array(h[1],float)/np.linalg.norm(h[1])))
        r.append((round(float(d),1),[round(float(x),1) for x in q],[round(float(x),2) for x in h[1]],h[2],h[3]))
    return sorted(r,key=lambda x:x[0])
for n in ("bolt@01010-81030@F3300-008024.012","bolt@01010-81030@F3300-008024.005","bolt@01010-81020@F3300-008025"):
    o=bpy.data.objects[n]; v=np.array([list(o.matrix_world@x.co) for x in o.data.vertices])*1e3; v=np.stack([v[:,0],v[:,2],-v[:,1]],1)
    print(n,v.min(0).round(1),v.max(0).round(1)); c=(v.min(0)+v.max(0))/2
    for x in near(c)[:3]: print("   ",x)
