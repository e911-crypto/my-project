import bpy,os,sys,numpy as np,bmesh
from PIL import Image, ImageDraw
R=os.environ["R"]; S=os.environ["S"]; k=178.0; s=10
im=Image.open(S+"/cat/fig_442.png").convert("L"); print(im.size)
def U(p): x,y,z=p; return 783.4+154.2*(x-z), 980.4+k*((x+z)/2-y)
bpy.ops.wm.read_factory_settings(use_empty=True); NM="bracket@561-46-82490"
with bpy.data.libraries.load(R+"/frame_b12/frame_v3.blend") as (a,d): d.objects=[n for n in a.objects if n.startswith(NM)]
o=d.objects[0]; bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
m=np.array(o.matrix_world); v=np.array([q.co[:] for q in o.data.vertices])@m[:3,:3].T+m[:3,3]; P=np.array([U((x,z,-y)) for x,y,z in v])
b=bmesh.new(); b.from_mesh(o.data); E=[(e.verts[0].index,e.verts[1].index) for e in b.edges if len(e.link_faces)!=2 or e.calc_face_angle(0)>0.5]
sc=im.size[0]/1052.0; box=[int(q*sc) for q in (60,282,152,378)]; A=np.array(im.crop(box))<128; ys,xs=np.nonzero(A); H,W=A.shape
from scipy.ndimage import distance_transform_edt as edt
D=edt(~A); pts=np.concatenate([np.linspace(P[i],P[j],6) for i,j in E]); best=None
for dx in (range(-330,-50) if len(sys.argv)<3 else ()):
    for dy in range(-700,-300):
        q=pts+(dx-box[0],dy-box[1]); x=np.round(q[:,0]).astype(int); y=np.round(q[:,1]).astype(int); ok=(x>=0)&(x<W)&(y>=0)&(y<H)
        if ok.mean()<.97: continue
        e=np.minimum(D[y[ok],x[ok]],4).mean()
        if best is None or e<best[0]: best=(e,dx,dy)
if best: print(best,"box",box); Q=P+best[1:]-np.array(box[:2])
if len(sys.argv)>2: Q=P+[float(sys.argv[1]),float(sys.argv[2])]-np.array(box[:2])
c=im.crop(box).resize((W*s,H*s),Image.LANCZOS).convert("RGB"); c2=c.copy(); g=ImageDraw.Draw(c2)
for i,j in E: g.line([tuple(Q[i]*s),tuple(Q[j]*s)],fill=(230,0,0),width=1)
w=Image.new("RGB",(c.width*2+10,c.height)); w.paste(c,(0,0)); w.paste(c2,(c.width+10,0)); w.thumbnail((1900,1900)); w.save(R+"/tx/mnt/v442b.png"); print(w.size)
