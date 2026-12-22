import bpy,re,numpy as np
import sys; P=sys.argv[1]   # eng.blend
pat=re.compile(r'6219-21-4110|6219-11-6110|6215-11-6120|561-01-61121|^turbo_housing|^pan@|head@|head_cover|cover@62|B0000-015002|cylinder_block|intake_man|exhaust_man|manifold|front_cover|6215-21-3710|561-01-81211|^fan|pulley|A5060|A5030|breather|A1650|J3510|damper|flywheel|gear_case|exh')
with bpy.data.libraries.load(P,link=False) as (a,b):
    b.objects=[n for n in a.objects if pat.search(n) and not re.match(r'(bolt|washer|stud|nut|oring|weld)',n) and 'bolt' not in n and 'washer' not in n]
for o in b.objects:
    if o: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
D={}; 
for o in b.objects:
    if not o or o.type!='MESH' or not len(o.data.vertices): continue
    me=o.data; v=np.empty(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)
    M=np.array(o.matrix_world); v=v@M[:3,:3].T+M[:3,3]
    me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,'i4'); me.loop_triangles.foreach_get('vertices',t)
    D[o.name]=(v.astype('f4'),t.reshape(-1,3))
np.savez('eng.npz',**{k+'|v':x[0] for k,x in D.items()},**{k+'|t':x[1] for k,x in D.items()})
for k,x in sorted(D.items(),key=lambda q:-np.prod(np.ptp(q[1][0],0)))[:60]:
    print(k[:58].ljust(58),x[0].min(0).round(3),x[0].max(0).round(3))
