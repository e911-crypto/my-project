# род корпусов по полю (воксели): сколько штатных проходов; вклад каждого выреза
import bpy, sys, numpy as np
from skimage.measure import euler_number, label
import hd785_hyd_hoist_valve as V
h=1.25
def run(nm,field,cuts,lo,hi):
    ax=[np.arange(a+.031,b,h) for a,b in zip(lo,hi)]; G=np.stack(np.meshgrid(*ax,indexing="ij"),-1); sh=G.shape[:3]; P=G.reshape(-1,3)
    s=np.concatenate([field(q)<0 for q in np.array_split(P,12)])
    for c in cuts:
        if len(c)==2: s&=~np.all((P>=c[0])&(P<=c[1]),1)
        else:
            p,a=np.array(c[0],float),np.array(c[1],float); t=(P-p)@a; r=np.linalg.norm(P-p-t[:,None]*a,axis=1); k=(r<c[2])&(t>=-1)&(t<=c[3])
            if len(c)>4: k&=r>c[4]
            s&=~k
    s=np.pad(s.reshape(sh),1); L=label(s,connectivity=1); n=np.bincount(L.ravel())[1:]; k=L==(1+n.argmax()); E=label(~k,connectivity=3); chi=euler_number(k,connectivity=1); print(nm,"кусков",len(n),sorted(n)[-3:],"пустот",E.max(),"род",1-chi+(E.max()-1))
b=(-3.,-103.,-3.),(V.L+3,87.,V.JV+3)
run("корпус золотника",V.body_field,V.body_cuts(),*b)
run("корпус 69131",V.house_field,V.house_cuts(),(-9.,-137.,V.JV-3),(249.,V.WF+4,V.VM+3))
