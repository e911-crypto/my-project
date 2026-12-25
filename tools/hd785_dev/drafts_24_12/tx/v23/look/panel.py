# где плоские площадки борта кузова под номер: грани body с нормалью ±x у x≈±2.7, связные области
import bpy, sys, os
import numpy as np
bpy.ops.wm.open_mainfile(filepath=os.environ['R']+'/v23/game_lt.blend')
for o in bpy.data.objects:
    if o.type!='MESH' or o.get('grp')!='body': continue
    m=np.array(o.matrix_world); V=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',V); V=V.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    mn,mx=V.min(0),V.max(0)
    d=mx-mn
    if max(abs(mn[0]),abs(mx[0]))>2.5: print(o.name, 'x',mn[0].round(4),mx[0].round(4),'y(вверх)',mn[2].round(4),mx[2].round(4),'z(вперёд)',(-mx[1]).round(4),(-mn[1]).round(4))
