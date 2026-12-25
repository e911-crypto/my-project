import bpy,os,numpy as np,cv2,bmesh
from mathutils import Vector
R=os.environ['R']
with bpy.data.libraries.load(R+'/v23/cut.blend') as (s,d): d.objects=[n for n in s.objects if n.startswith('frame_weldment') or 'harness_angle' in n or 'harness_tray@' in n or 'E0200-012003' in n and ('bolt' in n or 'washer' in n)]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
def sl(o,y):
    M=o.matrix_world; me=o.data; V=np.array([(M@v.co)[:] for v in me.vertices]); V=np.c_[V[:,0],V[:,2],-V[:,1]]; me.calc_loop_triangles(); T=np.array([t.vertices for t in me.loop_triangles]); out=[]
    D=V[:,1][T]-y; k=(D.min(1)<0)&(D.max(1)>0)
    for t,dd in zip(T[k],D[k]):
        p=[]
        for i in range(3):
            j=(i+1)%3
            if dd[i]*dd[j]<0: a=dd[i]/(dd[i]-dd[j]); p.append(V[t[i]]*(1-a)+V[t[j]]*a)
        if len(p)==2: out.append(p)
    return out
im=[]
for y in (1.932,1.945,1.96,1.99):
    a=np.full((620,900,3),255,np.uint8); K=2500; f=lambda p:(int((p[0]-.52)*K),int((2.07-p[2])*K*1.0))
    for o in d.objects:
        c=(0,0,0) if o.name.startswith('frame') else ((0,0,230) if 'angle' in o.name else (200,120,0))
        for p,q in sl(o,y): cv2.line(a,f(p),f(q),c,2)
    cv2.putText(a,'y %.3f x .52... z 2.07 top; 2.5px/mm'%y,(10,25),0,.7,(0,120,0),2); im.append(a)
cv2.imwrite(R+'/v23/slice.png',np.vstack([np.hstack(im[:2]),np.hstack(im[2:])]))
