import bpy,sys,collections,numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update(); D=collections.defaultdict(list)
for o in bpy.data.objects:
    if o.type=='MESH' and len(o.data.vertices):
        n=o.name.split('.')[0]; c=o.matrix_world@(sum((o.data.vertices[i].co for i in range(0,len(o.data.vertices),max(1,len(o.data.vertices)//7))),o.data.vertices[0].co*0)/len(range(0,len(o.data.vertices),max(1,len(o.data.vertices)//7)))); D[(n,)+tuple(round(q,3) for q in c)].append(o.name)
d=[v for v in D.values() if len(v)>1]; print('дублей в одной точке',len(d),d[:6]); print({c.name:len(c.objects) for c in bpy.data.collections})
