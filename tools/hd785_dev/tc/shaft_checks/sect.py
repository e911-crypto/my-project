"""sect.py file out.png u|e|a  u0 u1 v0 v1  [regex] : сечение плоскостью x=0 машины; оси: узел КПП (u,v), двигатель (u_damper,v), мост (z,y)"""
import bpy,sys,re,math
import numpy as np
from mathutils import Matrix
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
f,out,mode=sys.argv[1:4]; u0,u1,v0,v1=map(float,sys.argv[4:8]); rx=re.compile(sys.argv[8] if len(sys.argv)>8 else '.')
bpy.ops.wm.open_mainfile(filepath=f)
import hd785_transmission as T, hd785_engine_pose as EP, hd785_output_damper as D
if mode=='u': I=T.unit_matrix().inverted(); fu=lambda P:(P[:,0],P[:,2],-P[:,1])
elif mode=='e': I=EP.matrix().inverted(); fu=lambda P:(P[:,0]-D.X_R,P[:,2],-P[:,1])
else: I=Matrix.Identity(4); fu=lambda P:(-P[:,1]+2.10,P[:,2]-1.345,P[:,0])
fig,ax=plt.subplots(figsize=(16,16*(v1-v0)/(u1-u0)+0.3)); col=plt.cm.tab20.colors; k=0; W0=float(__import__('os').environ.get('W0','0.0003'))
import os; hor=os.environ.get('HOR')
for o in bpy.data.objects:
    if o.type!='MESH' or not rx.search(o.name): continue
    m=np.array(I@o.matrix_world); V=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',V); V=V.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    a,b,c=fu(V)
    if hor: b,c=c,b
    if a.max()<u0 or a.min()>u1 or b.max()<v0 or b.min()>v1 or c.max()<0 or c.min()>0: continue
    o.data.calc_loop_triangles(); t=np.empty(len(o.data.loop_triangles)*3,np.int32); o.data.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3)
    d=c-W0; s=d[t]>0; mk=(s.any(1))&(~s.all(1)); t=t[mk]
    seg=[]
    for tr in t:
        p=[]
        for i in range(3):
            i0,i1=tr[i],tr[(i+1)%3]
            if (d[i0]>0)!=(d[i1]>0):
                q=d[i0]/(d[i0]-d[i1]); p.append((a[i0]+(a[i1]-a[i0])*q,b[i0]+(b[i1]-b[i0])*q))
        if len(p)==2: seg.append(p)
    if seg:
        ax.add_collection(LineCollection(seg,colors=[col[k%20]],lw=1.2)); S=np.array(seg).reshape(-1,2); q=S[(S[:,0]>u0)&(S[:,0]<u1)&(S[:,1]>v0)&(S[:,1]<v1)]
        if len(q): 
            j=q[len(q)//2]; ax.text(j[0],j[1],o.name.split('@')[0]+' '+o.name.split('@')[1][:12] if '@' in o.name else o.name,fontsize=7,color=col[k%20])
        k+=1
ax.set_xlim(u0,u1); ax.set_ylim(v0,v1); ax.set_aspect('equal'); ax.grid(alpha=.3); ax.xaxis.set_major_locator(plt.MultipleLocator(0.02)); ax.yaxis.set_major_locator(plt.MultipleLocator(0.02)); ax.tick_params(labelsize=6)
fig.tight_layout(); fig.savefig(out,dpi=90)
