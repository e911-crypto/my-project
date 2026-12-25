import bpy, os, numpy as np
bpy.ops.wm.open_mainfile(filepath=os.environ['R']+'/v23/game_lt.blend')
o=bpy.data.objects['body_struct@561-83-88200@T3110-094001.001']; me=o.data; m=np.array(o.matrix_world); me.calc_loop_triangles()
V=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3)@m[:3,:3].T+m[:3,3]; T=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3)
q=V[T]; n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); a=np.linalg.norm(n,axis=1)/2; nx=n[:,0]/2/np.maximum(a,1e-12); c=q.mean(1)
for sd in (1,-1):
    s=(nx*sd>0.98)&(a>0.01)&(c[:,2]>3.2)&(c[:,2]<3.85)&(-c[:,1]>-1)&(-c[:,1]<1.2)
    for i in np.where(s)[0]: print(sd,'S %.3f'%a[i],'x',q[i][:,0].round(4),'y',q[i][:,2].round(3),'z',(-q[i][:,1]).round(3))
