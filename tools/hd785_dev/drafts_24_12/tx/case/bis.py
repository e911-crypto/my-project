import bpy, numpy as np, time, hd785_tx_case as C, hd785_tx_out as O, hd785_sdf as SD
t0=time.time(); b=C.CASE_BOX; X,F=SD.cast_np(C.case_field,(np.array(b[0],float)-0.0371)/1e3,np.array(b[1],float)/1e3,0.003,log="к"); H=O.mill_case()+O.case_holes()
P=[O.pierced(C.case_field,[h])[0] for h in H]
m=lambda q:(np.array(q[0],float)/1e3,np.array(q[1],float)/1e3) if len(q)==2 else (np.array(q[0],float)/1e3,q[1])+tuple(z/1e3 for z in q[2:])
def d(n): g=SD.cut_manifold(X,F,[m(q) for q in H[:n]])[2]; r=g-11-sum(P[:n]); print(n,"род",g,"лишних",r,"%.0f с"%(time.time()-t0),flush=True); return r
lo,hi=0,len(H); base=d(hi)
while hi-lo>1:
    k=(lo+hi)//2
    if d(k)!=0: hi=k
    else: lo=k
print("отверстие",hi-1,H[hi-1],"сквозных",P[hi-1])
