import bpy,sys,collections
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); C=collections.Counter(); U=collections.Counter(); T=collections.Counter(); seen=set()
for o in bpy.data.objects:
    if o.type!='MESH': continue
    n=len(o.data.loops)-2*len(o.data.polygons); c=o.users_collection[0].name; C[c]+=n
    if o.data.name not in seen: seen.add(o.data.name); U[c]+=n; T[(c,o.name)]+=n
print('трис всего',sum(C.values())/1e6,'уникальных',sum(U.values())/1e6)
for k,v in U.most_common(14): print(k,round(v/1e6,2),round(C[k]/1e6,2))
for k,v in T.most_common(45): print(round(v/1e6,2),k)
