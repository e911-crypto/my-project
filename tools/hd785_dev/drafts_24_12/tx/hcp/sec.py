import bpy,os,sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw
R=os.environ['R']; bpy.ops.wm.open_mainfile(filepath=R+"/tx/hcp/st.blend"); dg=bpy.context.evaluated_depsgraph_get(); O=bpy.data.objects
COL={'case':(90,130,200),'pipe':(230,160,60),'bolt':(200,60,60),'oring':(20,20,20),'hydtank@':(120,190,120),'element':(210,200,160)}
def sheet(name,ax,val,u0,u1,v0,v1,step):   # сечение: ax z → u=x, v=y; ax x → u=z; winding по лучу вдоль u
    nu,nv=int((u1-u0)/step),int((v1-v0)/step); im=np.full((nv,nu,3),255,np.uint8)
    for o in O:
        if o.type!='MESH': continue
        k=next((c for c in COL if c in o.name),None)
        if not k: continue
        P=np.array([(o.matrix_world@v.co)[:] for v in o.data.vertices]); lo,hi=P.min(0),P.max(0); m=(P[:,0],P[:,2],-P[:,1])
        a={'z':m[2],'x':m[0],'y':m[1]}[ax]
        if a.min()>val or a.max()<val: continue
        b=BVHTree.FromPolygons(P.tolist(),[p.vertices[:] for p in o.data.polygons])
        U={'z':m[0],'x':m[2],'y':m[0]}[ax]; Vv={'z':m[1],'x':m[1],'y':m[2]}[ax]
        for j in range(nv):
            v=v1-(j+.5)*step
            if v<Vv.min() or v>Vv.max(): continue
            f=(lambda u:Vector((u,-val,v))) if ax=='z' else (lambda u:Vector((val,-u,v))) if ax=='x' else (lambda u:Vector((u,-v,val)))
            d=(f(1)-f(0)); s=U.min()-.01; w=0; q=f(s); t=s
            for _ in range(80):
                h=b.ray_cast(q,d)
                if h[0] is None: break
                t2=t+h[3]
                if w>0:
                    a0,a1=int((t-u0)/step),int((t2-u0)/step); im[j,max(a0,0):max(a1,0)]=COL[k]
                w+=1 if h[1].dot(d)<0 else -1; t=t2+2e-6; q=f(t)
    Image.fromarray(im).save(os.environ['S']+'/man/'+name+'.png'); print(name,im.shape)
sheet('s_a','z',.863-.0389,1.20,1.60,1.30,1.92,.0006); sheet('s_b','z',.863,1.20,1.60,1.30,1.92,.0006)
