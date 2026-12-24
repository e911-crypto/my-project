import bpy, numpy as np, math, re, hd785_tc_internals as I
from skimage import measure
from scipy import ndimage as N
src=open(I.__file__,encoding="utf-8").read(); a=src.index("def cover_field("); b=src.index("\ndef mbool(",a); fs=src[a:b]
h=2.0; R=I.PTO[I.Z_PTO]["rlb"]+45; ax=[np.arange(-472,-358,h),np.arange(-R,R,h),np.arange(-R,R,h)]; G=np.stack(np.meshgrid(*ax,indexing="ij"),-1).reshape(-1,3)
for n,(x,y) in {"всё":("",""),"без прилива":("SD.extrude(np.hypot(v - 82.5","SD.extrude(1e3 + np.hypot(v - 82.5"),"капсулы":("9.0 if e @ e > 1 else 0.0","60.0 if e @ e > 1 else 0.0")}.items():
    g=dict(I.__dict__); s=fs.replace(x,y) if x else fs; assert x=="" or s!=fs; exec(s,g); f=g["cover_field"](I.Z_PTO); d=np.concatenate([f(q) for q in np.array_split(G,20)]).reshape([len(k) for k in ax]).astype(np.float32)
    V,F,_,_=measure.marching_cubes(d,0.0); E=len(np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0)); print(n,"род",1-(len(V)-E+len(F))/2,flush=True)
    if n=="всё": D=d
    else: # где отличие: воздух, запертый по срезам
        pass
np.save("cov.npy",D)
