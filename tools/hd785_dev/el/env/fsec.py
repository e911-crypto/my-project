"""Сечения рамы v3 сеткой лучей: fsec.py 'x,y,z dx,dy,dz' … — все попадания луча по frame_v3.blend (оси машины)."""
import bpy,sys; from mathutils import Vector as V; from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=(__import__("os").environ["HD785_WORK"]+"/frame/frame_v3.blend")); T=[]
for o in bpy.data.objects:
    if o.type=="MESH":
        o.data.calc_loop_triangles(); T.append((o.name,BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[t.vertices[:] for t in o.data.loop_triangles])))
b=lambda p:V((p[0],-p[2],p[1]))
for a in sys.argv[1:]:
    p,d=[tuple(map(float,q.split(","))) for q in a.split()]; h=[]; D=b(d).normalized()
    for n,t in T:
        q=b(p); s=0
        while s<1.2:
            r=t.ray_cast(q,D,1.2-s)
            if r[0] is None: break
            s+=r[3]+1e-5; q=b(p)+D*s; h.append((round(s,4),n[:22]))
    h.sort(); print(a,"→"," ".join("%.4f"%s for s,n in h[:14]))
