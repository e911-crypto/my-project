"""probe.py <blend> <regex> 'x,y,z>dx,dy,dz;…' — луч по выбранным деталям (мм, оси двигателя): точка попадания и имя."""
import bpy,sys,re,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
with bpy.data.libraries.load(sys.argv[1]) as (s,d): d.objects=[n for n in s.objects if re.search(sys.argv[2],n)]
sc=bpy.context.scene
for o in d.objects: sc.collection.objects.link(o)
bpy.context.view_layer.update(); T=[]
for o in d.objects:
    if o.type!="MESH": continue
    v=[o.matrix_world@q.co for q in o.data.vertices]; T.append((o.name,BVHTree.FromPolygons(v,[tuple(p.vertices) for p in o.data.polygons])))
for q in sys.argv[3].split(";"):
    a,b=[[float(k) for k in t.split(",")] for t in q.split(">")]; O=Vector((a[0],-a[2],a[1]))/1000; D=Vector((b[0],-b[2],b[1])).normalized(); best=None
    for n,t in T:
        h=t.ray_cast(O,D)
        if h[0] is not None and (best is None or h[3]<best[0]): best=(h[3],n,h[0])
    print(q,"->",None if best is None else (best[1].split("@")[0],[round(best[2].x*1000,1),round(best[2].z*1000,1),round(-best[2].y*1000,1)]))
