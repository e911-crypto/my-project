# сечения зоны ствола жгута (u, v, w) и сохранение соседей в npz для проверки зазоров трассы
import bpy, os, numpy as np, hd785_tx_mount as MN
from PIL import Image, ImageDraw
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/mnt/tf.blend"); bpy.context.view_layer.update(); TI=np.array(MN.to_machine().inverted())
LO,HI=np.array([640,-20,60.]),np.array([1130,480,640.]); N=[];TT=[];II=[]
for o in bpy.data.objects:
    if o.type!="MESH": continue
    me=o.data; me.calc_loop_triangles(); n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get("co",v); M=TI@np.array(o.matrix_world); p=(v.reshape(-1,3)@M[:3,:3].T+M[:3,3])*1e3; q=np.stack([p[:,0],p[:,2],-p[:,1]],1)
    if (q.max(0)<LO).any() or (q.min(0)>HI).any(): continue
    t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get("vertices",t); T=q[t.reshape(-1,3)]; k=((T.max(1)>=LO)&(T.min(1)<=HI)).all(1)
    if k.any(): TT.append(T[k].astype(np.float32)); II.append(np.full(k.sum(),len(N))); N.append(o.name+"|"+o.users_collection[0].name)
T=np.concatenate(TT); I=np.concatenate(II); np.savez(R+"/tx/mnt/hz.npz",T=T,I=I,N=np.array(N)); print("деталей",len(N),"граней",len(T))
C={"frame":(200,0,0),"u_mount":(0,120,0),"mnt":(0,120,0),"u_ctrl":(0,0,220),"u_tx":(90,90,90),"eng":(200,120,0),"u_tc":(140,0,140),"u_inner":(170,170,170)}
def sec(ax,val,a,b,name,k=1.6):
    s=T[...,ax]-val; m=(s.min(1)<0)&(s.max(1)>0); X=T[m]; s=s[m]; J=I[m]; W=int((HI[a]-LO[a])*k); H=int((HI[b]-LO[b])*k); im=Image.new("RGB",(W,H),"white"); d=ImageDraw.Draw(im)
    for x in range(int(LO[a]),int(HI[a]),50): d.line([((x-LO[a])*k,0),((x-LO[a])*k,H)],fill=(225,225,225)); d.text(((x-LO[a])*k+2,1),str(x),fill=(0,0,0))
    for y in range(int(LO[b])//50*50+50,int(HI[b]),50): d.line([(0,H-(y-LO[b])*k),(W,H-(y-LO[b])*k)],fill=(225,225,225)); d.text((1,H-(y-LO[b])*k),str(y),fill=(0,0,0))
    for t,g,j in zip(X,s,J):
        P=[]
        for i0,i1 in ((0,1),(1,2),(2,0)):
            if g[i0]*g[i1]<0: f=g[i0]/(g[i0]-g[i1]); P.append(t[i0]+(t[i1]-t[i0])*f)
        if len(P)==2: d.line([((p[a]-LO[a])*k,H-(p[b]-LO[b])*k) for p in P],fill=(255,0,255) if "wiring_harness" in N[j] else C.get(N[j].split("|")[1],(0,0,0)),width=2)
    d.text((W-90,4),name,fill=(200,0,0)); return im
S=[sec(0,u,2,1,"u=%d"%u,1.15) for u in (780,900,960,1000,1025,1060)]
w,h=S[0].size; im=Image.new("RGB",(w*3+20,h*2+10),"black")
for i,s in enumerate(S): im.paste(s,((i%3)*(w+10),(i//3)*(h+10)))
im.save(R+"/tx/mnt/hs.png"); print(im.size)
