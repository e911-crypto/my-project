"""sec.py <blend> <выход.png> <ось x|y|z> <значение мм> <u0,u1,v0,v1> regex=цвет … — сечение деталей плоскостью, координаты двигателя (мм), 4 пкс/мм, сетка 10 мм."""
import bpy,sys,re,numpy as np
from PIL import Image,ImageDraw
f,out,ax,val,w=sys.argv[1:6]; val=float(val); u0,u1,v0,v1=map(float,w.split(",")); K=4
bpy.ops.wm.open_mainfile(filepath=f); bpy.context.view_layer.update(); a={"x":0,"y":1,"z":2}[ax]; ui,vi={"x":(2,1),"y":(0,2),"z":(0,1)}[ax]
im=Image.new("RGB",(int((u1-u0)*K),int((v1-v0)*K)),"white"); d=ImageDraw.Draw(im); T=lambda p:((p[ui]-u0)*K,(v1-p[vi])*K)
for g in range(int(u0//10*10),int(u1)+1,10): d.line([((g-u0)*K,0),((g-u0)*K,im.size[1])],fill=(200,200,200) if g%50==0 else (236,236,236))
for g in range(int(v0//10*10),int(v1)+1,10): d.line([(0,(v1-g)*K),(im.size[0],(v1-g)*K)],fill=(200,200,200) if g%50==0 else (236,236,236))
for s in sys.argv[6:]:
    r,c=s.split("=")
    for o in [o for o in bpy.data.objects if o.type=="MESH" and re.search(r,o.name)]:
        P=np.array([(o.matrix_world@q.co)[:] for q in o.data.vertices])*1e3; P=np.c_[P[:,0],P[:,2],-P[:,1]]; h=P[:,a]-val
        if h.min()>0 or h.max()<0: continue
        o.data.calc_loop_triangles()
        for t in o.data.loop_triangles:
            i=list(t.vertices); hh=h[i]
            if hh.min()>0 or hh.max()<0: continue
            q=[P[i[m]]+(P[i[n]]-P[i[m]])*(hh[m]/(hh[m]-hh[n])) for m,n in ((0,1),(1,2),(2,0)) if (hh[m]>0)!=(hh[n]>0)]
            if len(q)==2: d.line([T(q[0]),T(q[1])],fill=c,width=2)
im.save(out); print(im.size)
