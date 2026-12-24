import bpy,os,math,numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
import mlib, hd785_el_starter as T, hd785_engine_pose as EP
bpy.ops.wm.read_factory_settings(use_empty=True); c=bpy.data.collections.new("x"); bpy.context.scene.collection.children.link(c); M=mlib.std_mats(); T.E.mats(M)
cap=[]; sp=T.E.spline
def cs(P,t0=None,t1=None,n=10,k=.36):
    if len(P)==4 and n==9: cap.append((list(P),V(t0),V(t1)))
    return sp(P,t0,t1,n,k)
T.E.spline=cs; F=T.frame_of(0); T.build_unit(c,M,F,1); print(len(cap)); T.E.spline=sp
own=[o for o in c.objects if not any(k in o.name for k in ("starter_lead@","band51","lead_lug","cover30","nut50"))]
with bpy.data.libraries.load(os.environ["R"]+"/sim/st/eng_ad.blend") as (a,d): d.objects=[n for n in a.objects if n.startswith(("cylinder_block@","tappet","blockcov","bc_","cam_follower_cover","oilcooler","fuel_block","pedestal"))]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); m=EP.matrix(); vb=[];fb=[]
def tree(obs,mm):
    v=[];f=[];n=0
    for o in obs:
        W=mm@o.matrix_world; v+=[W@q.co for q in o.data.vertices]; f+=[[i+n for i in p.vertices] for p in o.data.polygons]; n=len(v)
    return BVHTree.FromPolygons(v,f)
B=tree(d.objects,Matrix(m)); O=tree(own,Matrix.Identity(4)); 
def mn(C): 
    return min(B.find_nearest(T._bl(p))[3] for p in C)*1e3-5.5, min(O.find_nearest(T._bl(p))[3] for p in C[4:-6])*1e3-5.5
def rad(C):
    r=9
    for a,b,c_ in zip(C,C[1:],C[2:]):
        u,w=(b-a),(c_-b); an=u.angle(w); r=min(r,(u.length+w.length)/2/max(an,1e-6))
    return r*1e3
for P,t0,t1 in cap[:1]:
    C=sp(P,t0,t1,9); print("было",[round(x,1) for x in mn(C)],"R",round(rad(C),1),"концы",round((P[0]-P[-1]).length*1e3,1)); A=F.a
    for da in (0,-20,-40,-60,-80,-100,-120,40,80):
        for k in (.28,.36,.45):
            R_=Matrix.Rotation(math.radians(da),3,A); t=R_@t0; Q=[P[0]+(t-t0)*0.003,P[1],P[2],P[3]]
            for mid in (0,):
                q=Q if mid else [Q[0],Q[2],Q[3]]; C=sp(q,t,t1,9,k); print(da,k,mid,[round(x,1) for x in mn(C)],"R",round(rad(C),1))
