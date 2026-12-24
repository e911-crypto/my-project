# болты, чей стержень проходит сквозь сплошной металл рамы (лучи поперёк оси болта, обратная сторона граней = внутри металла)
import bpy,sys,re,os,math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); rxA=re.compile(sys.argv[2]); O=[o for o in bpy.data.objects if o.type=='MESH']
bpy.context.view_layer.update()
def tree(o):
    M=np.array(o.matrix_world); me=o.data; n=len(me.vertices); v=np.empty(n*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t); return BVHTree.FromPolygons(v.tolist(),t.reshape(-1,3).tolist()),v.min(0),v.max(0)
T=[(o.name,)+tree(o) for o in O if rxA.search(o.name)]
print('опор',len(T)); out=[]
for o in O:
    if not re.search(r'bolt|stud|screw|болт',o.name.split('@')[0]) or rxA.search(o.name): continue
    M=np.array(o.matrix_world); v=np.array([p.co[:] for p in o.data.vertices])@M[:3,:3].T+M[:3,3]
    if len(v)<20: continue
    c=v.mean(0); w,E=np.linalg.eigh(np.cov((v-c).T)); k=0 if abs(w[1]-w[0])>abs(w[2]-w[1]) else 2; a=E[:,k]; s=(v-c)@a; r=np.linalg.norm((v-c)-np.outer(s,a),axis=1)
    lo,hi=s.min(),s.max(); 
    if hi-lo<0.008: continue
    r0,r1=r[s<lo+.15*(hi-lo)].max(),r[s>hi-.15*(hi-lo)].max()
    if r1<r0: a=-a; s=-s; lo,hi=-hi,-lo
    rs=r[s<lo+.4*(hi-lo)].max()                                 # стержень
    tip=c+a*lo; e1=np.cross(a,[1,0,0] if abs(a[0])<.8 else [0,1,0]); e1/=np.linalg.norm(e1); e2=np.cross(a,e1)
    for n,t,mn,mx in T:
        if (tip<mn-.01).any() or (tip>mx+.01).any(): continue
        bad=0; tot=0; d0=0
        for q in np.arange(.0015,max(.002,(hi-lo)*.75),.003):
            p=tip+a*q; k=0; dm=9
            for g in np.arange(8)*math.pi/4+.2:
                d=e1*math.cos(g)+e2*math.sin(g); h=t.ray_cast(Vector(p),Vector(d),.5)
                if h[0] is not None and h[1].dot(Vector(d))>0: k+=1; dm=min(dm,h[3])
            tot+=1
            if k>=6 and dm>1e-4: bad+=1; d0=max(d0,q)
        if bad: out.append((bad*3,o.name,n.split('@')[0]+'@'+n.split('@')[1] if '@' in n else n,rs*2e3,tip,a))
for b,n,f,d,t,a in sorted(out,key=lambda q:q[1]): print('%3d мм %-42s Ø%.0f конец x %.4f y %.4f z %.4f ось (%.2f %.2f %.2f) %s'%(b,n[:42],d,t[0],t[2],-t[1],a[0],a[2],-a[1],f[:24]))
print('ВСЕГО',len(out))
