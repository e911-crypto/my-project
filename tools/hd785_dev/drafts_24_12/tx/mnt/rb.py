import bpy, bmesh, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import hd785_frame_v3 as F
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
R=os.environ["R"]; S=os.environ["S"]; k=178.0; im=Image.open(S+"/cat/fig_442.png").convert("L")
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(R+"/tx/mnt/ef.blend") as (a,d): d.objects=[n for n in a.objects if not n.startswith(("bracket@561-84-82820","bracket@561-46-82490"))]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
def tr(V,F_): return BVHTree.FromPolygons(V,F_)
out=[]
for s,(du,dv),box in ((1,(118.4,366.2),(570,1232,685,1355)),(-1,(-226.2,-457.8),(68,318,168,420))):
    m=F.eng_rear_bracket(s); m.verts.index_update(); m.faces.ensure_lookup_table(); m.edges.ensure_lookup_table()
    V=[v.co.copy() for v in m.verts]; E=np.array([[x.index for x in e.verts] for e in m.edges]); n,l=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(len(V),)*2),directed=False)
    A=np.array(V); print("борт",s,"вершин",len(V),"оболочек",n,"открыто",sum(len(e.link_faces)!=2 for e in m.edges),"масса %.1f кг"%(m.calc_volume(signed=True)*7850),"габарит",A.min(0).round(4),A.max(0).round(4))
    neg=[int(q) for q in range(n) if sum((Vector(V[f.verts[0].index]).dot(f.normal*f.calc_area()))/3 for f in m.faces if l[f.verts[0].index]==q)<0]; print("  вывернутых оболочек",len(neg))
    print("  оболочки, кг",[round(sum(Vector(V[f.verts[0].index]).dot(f.normal*f.calc_area()) for f in m.faces if l[f.verts[0].index]==q)/3*7850,2) for q in range(n)])
    T=tr(V,[[x.index for x in f.verts] for f in m.faces]); lo,hi=A.min(0)-.06,A.max(0)+.06; res=[]
    for o in d.objects:
        if o.type!="MESH": continue
        M=o.matrix_world; bb=np.array([M@Vector(q) for q in o.bound_box])
        if (bb.max(0)<lo).any() or (bb.min(0)>hi).any(): continue
        W=[M@q.co for q in o.data.vertices]; B=tr(W,[p.vertices[:] for p in o.data.polygons]); nn=len(T.overlap(B)); g=min((T.find_nearest(p)[3] for p in W if all(lo[i]<p[i]<hi[i] for i in range(3))),default=9)
        if (nn or g<.02) and not o.name.startswith(("washer@","bolt@","frame_v3","pin")): res.append((nn,round(g*1e3,1),o.name[:60]))
    for q in sorted(res,reverse=True)[:22]: print("  касаний",*q)
    P=np.array([(783.4+154.2*(x+y)+du, 980.4+k*((x-y)/2-z)+dv) for x,y,z in V]); z_=9
    c=im.crop(box).resize(((box[2]-box[0])*z_,(box[3]-box[1])*z_),Image.LANCZOS).convert("RGB"); g=ImageDraw.Draw(c)
    for e in m.edges:
        if len(e.link_faces)!=2 or e.calc_face_angle(0)>.5: i,j=(x.index for x in e.verts); g.line([tuple((P[i]-box[:2])*z_),tuple((P[j]-box[:2])*z_)],fill=(230,0,0),width=2)
    out.append(c)
w=Image.new("RGB",(sum(o.width for o in out)+10,max(o.height for o in out)),(255,255,255)); x=0
for q in out: w.paste(q,(x,0)); x+=q.width+10
w.save(R+"/tx/mnt/rb.png"); print(w.size)
