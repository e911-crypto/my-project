import bpy,os,sys
from mathutils import Vector
R=os.environ['R']; f=sys.argv[1]
with bpy.data.libraries.load(f) as (s,d): d.objects=[o for o in s.objects if '561-54-86625' in o or 'ladder_rh@561-54-8B370' in o]
for o in d.objects:
    P=[o.matrix_basis@v.co for v in o.data.vertices]; print(o.name,len(o.data.polygons),[m.name for m in o.data.materials]); 
    top=[(round(p.x,3),round(p.z,3),round(-p.y,3)) for p in P if p.z>2.8]; print('  верх:',sorted(set(top))[:40])
