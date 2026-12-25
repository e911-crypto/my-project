import bpy,os
R=os.environ['R']
with bpy.data.libraries.load(R+'/show/show_v23.blend') as (s,d): d.collections=[c for c in s.collections if c in('wheel_front','wheel_outer','wheel_inner')]
for c in d.collections:
    t=0
    for o in c.objects: t+=len(o.data.loops)-2*len(o.data.polygons)
    print(c.name,len(c.objects),t/1e6,sorted({o.name.split('@')[0].split('.')[0] for o in c.objects})[:20])
    lo=[min((o.matrix_basis@__import__('mathutils').Vector(b))[i] for o in c.objects for b in o.bound_box) for i in range(3)]; hi=[max((o.matrix_basis@__import__('mathutils').Vector(b))[i] for o in c.objects for b in o.bound_box) for i in range(3)]; print([round(x,3) for x in lo],[round(x,3) for x in hi])
