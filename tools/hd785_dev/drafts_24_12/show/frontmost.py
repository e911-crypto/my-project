import bpy, hd785_body_build as B, numpy as np
for z in (-2.8,-3.2,-3.376,-3.68,-4.02,-4.37,-4.72,-4.86,-4.88): print('z %.3f низ балки %.3f днище %.3f низ блока %.3f'%(z,B.sill_bot(z),B.floor_y(B.SILL_X,z),B.under_y(B.SILL_X,z)-B.TB_H))
from cam3 import c19
p='/tmp/claude-0/s/980377828174/scratchpad/w520/show/show_v7.blend'
with bpy.data.libraries.load(p) as (a,b): b.collections=[c for c in a.collections if c in('stairway','deck_rails','exterior','guards','cab_step','front_support')]
bpy.context.view_layer.update(); L=[]
for c in b.collections:
    for o in c.objects:
        if o.type!='MESH' or not len(o.data.vertices): continue
        n=len(o.data.vertices); V=np.empty(n*3); o.data.vertices.foreach_get('co',V); V=V.reshape(-1,3); M=np.array(o.matrix_basis); V=V@M[:3,:3].T+M[:3,3]
        i=np.argmin(V[:,1]); L.append((-V[i,1],c.name,o.name[:44],round(V[i,0],2),round(V[i,2],2)))
L.sort(reverse=True)
for q in L[:22]: print('z %.2f'%q[0],q[1:],'на IMG_1619 (1300 px)',np.round(c19.proj(np.array([[q[3],q[4],q[0]]]))[0]*1300/2016))
