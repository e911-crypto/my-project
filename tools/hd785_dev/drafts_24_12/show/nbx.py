import bpy,sys
import numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
for a in sys.argv[2:]:
    x0,x1,y0,y1,z0,z1=map(float,a.split(',')); print('---',a)
    for o in bpy.data.objects:
        if o.type!='MESH' or o.name.startswith('frame_weld'): continue
        M=np.array(o.matrix_world); v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
        if len(v)==0: continue
        l,h=v.min(0),v.max(0)
        if l[0]<x1 and h[0]>x0 and l[2]<y1 and h[2]>y0 and -h[1]<z1 and -l[1]>z0: print('  %-52s x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f'%(o.name[:52],l[0],h[0],l[2],h[2],-h[1],-l[1]))
