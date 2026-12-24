import bpy,sys,os,io,contextlib,math,json,numpy as np
from scipy.optimize import least_squares
import mlib; M=mlib.std_mats(); import hd785_hyd_accum as A, hd785_hyd_lib as H
R=os.environ["R"]; cap={}
def fake(coll,M_,J): cap["J"]=J; cap["V"]=dict(A.valve_group.ports); cap["B"]=dict(A.block_group.ports); return []
A.hoses_R=fake
C=bpy.data.collections.new("r"); bpy.context.scene.collection.children.link(C)
with contextlib.redirect_stdout(io.StringIO()): A.build_accum_R(C,M)
g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open(R+"/tx/ac/zp.py").read().split("R_=58.0")[0],g)
uv=g["uv"]; o=g["oP"]+np.array((2596,1985))+np.array((3,10)); ex,ez=A.ORG[-1]; L3=lambda p: np.array((-p[0],p[1],p[2]))   # (w,y,u)
def pr(q): w,y,u=q; return np.array(uv(1,(ex+A.SY*u+A.CY*w)*1000,(ez+A.CY*u-A.SY*w)*1000,(y+A.DY)*1000))+o
top=lambda q:(2700+q[0]/2,1700+q[1]/2); bot=lambda q:(2800+q[0]/2,2500+q[1]/2)
def plane(px,P,Q):   # пиксель → точка вертикальной плоскости через P и Q (w,u)
    d=np.array((Q[0]-P[0],Q[2]-P[2])); f=lambda v: pr((P[0]+v[0]*d[0],v[1],P[2]+v[0]*d[1]))-np.array(px)
    s=least_squares(f,[0.3,1.4]); return np.array((P[0]+s.x[0]*d[0],s.x[1],P[2]+s.x[0]*d[1]))
ln=lambda X: np.linalg.norm(np.diff(np.array(X),axis=0),axis=1).sum()
def curv(X):
    from scipy.interpolate import splprep,splev
    X=np.array(X); t,_=splprep(X.T,s=0); Y=np.array(splev(np.linspace(0,1,200),t)).T; d1=np.gradient(Y,axis=0); d2=np.gradient(d1,axis=0); k=np.linalg.norm(np.cross(d1,d2),axis=1)/np.linalg.norm(d1,axis=1)**3; return Y,1/k[8:-8].max()
if __name__=="__main__":
    J=cap["J"]
    for k in ("PP","ACC"): print(k,L3(cap["V"][k][0]).round(4),L3(cap["V"][k][1]).round(3),"на листе",((pr(L3(cap["V"][k][0]))-np.array((2700,1700)))*2).round(0))
    u,w=A.C23; eS=(A.C23E[0],A.C23E[1]); print("C23",u,w,"C8",A.C8,"Y",A.Y_C23,A.Y_C8)
    p3=np.array((w-A.C23E[1]*A.D23,A.Y_C23[0],u-A.C23E[0]*A.D23)); p2=np.array((w+A.C23E[1]*A.D23,A.Y_C23[0],u+A.C23E[0]*A.D23)); p8=np.array((A.C8[1],A.Y_C8[0],A.C8[0]))
    for nm,q in (("хомут 3",p3),("хомут 2",p2),("хомут 8",p8)): print(nm,q.round(4),"низ листа",((pr(q)-np.array((2800,2500)))*2).round(0),"верх",((pr(q)-np.array((2700,1700)))*2).round(0))
    N=L3(J["N"][1]); print("N1",N.round(4),"E14",L3(J["E14"][0]).round(4)); print("END 3/5",H.END[3],H.END[5],"FER",H.FER[3],H.FER[5])
    e3=N+np.array((0.523*0.06,-0.04,-0.853*0.06)); 
    X3=[plane(bot(q),p3,e3) for q in ((543,110),(537,200),(528,300),(522,400),(522,500),(530,590),(560,665),(605,698),(650,680),(690,645))]
    Y,r=curv(X3); print("рукав 3 петля, мм (w,y,u):",*[tuple(int(round(c*1000)) for c in q) for q in X3]); print("  длина %.0f мм, мин. R %.0f"%(ln(Y)*1000,r*1000))
    E=L3(J["E14"][0]); e8=E+np.array((0.262*0.09,-0.05,0.965*0.09))
    X8=[plane(bot(q),p8,e8) for q in ((955,230),(948,300),(925,370),(885,435),(820,500),(740,550),(640,590),(560,615),(490,632),(430,645))]
    Y,r=curv(X8); print("рукав 8 петля:",*[tuple(int(round(c*1000)) for c in q) for q in X8]); print("  длина %.0f мм, мин. R %.0f"%(ln(Y)*1000,r*1000))
    # направление выхода рукава 2
    a=np.array((0.455,-0.707,0.542)); a/=np.linalg.norm(a); n1=np.cross(a,(0,1,0)); n1/=np.linalg.norm(n1); n2=np.cross(a,n1)
    for f in range(0,360,15):
        b=0.7071*(a+n1*math.cos(math.radians(f))+n2*math.sin(math.radians(f))); s=pr(np.array((0.1,2.1,-0.2))+b*0.1)-pr((0.1,2.1,-0.2)); ang=math.degrees(math.atan2(s[1],s[0]))
        oo=A.SY*b[2]+A.CY*b[0]; z=A.CY*b[2]-A.SY*b[0]; i=math.degrees(math.atan2(0.5*(z+oo)-b[1],0.866*(z-oo)))
        if abs(ang-90)<25: print("  выход рукава 2: b (w,y,u) %.2f %.2f %.2f  вид P %.0f°, изометрия %.0f°"%(*b,ang,i))
