import bpy,sys,numpy as np
def box(o):
    M=np.array(o.matrix_world); v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; v=np.c_[v[:,0],v[:,2],-v[:,1]]; return v.min(0),v.max(0)
for f in sys.argv[1:]:
    bpy.ops.wm.open_mainfile(filepath=f); bpy.context.view_layer.update(); print('=====',f.split('/')[-1])
    for o in sorted(bpy.data.objects,key=lambda o:o.name):
        if o.type!='MESH': continue
        n=o.name
        if n.startswith(('hydtank@','hyd_dv_body1','hyd_dv_bracket','hydtank_shelf','fueltank_lower_bolt','hydtank_lower_bolt','hydtank_lower_bracket','fueltank_lower_bracket','fueltank@','hydtank_bracket','hydtank_valve','fueltank_r_short','hydtank_r_short')) or '81141' in n or '81130' in n:
            a,b=box(o); print(n[:62].ljust(62),np.round(a,3),np.round(b,3))
