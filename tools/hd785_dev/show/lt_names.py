import bpy,sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
R=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.get('grp'): continue
    g=o['grp']
    if g not in('hub_L','hub_R','chassis'): continue
    P=[o.matrix_world@Vector(c) for c in o.bound_box]; X=[p.x for p in P];Y=[p.z for p in P];Z=[-p.y for p in P]
    b=(min(X),max(X),min(Y),max(Y),min(Z),max(Z))
    if g=='chassis':
        r=max(abs(b[2]-1.345),abs(b[3]-1.345),abs(b[4]+2.1),abs(b[5]+2.1))
        if r>0.85: continue
    if b[0]+b[1]<0: continue
    R.append((g,o.name)+tuple(round(v,3) for v in b))
import collections
D=collections.OrderedDict()
for r in sorted(R,key=lambda r:(r[0],r[2])):
    k=(r[0],r[1].split('.')[0]); 
    if k in D: D[k][0]+=1; D[k][1]=[min(D[k][1][i],r[2+i]) if i%2==0 else max(D[k][1][i],r[2+i]) for i in range(6)]
    else: D[k]=[1,list(r[2:])]
for k,v in D.items(): print(k[0],k[1],v[0],v[1])
