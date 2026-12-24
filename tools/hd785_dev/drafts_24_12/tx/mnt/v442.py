import bpy,os,sys,numpy as np
from PIL import Image, ImageDraw
R=os.environ["R"]; S=os.environ["S"]; k=178.0; s=6
im=Image.open(S+"/cat/fig_442.png").convert("L")
def U(p): x,y,z=p; return 783.4+154.2*(x-z), 980.4+k*((x+z)/2-y)          # машина: x влево, y вверх, z вперёд
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(R+"/frame_b12/frame_v3.blend") as (a,d): d.objects=[n for n in a.objects if n.startswith(("bracket@561-84-82820","bracket@561-46-82490"))]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); out=[]
for o in d.objects:
    m=np.array(o.matrix_world); v=np.array([q.co[:] for q in o.data.vertices])@m[:3,:3].T+m[:3,3]; P=np.array([U((x,z,-y)) for x,y,z in v])
    import bmesh; b=bmesh.new(); b.from_mesh(o.data); b.edges.ensure_lookup_table()
    E=[(e.verts[0].index,e.verts[1].index) for e in b.edges if len(e.link_faces)!=2 or e.calc_face_angle(0)>0.5]
    lo,hi=P.min(0)-12,P.max(0)+12; box=[int(q) for q in (*lo,*hi)]; print(o.name,box)
    c=im.crop(box).resize(((box[2]-box[0])*s,(box[3]-box[1])*s),Image.LANCZOS).convert("RGB"); c2=c.copy(); d_=ImageDraw.Draw(c2)
    for i,j in E: d_.line([tuple((P[i]-box[:2])*s),tuple((P[j]-box[:2])*s)],fill=(230,0,0),width=1)
    w=Image.new("RGB",(c.width*2+10,c.height)); w.paste(c,(0,0)); w.paste(c2,(c.width+10,0)); out.append(w)
W=max(o.width for o in out); H=sum(o.height for o in out)+10; o=Image.new("RGB",(W,H),(255,255,255)); y=0
for q in out: o.paste(q,(0,y)); y+=q.height+10
o.save(R+"/tx/mnt/v442.png"); print(o.size)
