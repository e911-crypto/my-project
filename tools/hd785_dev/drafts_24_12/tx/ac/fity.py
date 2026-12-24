import os,io,contextlib,numpy as np
from scipy.optimize import least_squares
R=os.environ["R"]; g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open(R+"/tx/ac/sh.py").read(),g)
uv=g["uv"]; P=g["P"]; ORG=g["ORG"]
def res(sg,v,det=False):
    dx,dz,dy,ya=v; s,c=np.sin(np.radians(ya)),np.cos(np.radians(ya)); n,o,org,pts=P[sg]; r=[]
    for t,(u,w,y),p in pts:
        X=ORG[sg][0]+dx+s*u+c*w; z=ORG[sg][1]+dz+c*u-s*w; r.append(np.array(p)-(uv(sg,X,z,y+dy)+o+np.array(org)))
    return np.array(r)
for sg in (-1,1):
    print(P[sg][0])
    for nm,sb in (("луч каталога мягко ±6 мм, угол 20,5±1,5",(6,1.5)),("угол фикс.",(6,1e-3)),("луч мягко, угол свободен",(6,20))):
        def f(v):
            t=np.mean(v[:3]); return np.r_[res(sg,v).ravel()/9.0,(v[:3]-t)/sb[0],(v[3]-20.5)/sb[1]]
        s=least_squares(f,[18,18,18,20.5],loss="soft_l1"); r=res(sg,s.x)
        print("  %-42s dx %.1f dz %.1f dy %.1f угол %.2f | ср.кв. %.1f пкс, макс %.0f"%(nm,*s.x,np.sqrt((r**2).sum(1).mean()),np.abs(r).max()))
        dx,dz,dy,ya=s.x; ss,c=np.sin(np.radians(ya)),np.cos(np.radians(ya))
        if sg>0: print("     край плиты у башни (|x|,z):",[tuple(np.round((ORG[1][0]+dx+ss*u+c*w,ORG[1][1]+dz+c*u-ss*w))) for u,w in ((-212,-4.5),(-226,2),(-262,10),(-303,24),(-331,48))])
