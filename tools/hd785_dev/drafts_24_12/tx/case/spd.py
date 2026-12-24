import bpy,time,numpy as np,hd785_sdf as SD,hd785_tx_case as C
P=np.random.default_rng(1).uniform([0,-360,-430],[831,360,430],(1200000,3)); s=time.time(); a=np.concatenate([C.case_field(P[i:i+200000]) for i in range(0,len(P),200000)]); t1=time.time()-s
for b in (20000,60000,200000):
    s=time.time(); q=SD.peval(C.case_field,P,b); print("блок",b,"%.1f с против %.1f с, совпадает"%(time.time()-s,t1),np.array_equal(a,q))
s=time.time(); [C.case_field(P[i:i+20000]) for i in range(0,len(P),20000)]; print("один поток, блок 20000: %.1f"%(time.time()-s))
