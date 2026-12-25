import bpy, os, sys, numpy as np
bpy.ops.wm.open_mainfile(filepath=os.environ['R']+'/v23/game_lt.blend')
for o in bpy.data.objects:
    if o.type!='MESH' or o.get('grp') not in ('body','chassis','units'): continue
    m=np.array(o.matrix_world); B=np.array([list(c)+[1] for c in o.bound_box])@m.T; mn,mx=B[:,:3].min(0),B[:,:3].max(0); x=(mn[0]+mx[0])/2
    if 1.3<abs(x)<2.6 and mx[2]-mn[2]>0.7 and mx[0]-mn[0]<0.5 and -mx[1]<0.2 and -mn[1]>-4: print('%-56s %-8s x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f'%(o.name[:56],o['grp'],mn[0],mx[0],mn[2],mx[2],-mx[1],-mn[1]))
