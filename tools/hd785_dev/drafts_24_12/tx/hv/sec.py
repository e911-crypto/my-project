# наложение сечений модели на разрезы мануала: A-A (v 67.1) и B-B (v 171.3); красным — модель
import bpy, bmesh, os, sys, colorsys
import numpy as np
from PIL import Image, ImageDraw
import hd785_hyd_hoist_valve as V
D=os.environ["R"]+"/tx/hv/"; bpy.ops.wm.open_mainfile(filepath=D+"hv.blend"); obs=[o for o in bpy.data.objects if o.name.startswith("hyd_hv_")]
E=np.stack([V.EU,V.EV,V.EW],1)
o=next(o for o in obs if "body1" in o.name); b=bmesh.new(); b.from_mesh(o.data)
for e in b.edges:
    if len(e.link_faces)!=2: print("край",len(e.link_faces),[np.round((np.array(o.matrix_world@v.co)-V.O)@E*1e3,2).tolist() for v in e.verts])
b.free()
def cut(img,out,vv,f,sc=2):
    im=Image.open(D+img).convert("RGB"); im=im.resize((im.width*sc,im.height*sc)); d=ImageDraw.Draw(im); n=0
    for i,o in enumerate(obs):
        me=o.data; me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get("vertices",T); T=T.reshape(-1,3)
        P=np.empty(len(me.vertices)*3); me.vertices.foreach_get("co",P); M=np.array(o.matrix_world); P=((P.reshape(-1,3)@M[:3,:3].T+M[:3,3]-V.O)@E)*1e3; h=P[:,1]-vv-1e-4
        s=h[T]>0; k=np.where(s.any(1)&~s.all(1))[0]; col=tuple(int(255*c) for c in colorsys.hsv_to_rgb((i*0.381)%1,1,.85))
        for t in T[k]:
            q=[]
            for a,c in ((0,1),(1,2),(2,0)):
                A,C=t[a],t[c]
                if (h[A]>0)!=(h[C]>0): w=h[A]/(h[A]-h[C]); p=P[A]+(P[C]-P[A])*w; x,y=f(p[0],p[2]); q.append((x*sc,y*sc))
            if len(q)==2: d.line(q,fill=col,width=2); n+=1
    im.save(D+out); print(out,im.size,n)
cut("AA.png","ovAA.png",67.1,lambda u,w:(383+u*2.7254,329-w*2.7254))
cut("BB.png","ovBB.png",171.3,lambda u,w:(72.3+u*4.008,(w-104.9)*3.997+1040))
