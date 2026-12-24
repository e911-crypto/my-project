import bpy,sys,os,re,numpy as np,bmesh
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
def tree(o):
    b=bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); t=BVHTree.FromBMesh(b); c=np.array([f.calc_center_median() for f in b.faces])*1e3; P=np.array([v.co for v in b.verts])*1e3; b.free(); return t,c,P
O=[o for o in bpy.data.objects if o.type=="MESH"]; T={}
for q in sys.argv[2:]:
    a,b=q.split("~"); A=[o for o in O if re.search(a,o.name)]; B=[o for o in O if re.search(b,o.name)]
    for x in A:
        for y in B:
            if x is y: continue
            for z in (x,y):
                if z.name not in T: T[z.name]=tree(z)
            tx,ty=T[x.name],T[y.name]
            if (tx[2].min(0)>ty[2].max(0)).any() or (ty[2].min(0)>tx[2].max(0)).any(): continue
            p=tx[0].overlap(ty[0])
            if p:
                c=tx[1][[i for i,_ in p]]; l,h=c.min(0),c.max(0); g=lambda P:"u%.0f w%.0f v%.0f"%((P.min(0)[0]+P.max(0)[0])/2,-(P.min(0)[1]+P.max(0)[1])/2,(P.min(0)[2]+P.max(0)[2])/2)
                print(x.name[:40],"~",y.name[:40],len(p),"| u %.1f…%.1f w %.1f…%.1f v %.1f…%.1f"%(l[0],h[0],-h[1],-l[1],l[2],h[2]),"| центр 1:",g(tx[2]),"2:",g(ty[2]) if len(ty[2])<4000 else "")
