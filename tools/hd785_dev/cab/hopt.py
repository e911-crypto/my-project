import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import sys,random; pass
import bpy, hd785_cabin_floor as F, hd785_ext_lib as X, hd785_cabin_base as B
nop=lambda *a,**k:None
class K:
    fig=""; out=[]
    def __call__(s,*a,**k): return {}
    def screw(s,*a,**k): return {}
for n in "thr tb hx skin ring sig pl".split(): setattr(F,n,nop)
class XX:
    def __getattr__(s,n): return getattr(X,n)
x=XX()
for n in "plate rev boxv tube bent".split(): setattr(x,n,nop)
F.X=x
class BB:
    def __getattr__(s,n): return getattr(B,n)
b=BB(); b.cut=nop; b.loft=nop; F.B=b
def run(): F.HOSES.clear(); F.brakes(K()); return {h[0]:h for h in F.HOSES}
def score():
    h=run(); return min(v[3]/v[4] for v in h.values()),h

def opt(qs,ids,N=1500):
    f=lambda: min(v[3]/v[4] for k,v in run().items() if k in ids)
    best=f(); cur=dict(F.TR); print(ids,"старт",round(best,2))
    for i in range(N):
        t=dict(cur); g=1-i/N+0.08
        for q in qs:
            if random.random()<.6:
                c=t[q]
                if q[0]=="p": t[q]=tuple(max(-.030,min(.030,a+random.gauss(0,.008*g))) for a in c)
                elif q=="C7": t[q]=(c[0]+random.gauss(0,.012*g),c[1]+random.gauss(0,.02*g),c[2]+random.gauss(0,6*g))
                else: t[q]=min(100,max(20,c+random.gauss(0,6*g)))
        F.TR=t; v=f()
        if v>best: best,cur=v,t
    F.TR=cur; print("итог",round(best,2))
random.seed(1); opt(["A1","A2","pA1","pA2"],("02765-00613","02765-00614")); opt(["B1","B2","pB1","pB2"],("561-43-83921",)); opt(["B1","B2","pB1","pB2","C7"],("561-43-83921","561-43-83960"))
opt(["pM1","pM2","pM3"],("02765-00516","02765-00517","561-43-8A640","02767-00618"));print({k:(round(v,1) if not isinstance(v,tuple) else tuple(round(q,3) for q in v)) for k,v in F.TR.items()})
for v in run().values(): print(v)
