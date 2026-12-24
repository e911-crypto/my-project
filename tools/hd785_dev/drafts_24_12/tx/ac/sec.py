import bpy, numpy as np, os, sys
from PIL import Image, ImageDraw
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/ac/acf.blend"); bpy.context.view_layer.update()
YS=[float(q) for q in sys.argv[1].split(",")]; sg=int(sys.argv[2]); out=sys.argv[3]; k=1500.0
x0,x1,z0,z1=0.60,1.30,2.05,3.05
def seg(o,y):
    me=o.data; n=len(me.vertices); co=np.empty(n*3); me.vertices.foreach_get("co",co); co=co.reshape(-1,3); M=np.array(o.matrix_world); co=co@M[:3,:3].T+M[:3,3]
    if co[:,2].min()>y or co[:,2].max()<y: return None
    me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get("vertices",T); T=T.reshape(-1,3); P=co[T]; d=P[:,:,2]-y; m=(d.min(1)<0)&(d.max(1)>=0); P=P[m]; d=d[m]; r=[]
    for p,q in zip(P,d):
        s=[]
        for i in range(3):
            j=(i+1)%3
            if (q[i]<0)!=(q[j]<0): t=q[i]/(q[i]-q[j]); s.append(p[i]+(p[j]-p[i])*t)
        if len(s)==2: r.append(s)
    return r
ims=[]
for y in YS:
    im=Image.new("RGB",(int((x1-x0)*k),int((z1-z0)*k)),"white"); D=ImageDraw.Draw(im)
    for o in bpy.data.objects:
        if o.type!="MESH": continue
        c=o.users_collection[0].name
        if c.startswith("hyd_accum") and (c[-1]=="L")!=(sg>0): continue
        s=seg(o,y)
        if not s: continue
        col=(40,40,40) if c=="frame" else ((200,0,0) if "bracket" in o.name else (0,90,220) if "acc_" in o.name else (0,150,0))
        for a,b in s:
            if sg*a[0]<0: continue
            f=lambda p:((abs(p[0])-x0)*k,(z1+p[1])*k)
            D.line([f(a),f(b)],fill=col,width=2)
    for i in range(int(x0*20),int(x1*20)+1): D.line([((i/20-x0)*k,0),((i/20-x0)*k,8)],fill=(150,150,150)); D.text(((i/20-x0)*k+2,8),"%.2f"%(i/20),fill=(120,120,120))
    for i in range(int(z0*20),int(z1*20)+1): D.text((2,(z1-i/20)*k-5),"%.2f"%(i/20),fill=(120,120,120)); D.line([(0,(z1-i/20)*k),(8,(z1-i/20)*k)],fill=(150,150,150))
    D.text((400,30),"y %.3f  %s"%(y,"L.H." if sg>0 else "R.H."),fill=(0,0,0)); ims.append(im)
W=sum(i.width for i in ims); I=Image.new("RGB",(W,ims[0].height),"white"); x=0
for i in ims: I.paste(i,(x,0)); x+=i.width
I.resize((I.width*2//3,I.height*2//3)).save(out)
