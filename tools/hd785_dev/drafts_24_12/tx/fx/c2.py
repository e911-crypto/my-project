import bpy,os
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ["R"]+"/tx/fx/bn.blend"); D=bpy.data.objects
T=lambda o:([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
for a,b in (("hood_stay@561-46-81681","tee@561-03-81340"),("hood_stay@561-46-81681","clamp@07281-10167"),("side_cover_slant@561-89-85141@M3142-003001","hose_overflow"),("side_cover_slant@561-89-85141@M3142-003001","clip@04434-51410@C0120-009001.004"),("engine_hood","bolt@01010-81220@НЕТ")):
    for p in [o for o in D if o.name.startswith(a)]:
        for q in [o for o in D if o.name.startswith(b)]:
            va,fa=T(p); vb,fb=T(q); h=BVHTree.FromPolygons(va,fa).overlap(BVHTree.FromPolygons(vb,fb))
            if h:
                P=[va[i] for f,_ in h for i in fa[f]]; Q=[vb[i] for _,f in h for i in fb[f]]; bx=lambda L:[(round(min(w[i] for w in L),3),round(max(w[i] for w in L),3)) for i in range(3)]
                print("ИТОГ",p.name,"×",q.name,len(h),"место b",bx(Q),"габарит a",bx(va),"b",bx(vb))
