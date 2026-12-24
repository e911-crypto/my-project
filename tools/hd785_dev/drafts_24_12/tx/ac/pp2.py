import bpy,sys,os,io,contextlib,numpy as np
from PIL import Image,ImageDraw
Image.MAX_IMAGE_PIXELS=None
import mlib; M=mlib.std_mats(); import hd785_hyd_accum as A, hd785_hyd_lib as H, json
R=os.environ["R"]; cap={}
def fake(coll,M_,J): cap["J"]=J; cap["V"]=dict(A.valve_group.ports); cap["B"]=dict(A.block_group.ports); return []
A.hoses_R=fake
C=bpy.data.collections.new("r"); bpy.context.scene.collection.children.link(C); A.build_accum_R(C,M)
g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open(R+"/tx/ac/zp.py").read().split("R_=58.0")[0],g)
uv=g["uv"]; o=g["oP"]+np.array((2596,1985))+np.array((3,10)); ex,ez=A.ORG[-1]
def pr(p):   # p местн.: x=-w, y, z=u
    w,y,u=-p[0],p[1],p[2]; X=ex+A.SY*u+A.CY*w; z=ez+A.CY*u-A.SY*w; return uv(1,X*1000,z*1000,(y+A.DY)*1000)+o
im=Image.open(R+"/tx/ac/h165-0165.png").convert("RGB"); b=(2800,2500,3500,3150); z=2; q=im.crop(b).resize(((b[2]-b[0])*z,(b[3]-b[1])*z),Image.LANCZOS); D=ImageDraw.Draw(q); f=lambda p:((p[0]-b[0])*z,(p[1]-b[1])*z)
def seg(p,a,L,col,t):
    a=np.array(a[:]); p=np.array(p[:]); D.line([f(pr(p)),f(pr(p+a*L))],fill=col,width=5); D.ellipse([f(pr(p))[0]-6,f(pr(p))[1]-6,f(pr(p))[0]+6,f(pr(p))[1]+6],outline=col,width=3); D.text((f(pr(p))[0]+8,f(pr(p))[1]),t,fill=col)
for k,(p,a) in cap["V"].items(): seg(p,a,0.04,(220,0,0),k); print("клапан",k,"w %.3f y %.3f u %.3f"%(-p[0],p[1],p[2]),"ось (w,y,u) %.2f %.2f %.2f"%(-a[0],a[1],a[2]))
for k,(p,a) in cap["B"].items(): seg(p,a,0.04,(200,100,0),k); print("блок",k,"w %.3f y %.3f u %.3f"%(-p[0],p[1],p[2]),"ось %.2f %.2f %.2f"%(-a[0],a[1],a[2]))
for k in ("E14","E11","E8"): p,a=cap["J"][k]; seg(p,a,0.04,(0,120,0),k); print(k,"w %.3f y %.3f u %.3f"%(-p[0],p[1],p[2]),"ось %.2f %.2f %.2f"%(-a[0],a[1],a[2]))
h=json.load(open("tools/blender/data/hyd_hoses.json"))
for k,c in (("acc_R2",(0,90,255)),("acc_R3",(160,0,200)),("acc_R8",(0,170,170))):
    P=np.array(h[k]["pts"],float); P=[np.array((t[0],t[2],-t[1])) for t in P]; D.line([f(pr(t)) for t in P],fill=c,width=4)
q.save(R+"/tx/ac/ppB.png"); print(q.size)
from scipy.optimize import fsolve,least_squares
S0=lambda q:(2700+q[0]/2,1700+q[1]/2)
def at_y(q,y): return fsolve(lambda v:pr(np.array((-v[0],y,v[1])))-np.array(S0(q)),[0.1,-0.2])
for y in (2.15,2.186,2.22,2.249): print("PP гайка (735,533) y %.3f: w %.3f u %.3f; гиб (805,600): w %.3f u %.3f; конец (795,635) w %.3f u %.3f; ACC стык (948,545) w %.3f u %.3f"%(y,*at_y((735,533),y),*at_y((805,600),y),*at_y((795,635),y),*at_y((948,545),y)))
