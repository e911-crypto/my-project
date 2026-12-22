import numpy as np, sys
from PIL import Image, ImageDraw
D=np.load('eng.npz'); names=sorted({k[:-2] for k in D.files})
sel=[n for n in names if n.split('@')[0] in ('damper','crank_pulley','fan_pulley13','thermo_housing','thermo_case','frontcover','intake_manifold','pan','fan_spider','head_cover','front_support','cylinder_block','fan_bracket1')]
print(len(names),[n for n in names if 'ousing' in n and 'turbo' not in n][:20])
dy=float(sys.argv[1]) if len(sys.argv)>1 else 0
A=np.radians(5.07); C,S=np.cos(A),np.sin(A); Y0,Z0=1.829+dy,3.104
def mc(v): return Z0-v[:,0]*C-v[:,2]*S, Y0-v[:,0]*S+v[:,2]*C
im=Image.open('c26z.png').convert('RGB'); d=ImageDraw.Draw(im)
col={'damper':'red','crank_pulley':'red','fan_pulley13':'blue','thermo_housing':'green','thermo_case':'green','frontcover':'magenta','intake_manifold':'orange','pan':'cyan','fan_spider':'blue','front_support':'purple','fan_bracket1':'brown','head_cover':'yellow'}
def hull(P):
    P=sorted(set(map(tuple,P.round(2)))); 
    def half(Q):
        r=[]
        for p in Q:
            while len(r)>1 and (r[-1][0]-r[-2][0])*(p[1]-r[-2][1])-(r[-1][1]-r[-2][1])*(p[0]-r[-2][0])<=0: r.pop()
            r.append(p)
        return r
    return half(P)[:-1]+half(P[::-1])[:-1]
for n in sel:
    t=n.split('@')[0]
    if t=='cylinder_block' or (t=='intake_manifold' and '4210' in n and False): continue
    v=D[n+'|v']; 
    if t=='head_cover' and v[:,1].mean()>0: continue
    z,y=mc(v); P=np.c_[(3585-(z+2.01)*389.1-1090)*3,(2540-(y-2.37)*389.1-2392)*3]; h=hull(P)
    d.line(h+[h[0]],fill=col[t],width=3)
im.save('o26_%s.png'%(sys.argv[1] if len(sys.argv)>1 else '0'))
