import bpy,os,numpy as np,re
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ['R']
with bpy.data.libraries.load(R+'/v23/cut.blend') as (s,d): d.objects=[n for n in s.objects if n.startswith('frame_weldment') or 'harness_angle' in n or '01010-82475@J3210' in n or 'E0200-012003' in n and 'bolt' in n or '561-46-8A780' in n]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
mc=lambda v:np.array((v.x,v.z,-v.y))
def data(o):
    M=o.matrix_world; return [M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]
fw=[o for o in d.objects if o.name.startswith('frame_weldment')][0]; V,F=data(fw); T=BVHTree.FromPolygons(V,F)
for o in d.objects:
    if 'harness_angle' in o.name or '82475' in o.name:
        v,f=data(o); t=BVHTree.FromPolygons(v,f); pr=T.overlap(t)
        if not pr: continue
        a=np.array([mc(sum((V[i] for i in F[k]),Vector())/len(F[k])) for k,_ in pr]); b=np.array([mc(v[i]) for _,k in pr for i in f[k]]); P=np.array([mc(q) for q in v])
        print(o.name,'деталь',P.min(0).round(3),P.max(0).round(3),'| грани рамы',a.min(0).round(3),a.max(0).round(3),'| вершины детали',b.min(0).round(3),b.max(0).round(3),len(pr))
