import bpy, os, sys, glob, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
sys.argv=[sys.argv[0]]+sys.argv[1:]; R=os.environ["R"]; ARG=sys.argv[1]; WITH=sys.argv[2] if len(sys.argv)>2 else "frame"
src=open(R+"/tx/ac/zp.py").read().split("R_=58.0")[0]; import io,contextlib
g={}; 
with contextlib.redirect_stdout(io.StringIO()): exec(src,g)
oP=g["oP"]; K,E,PS=g["K"],g["E"],g["PS"]; sg=1
q=1.845; off=np.array([-305+1250,724.0])          # P → растр 900 dpi (вырез x 3700)
f=sorted(glob.glob(R+"/tx/ac/pQ*.pgm"))[0]; bg=np.array(Image.open(f).convert("L"))
bpy.ops.wm.open_mainfile(filepath=R+"/tx/ac/"+ARG); bpy.context.view_layer.update(); V=[];F=[];own=[]
for o in bpy.data.objects:
    if o.type!="MESH": continue
    c=o.users_collection[0].name
    if c=="hyd_accum_L" or (c!="frame" and WITH=="frame"): continue
    n=len(V); M=o.matrix_world; vs=[M@v.co for v in o.data.vertices]
    if all(v.x>0 for v in vs): continue
    V+=vs; F+=[tuple(n+i for i in p.vertices) for p in o.data.polygons]; own+=[0 if c=="frame" else 1]*len(o.data.polygons)
T=BVHTree.FromPolygons(V,F); st=4; H,W=bg.shape
r=np.array([np.sin(PS),0,np.cos(PS)]); up=np.array([-np.sin(E)*np.cos(PS),np.cos(E),np.sin(E)*np.sin(PS)]); n=np.array([np.cos(E)*np.cos(PS),np.sin(E),-np.cos(E)*np.sin(PS)])
bl=lambda p:Vector((-p[0]/1000,-p[2]/1000,p[1]/1000))
D=np.full((H//st,W//st),np.nan); N=np.zeros((H//st,W//st,3)); OW=np.zeros((H//st,W//st),int); d=bl(-n*1000)
for i in range(H//st):
    for j in range(W//st):
        P=(np.array([j*st+st/2,i*st+st/2])-off)/q-oP; p=r*P[0]/K-up*P[1]/K
        h=T.ray_cast(bl(p+n*6000),d)
        if h[0] is not None: D[i,j]=h[3]; N[i,j]=h[1]; OW[i,j]=own[h[2]]
D=np.where(np.isnan(D),99,D); ed=np.zeros(D.shape,bool)
for ax in (0,1):
    dd=np.abs(np.diff(D,axis=ax)); nn=np.linalg.norm(np.diff(N,axis=ax),axis=2); m=(dd>0.02)|(nn>0.35); s=[slice(None)]*2; s[ax]=slice(0,-1); ed[tuple(s)]|=m
rgb=np.stack([np.array(Image.fromarray(bg).resize((W//st*2,H//st*2),Image.LANCZOS))]*3,2); e2=np.kron(ed,np.ones((2,2),bool)); o2=np.kron(OW,np.ones((2,2),int))
rgb[e2&(o2==0)]=(230,30,30); rgb[e2&(o2==1)]=(0,110,255)
Image.fromarray(rgb).save(R+"/tx/ac/ovp_%s.png"%WITH)
solve=g["solve"]
for t,p,pl,v in (("нижний угол грани",(500,430),"X",1035),("правый край грани, низ",(597,390),"X",1035),("угол слева",(150,235),"y",0),):
    pp=((np.array(p)+[1250,0])-off)/q; print(t,np.round(solve(sg,oP,pp,pl,v)))
