import bpy,os,collections
R=os.environ['R']; bpy.ops.wm.open_mainfile(filepath=R+'/v23/upl.blend')
C=collections.Counter(); T=collections.Counter()
for o in bpy.data.objects:
    if o.type!='MESH': continue
    c=o.users_collection[0].name if o.users_collection else '-'; C[c]+=1; T[c]+=len(o.data.loops)-2*len(o.data.polygons)
for c,n in T.most_common(45): print('%-26s %5d %9d'%(c,C[c],n))
print('всего',sum(T.values()))
B=sorted(((len(o.data.loops)-2*len(o.data.polygons),o.name,o.users_collection[0].name) for o in bpy.data.objects if o.type=='MESH'),reverse=True)
for x in B[:14]: print(x)
print([ (o.name[:50],o.data.materials[0].name if o.data.materials else None) for o in bpy.data.objects if o.type=='MESH' and any(m and m.use_nodes and any(n.type=='TEX_IMAGE' for n in m.node_tree.nodes) for m in o.data.materials)][:20])
print('eye',[o.name for o in bpy.data.objects if '569-63-22880' in o.name], 'mat glass',{m.name for m in bpy.data.materials if 'glass' in m.name.lower()})
print('hinge',[o.name for o in bpy.data.objects if o.name.startswith('cab_door_hinge')], 'marks',len([o for o in bpy.data.objects if 'U0100-044001' in o.name]))
