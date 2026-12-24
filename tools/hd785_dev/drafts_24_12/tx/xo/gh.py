import bpy,os,numpy as np
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
def get(f,k):
    with bpy.data.libraries.load(R+f) as (a,b): b.objects=[n for n in a.objects if k in n]
    return [o for o in b.objects if o]
A=get("/tx/fx/cw.blend","8B320")[0]; B=[o for o in get("/tx/fx/gd.blend","hood_stay@561-46-81681")][0]
def T(o): m=o.matrix_basis; return [m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]
va,fa=T(A); vb,fb=T(B); ta=BVHTree.FromPolygons(va,fa); tb=BVHTree.FromPolygons(vb,fb)
pr=ta.overlap(tb); q=np.array([sum((vb[i] for i in fb[j]),va[0]*0)/len(fb[j]) for _,j in pr]); p=np.array([sum((va[i] for i in fa[j]),va[0]*0)/len(fa[j]) for j,_ in pr])
print("пар граней",len(pr)); 
for n,k in (("щиток",p),("стойка",q)):
    m=np.c_[k[:,0],k[:,2],-k[:,1]]
    for s in (1,-1):
        u=m[m[:,0]*s>0]
        if len(u): print(n,"борт",s,np.round(u.min(0),3),np.round(u.max(0),3),len(u))
for n,k in (("щиток",va),("стойка",vb)): k=np.array([v[:] for v in k]); k=np.c_[k[:,0],k[:,2],-k[:,1]]; print(n,"габарит",np.round(k.min(0),3),np.round(k.max(0),3))
