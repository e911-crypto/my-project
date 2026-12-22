import sys;sys.path.insert(0,'/home/user/my-project/tools/blender');sys.path.insert(0,'/tmp/claude-0/s/704453742176/scratchpad/eng3/')
import _guard;_guard.cap(1200)
import bpy, numpy as np, hd785_eng_injection as H
from hd785_eng_lib import fillet
def dens(P):
    o=[]
    for a,b in zip(P[:-1],P[1:]):
        n=max(1,int(np.linalg.norm(b-a)/1.5)); o+=[a+(b-a)*i/n for i in range(n)]
    return np.array(o+[P[-1]])
for s in (1,-1):
    L=[];nm=[]
    for j in range(6):
        p,_,_,_=H.tube_path(s,j); R=[10.]+[16.]*(len(p)-3); R[-1]=11.; L.append((dens(fillet(p,R)),3.175));nm.append('ф%d'%(j+1))
    for q in (0,1):
        P,ax,R=H.supply_line(s,q)[:3] if len(H.supply_line(s,q))>2 else (*H.supply_line(s,q),[9.0,14.0,18.0,16.0,14.0,14.0] if s<0 else 16.0); L.append((dens(fillet(P,R)),4.0)); nm.append('п%d'%(q+1)); print(s,'питание',q+1,'длина %.0f'%sum(np.linalg.norm(a-b) for a,b in zip(L[-1][0][1:],L[-1][0][:-1])))
    for a in range(8):
        for b in range(a+1,8):
            D=np.linalg.norm(L[a][0][:,None]-L[b][0][None],axis=2); k=np.unravel_index(D.argmin(),D.shape); g=D.min()-L[a][1]-L[b][1]
            if g<6: print(s,nm[a],nm[b],'зазор %.1f'%g,np.round(L[a][0][k[0]],0))
