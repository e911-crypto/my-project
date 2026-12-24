import bpy, numpy as np, hd785_tx_case as C, hd785_sdf as SD
Q=np.array(C.OUT_R,float); r=C.round_poly(C.OUT_R,3.0); print(len(Q),"→",len(r),Q.min(0),Q.max(0),r.min(0),r.max(0)); g=np.random.default_rng(0).uniform([840,30],[1060,380],(200000,2)); a=SD.poly2d(g,Q); b=SD.poly2d(g,r); d=np.abs(a-b)[np.abs(a)<3]; print("отклонение контура, мм: наиб %.2f, средн %.3f"%(d.max(),d.mean()))
