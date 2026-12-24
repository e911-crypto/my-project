"""hol.py pto|rear — у каждого отверстия: какая доля боковой стенки и дна лежит в металле поля (до обработки)"""
import bpy, sys, numpy as np, math
import hd785_tc_case as C, hd785_tc_internals as I, hd785_eng_lib as EL
n=sys.argv[1]; f=C.pto_field if n=="pto" else C.rear_field; REC=[]
I.mcut=lambda bm,H,seg=24:REC.extend(H)
I.cast=lambda *a:__import__("bmesh").new(); I.mbool=lambda *a:None; I.mrev=lambda *a,**k:None; C.slab=lambda *a:None
EL.vol=lambda bm:1.0; EL.open_edges=lambda bm:0
(C.pto_case_bm if n=="pto" else C.rear_case_bm)()
for i,(p,a,r,L) in enumerate(REC):
    p=np.array(p,float); a=np.array(a,float); e=np.cross(a,(0,0,1.)) if abs(a[2])<.9 else np.cross(a,(1.,0,0)); e/=np.linalg.norm(e); g=np.cross(a,e); q=np.linspace(0,2*math.pi,24,endpoint=False)
    t=np.arange(2.0,L+0.1,2.0); P=(p+a*t[:,None])[:,None,:]+r*(np.cos(q)[:,None]*e+np.sin(q)[:,None]*g)[None]; d=f(P.reshape(-1,3)).reshape(len(t),-1); fr=(d<0).mean(1)
    P=p+a*L+np.array([[0,0]]+[[.7*r*math.cos(x),.7*r*math.sin(x)] for x in q])@np.array([e,g]); b=(f(P)<0).mean()
    if fr.min()<1 or b<1: print(i,"p",np.round(p,0),"a",np.round(a,1),"r",round(r,2),"L",L,"дно %.2f"%b,"стенка мин %.2f"%fr.min(),"глубина до выхода",[round(float(x)) for x in t[fr<1][:1]], "толщина у стенки %.1f"%(-d.min()))
print(len(REC),"отверстий")
