import bpy,os
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ["R"]+"/tx/fx/bn.blend"); D=bpy.data.objects
T=lambda o:([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
for a,b in (("hose@561-03-83180","hose_overflow"),("clip@04434-51410@C0120-009001.008","hose_overflow"),("clip@04434-51410@C0120-009001.003","hose@561-03-83180"),("tee@561-03-81340","hood_stay")):
    for p in [o for o in D if o.name.startswith(a)]:
        for q in [o for o in D if o.name.startswith(b)]:
            va,fa=T(p); vb,fb=T(q); h=BVHTree.FromPolygons(va,fa).overlap(BVHTree.FromPolygons(vb,fb))
            if h:
                P=[va[i] for f,_ in h for i in fa[f]]; Q=[vb[i] for _,f in h for i in fb[f]]; bx=lambda L:[(round(min(w[i] for w in L),3),round(max(w[i] for w in L),3)) for i in range(3)]
                print("ИТОГ",p.name,"×",q.name,len(h),"место b",bx(Q),"габарит a",bx(va),"b",bx(vb))
