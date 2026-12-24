# привязка изометрий рис. 369 / 370 / 371 к машине: X = X0 + .866 k (x - z), Y = Y0 + .5 k (x + z) - k y (пкс картинки 1000 × 1155)
import bpy, numpy as np
import hd785_hyd_hoist_valve as V, hd785_hyd_demand as D
def dm(u,v,w): p=D.W(u,v,w); return (float(p[0]),float(p[2]),float(-p[1]))
C=dm(105,44,D.AX[1]); Fp=dm(60,28,210); Ep=dm(190,34,199); A,B,P=(V.machine(q[0],0,q[1]) for q in (V.P_A,V.P_B,V.P_P)); T=V.machine(V.P_T[0],V.P_T[1],V.WF)
print("порты рулевого C,F,E",[[round(c,4) for c in q] for q in (C,Fp,Ep)])
def fit(nm,pts,free=1):
    a=[];b=[]
    for (x,y,z),(X,Y) in pts: a+= [[1,0,.866*(x-z)],[0,1,.5*(x+z)-y]]; b+=[X,Y]
    s,_,_,_=np.linalg.lstsq(np.array(a),np.array(b),rcond=None); r=(np.array(a)@s-b).reshape(-1,2); print(nm,"X0 %.1f Y0 %.1f k %.1f"%tuple(s),"невязки",np.round(r,1).tolist()); return s
fit("371 подъём",[(P,(598,466)),(A,(583,491)),(B,(558,505)),(T,(647,563))])
fit("371 оба",[(P,(598,466)),(A,(583,491)),(B,(558,505)),(T,(647,563)),(C,(357,766)),(Fp,(374,792)),(Ep,(415,766))])
fit("369 подъём",[(P,(708,378)),(A,(685,418)),(B,(643,442)),(T,(792,543))])
fit("369 рулевой",[(C,(308,874)),(Fp,(338,919)),(Ep,(403,875))])
