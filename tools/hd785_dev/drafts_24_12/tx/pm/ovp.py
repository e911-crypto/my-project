import bpy, bmesh, os, math
import hd785_frame_v3 as F
from PIL import Image, ImageDraw
S=os.environ["S"]; R=os.environ["R"]; K=6; im=Image.open(S+"/cat/fig_396.png").convert("L").crop((230,140,560,480)).resize((330*K,340*K)).convert("RGB"); im=Image.blend(im,Image.new("RGB",im.size,(255,255,255)),0.45); d=ImageDraw.Draw(im)
for m,(px,py),x0,col in ((F.tx_front_bracket(1),(382.2,186.6),0.5967,(220,0,0)),(F.tx_front_outer(1),(510,254),0.8263,(0,60,220))):
    f=lambda v:((px+.393e3*((1.408+v.y)+(v.x-x0))-230)*K,(py-.2269e3*((1.408+v.y)-(v.x-x0))-.4538e3*(v.z-1.748)-140)*K)
    for e in m.edges:
        if len(e.link_faces)==2 and e.calc_face_angle(0)>0.6 and max(q.normal.dot((1,-1,1)) for q in []) if False else (len(e.link_faces)==2 and e.calc_face_angle(0)>0.6 and any(q.normal.x-q.normal.y+q.normal.z>0.05 for q in e.link_faces)): d.line([f(e.verts[0].co),f(e.verts[1].co)],fill=col,width=2)
im.resize((330*4,340*4),Image.LANCZOS).save(R+"/tx/pm/ovp.png")
