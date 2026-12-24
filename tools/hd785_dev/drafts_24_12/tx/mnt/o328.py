import bpy, os, sys, math, numpy as np
from mathutils import Vector
import hd785_engine_pose as EP
from PIL import Image, ImageDraw
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/mnt/ef.blend"); bpy.context.view_layer.update()
I=EP.matrix().inverted()
S={}
for o in bpy.data.objects:
    if o.type!="MESH": continue
    n=o.name.split("@"); 
    if not (o.name.startswith(("wp_tube","wp_coupling@","wp_clip@","wp_bracket")) or "61121" in o.name or "82490" in o.name or (len(n)>2 and "B0100" in n[2]) or "damper_shaft" in o.name): continue
    M=I@o.matrix_world; V=np.array([M@v.co for v in o.data.vertices])*1e3
    if V[:,1].max()<0 : continue
    import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); L=[]
    MR=M.to_3x3()
    for e in bm.edges:
        f=e.link_faces
        if len(f)!=2: L.append(e); continue
        a,b=(MR@f[0].normal).y,(MR@f[1].normal).y
        if a*b<=0 or e.calc_face_angle(0)>0.6: L.append(e)
    S[o.name]=np.array([[[ (M@v.co).x*1e3,(M@v.co).z*1e3] for v in e.verts] for e in L]); bm.free()
np.save(R+"/tx/mnt/o328.npy",S,allow_pickle=True)
for k,v in S.items(): print(k[:60],v.reshape(-1,2).min(0).round(0),v.reshape(-1,2).max(0).round(0))
