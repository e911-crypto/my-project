import sys; sys.path.insert(0,"."); import numpy as np, importlib
U=importlib.import_module(sys.argv[1]); a=.795 if sys.argv[1]=="hil_f" else None
for z in np.arange(1.20,2.35,.06):
    e=float(U.HX(z)); x=np.array([e-.03,e-.01,e,e+.006,e+.012,e+.018,e+.024,e+.03,e+.04,e+.06]); y=U.hood(x,np.full(10,z)); print("%.2f x %.3f"%(z,e)," ".join("%6.1f"%q for q in (y-y[2])*1000))
