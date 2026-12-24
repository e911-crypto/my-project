import sys,os; sys.path.insert(0,os.environ["R"]+"/tx/mnt")
from reg3 import *
# задняя опора рамы и двигателя на одном листе: раздельный подбор на видах F (рама+ДВС) при одном масштабе .905 с наклоном модели; прямой ответ — сдвиг ДВС относительно рамы
D=sheet("F"); F=edges("m328L_f.png"); G=edges("m328L_e.png"); k=.905
def run(E,b,c0,rng=22,cap=3.0):
    h,z=pts(E,-3000,1,b,16000); u=114+k*(h+4980); v=2066-k*(z-970); s,du,dv=fit(D,u,v,c0=c0,rng=rng,cap=cap); return s,du/k,-dv/k
fr=[run(F,b,(30,124)) for b in ((-4900,-4200,1700,3200),(-3150,-2450,2150,2350),(-4700,-3900,1300,1750),(-3150,-2300,1500,2900))]
en=[run(G,b,(26,112)) for b in ((-3850,-3600,1600,2300),(-3600,-3150,1650,2100),(-3400,-3000,2050,2500),(-3850,-3000,1700,2600))]
for n,q in (("рама",fr),("ДВС",en)): print(n,[tuple(round(float(x),1) for x in t) for t in q])
a=np.median(np.array(fr)[:,1:],0); b=np.median(np.array(en)[:,1:],0); print("ДВС относительно рамы (лист − модель): назад %+.1f, вверх %+.1f"%tuple(b-a))
