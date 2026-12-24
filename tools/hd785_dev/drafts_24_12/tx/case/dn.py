import sys,time,numpy as np, bpy, hd785_sdf as SD, hd785_tx_case as C
b=C.REAR_BOX; s=time.time()
for dn in map(float,sys.argv[1:]):
    X,F=SD.cast_np(C.rear_field,(np.array(b[0],float)-.0371)/1e3,np.array(b[1],float)/1e3,2.5e-3,log="dn %.3f"%dn,dn=dn); print("%.0f с"%(time.time()-s),flush=True)
