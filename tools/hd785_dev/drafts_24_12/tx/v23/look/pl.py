import bpy,os
from mathutils import Vector
with bpy.data.libraries.load(os.environ['R']+'/show/show_v23.blend') as (s,d): d.objects=[o for o in s.objects if '09693-00630' in o or '@U0100-044' in o or o.startswith('cab_mark') or o.startswith('lamp_marker')]
for o in d.objects:
    b=[o.matrix_basis@Vector(q) for q in o.bound_box]; f=lambda i,s=1:'%.3f…%.3f'%tuple(sorted((min(s*v[i] for v in b),max(s*v[i] for v in b)))); print(o.name[:56].ljust(56),'x',f(0),'y',f(2),'z',f(1,-1),[m.name for m in o.data.materials])
