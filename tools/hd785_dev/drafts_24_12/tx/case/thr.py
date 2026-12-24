import bpy, numpy as np, hd785_tx_case as C, hd785_tx_out as O, hd785_eng_lib as L
n=[("задн.%.0f"%a) for a in C.A_REAR]+["штифт"]+["рым+","проб+","рым-","проб-"]+["кр%d%s"%(i,s) for i in (1,2) for s in "+-"]+["перед R%.0f %.0f"%q for q in C.F_BOLT]
for nm,(p,a,r,d) in zip(n,O.case_holes()):
    a=np.array(a,float); T=np.arange(0.5,d+6,0.5); P=np.array(p,float)+T[:,None]*a; q=np.linspace(0,2*np.pi,12,endpoint=False); u,v,_=L.frame(a)
    ring=[C.case_field(P+r*(np.cos(t)*u+np.sin(t)*v)) for t in q]; c=C.case_field(P); full=np.max(ring,0)<0; eng=0.5*full[T<=d].sum(); out=c[T<=d+0.6][-1]>0; w=np.array(ring).max(0)
    br=T[(np.max(ring,0)>0)&(T<=d)]; rr=np.hypot(P[-1][1],P[-1][2])
    if out or eng<d-2: print("%-16s r %.1f глуб %.0f: металл по всему кругу %.0f мм; выход %s; первый прорыв на %s; конец R %.0f, u %.0f"%(nm,r,d,eng,"да" if out else "нет",("%.0f"%br[br>2][0]) if len(br[br>2]) else "-",rr,P[-1][0]))
