import bpy,re,numpy as np,sys
P=sys.argv[1]
with bpy.data.libraries.load(P,link=False) as (a,b):
    b.objects=[n for n in a.objects if re.search(r'561-03-81660|561-03-84301|600-645-7450|561-03-8[0-9]{4}@C0110|shroud|6215-31-8200|561-01-71140|6219-61-3710',n) and 'bolt' not in n]
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in b.objects:
    if o.type!='MESH' or not len(o.data.vertices): continue
    me=o.data; v=np.empty(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); M=np.array(o.matrix_world); v=v@M[:3,:3].T+M[:3,3]
    q=np.c_[v[:,0],v[:,2],-v[:,1]]; print(o.name[:62].ljust(62),q.min(0).round(3),q.max(0).round(3))
    if '81660' in o.name and len(v)>500: np.save('ac_%s.npy'%re.sub(r'\W','_',o.name)[:40],q)
