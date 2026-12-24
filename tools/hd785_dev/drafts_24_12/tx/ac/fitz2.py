import os,io,contextlib,numpy as np
from scipy.optimize import least_squares
R=os.environ["R"]; g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open(R+"/tx/ac/fity.py").read(),g)
res,ORG,P=g["res"],g["ORG"],g["P"]; A=21.3; s,c=np.sin(np.radians(A)),np.cos(np.radians(A))
# систематический сдвиг привязки каждого вида (по лапам) — неизвестный ±8 пкс, сдвиг t общий для бортов
def f(v):
    r=[]
    for k,sg in enumerate((-1,1)): r+=list(((res(sg,(v[0],v[0],v[0],A))-v[1+2*k:3+2*k])/9.0).ravel())
    return np.r_[r,v[1:]/8.0]
S_=least_squares(f,[18,0,0,0,0],loss="soft_l1"); J=S_.jac; C=np.linalg.inv(J.T@J); print("t общий %.1f ± %.1f мм; сдвиги видов"%(S_.x[0],np.sqrt(C[0,0])),S_.x[1:].round(1))
for sg in (-1,1):
    r=res(sg,(S_.x[0],)*3+(A,)); print(P[sg][0],"ср.кв. %.1f, макс %.0f пкс"%(np.sqrt((r**2).sum(1).mean()),abs(r).max()))
for t in (18,22,26,30):
    print("t",t,"край у башни |x|:",[int(round(ORG[1][0]+t+s*u+c*w)) for u,w in ((-212,-4.5),(-226,2),(-262,10),(-303,24),(-331,48))],"z",[int(round(ORG[1][1]+t+c*u-s*w)) for u,w in ((-212,-4.5),(-226,2),(-262,10),(-303,24),(-331,48))])
