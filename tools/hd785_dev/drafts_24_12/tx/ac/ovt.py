import bpy, os, sys, numpy as np, io, contextlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
R=os.environ["R"]; ARG=sys.argv[1]; sg=int(sys.argv[2]); WITH=sys.argv[3]; g={}
src=open(R+"/tx/ac/zp.py").read().split("R_=58.0")[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src,g)
o0=g["oP"] if sg>0 else g["oZ"]; K,E,PS=g["K"],g["E"],g["PS"]; org=np.array([2596,1985] if sg>0 else [763,1629])       # начало вырезов P / Z на листе 500 dpi
H0=np.array(Image.open(R+"/tx/ac/h165-0165.png").convert("L")); b=(2950,1700,3420,2140) if sg>0 else (620,1560,1800,3020); bg=H0[b[1]:b[3],b[0]:b[2]]; off=org-np.array(b[:2])
bpy.ops.wm.open_mainfile(filepath=R+"/tx/ac/"+ARG); bpy.context.view_layer.update(); V=[];F=[];own=[]; side=-1 if sg>0 else 1
for o in bpy.data.objects:
    if o.type!="MESH": continue
    c=o.users_collection[0].name
    if c=="hyd_accum_"+("L" if sg>0 else "R") or (c!="frame" and WITH=="frame") : continue
    n=len(V); M=o.matrix_world; vs=[M@v.co for v in o.data.vertices]
    if all(v.x*side<0 for v in vs): continue
    V+=vs; F+=[tuple(n+i for i in p.vertices) for p in o.data.polygons]; own+=[0 if not any(k in o.name for k in ("elbow","union")) else 1]*len(o.data.polygons)
T=BVHTree.FromPolygons(V,F); st=1; H,W=bg.shape
r=sg*np.array([np.sin(PS),0,np.cos(PS)]); up=np.array([-np.sin(E)*np.cos(PS),np.cos(E),np.sin(E)*np.sin(PS)]); n=np.array([np.cos(E)*np.cos(PS),np.sin(E),-np.cos(E)*np.sin(PS)])
bl=lambda p:Vector((side*p[0]/1000,-p[2]/1000,p[1]/1000))
D=np.full((H//st,W//st),99.); N=np.zeros((H//st,W//st,3)); OW=np.zeros((H//st,W//st),int); d=bl(-n*1000)
for i in range(H//st):
    for j in range(W//st):
        P=(np.array([j*st+st/2,i*st+st/2])-off)-o0; p=r*P[0]/K-up*P[1]/K
        h=T.ray_cast(bl(p+n*6000),d)
        if h[0] is not None: D[i,j]=h[3]; N[i,j]=h[1]; OW[i,j]=own[h[2]]
ed=np.zeros(D.shape,bool)
for ax in (0,1):
    dd=np.abs(np.diff(D,axis=ax)); nn=np.linalg.norm(np.diff(N,axis=ax),axis=2); m=(dd>0.015)|(nn>0.35); s=[slice(None)]*2; s[ax]=slice(0,-1); ed[tuple(s)]|=m
rgb=np.stack([bg[:H//st*st,:W//st*st]]*3,2).copy(); e2=np.kron(ed,np.ones((st,st),bool)); o2=np.kron(OW,np.ones((st,st),int)); rgb[e2&(o2==0)]=(230,30,30); rgb[e2&(o2==1)]=(0,110,255)
Image.fromarray(rgb).save(R+"/tx/ac/ovt_%s_%s.png"%("P" if sg>0 else "Z",WITH))
