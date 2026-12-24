import bpy,os,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/fx/bn.blend") as (a,b): b.objects=[n for n in a.objects if n.startswith(("hose@561-03-83180","hood_stay@561-46-81681","washer@01643-31645","guard@561-84-8B320","clip@04434-51410@C0120-009001.008","clip@04434-51410@C0120-009001.007","tee@561-03-81340","hose@09483-10407","bolt@01010-81645"))]
def tri(o):
    me=o.data; me.calc_loop_triangles(); return BVHTree.FromPolygons([o.matrix_basis@v.co for v in me.vertices],[t.vertices for t in me.loop_triangles])
O={o.name:o for o in b.objects}; h=[o for n,o in O.items() if n.startswith("hose@561-03-83180")][0]; st=[o for n,o in O.items() if n.startswith("hood_stay")][0]
B=tri(st); v=np.array([k.co[:] for k in h.data.vertices])
for y in np.arange(2.68,3.0,0.02):
    w=v[abs(v[:,2]-y)<0.006]; 
    if not len(w): continue
    c=V(w.mean(0)); q=B.find_nearest(c); print("ИТОГ y %.2f ось 22 (%.4f, z %.4f) до стойки %.1f мм → (%.4f, %.4f, z %.4f) n (%.2f %.2f %.2f)"%(y,c.x,-c.y,q[3]*1000,q[0].x,q[0].z,-q[0].y,q[1].x,q[1].z,-q[1].y))
s=np.array([k.co[:] for k in st.data.vertices]); s=s[(s[:,0]<-0.99)&(s[:,2]<3.1)]
for y0 in np.arange(2.66,3.1,0.06):
    w=s[(s[:,2]>=y0)&(s[:,2]<y0+0.06)]
    if len(w): print("ИТОГ стойка y %.2f… x %.3f…%.3f z %.3f…%.3f (%d)"%(y0,w[:,0].min(),w[:,0].max(),-w[:,1].max(),-w[:,1].min(),len(w)))
for n,o in O.items():
    if n.startswith("washer") or n.startswith("bolt@01010-81645"):
        m=np.mean([(o.matrix_basis@k.co)[:] for k in o.data.vertices],0)
        if m[0]<-0.9 and 2.6<m[2]<3.1: print("ИТОГ",n[-22:],np.round(m,3))
g=[o for n,o in O.items() if n.startswith("guard@561-84-8B320")][0]; G=np.array([k.co[:] for k in g.data.vertices])
for z0,z1 in ((4.36,4.39),(4.54,4.58)):
    w=G[(G[:,0]<-1.0)&(-G[:,1]>z0)&(-G[:,1]<z1)&(G[:,2]>3.2)]; print("ИТОГ щит z",z0,z1,"x",np.round((w[:,0].min(),w[:,0].max()),4),"y",np.round((w[:,2].min(),w[:,2].max()),4))
