import numpy as np, itertools
P=dict(a=(521,243),b=(543.5,266),c=(579,281),d=(634,279),e=(622,246),f=(591,197),g=(655,214.5),h=(686,183.5),i=(684,149),j=(710,153),k=(771,132),l=(750.5,174.5),m=(796.5,147.5))
B={'B1':(605,687),'B2':(556,870),'B3':(1050,661),'B4':(890,1000),'B5':(1150,937),'B6':(760,1198),'B7':(1397,870),'B8':(1567,692),'B9':(1622,787),'B10':(1911,654),'B11':(1911,862),'B12':(1636,1014),'B13':(1911,1014),
 'c1':(575,640),'c2':(626,932),'c3':(544,1089),'c4':(1184,845),'c5':(1217,1093),'c6':(1378,819),'c7':(1910,597),'c8':(1796,1014),'q1':(605,990),'q2':(583,1050)}
S=2.28; uv=lambda p:(378.5+(p[0]-1233.4)/S,(p[1]-848)/S)
Bn=list(B); X=np.array([uv(B[k]) for k in Bn]); Pn=list(P); Y=np.array([P[k] for k in Pn],float)
best=(0,)
n=len(Bn)
idx=[Pn.index(q) for q in ('a','f','m')]
for t in itertools.permutations(range(n),3):
    A=np.c_[X[list(t)],np.ones(3)]
    if abs(np.linalg.det(A))<5e3: continue
    M=np.linalg.solve(A,Y[idx])
    if not (M[0,0]>0 and M[0,1]<0 and M[1,1]>0 and M[1,0]>0): continue
    Q=np.c_[X,np.ones(n)]@M; D=np.linalg.norm(Q[:,None]-Y[None],axis=2); c=(D.min(0)<5).sum(); s=np.minimum(D.min(0),5).sum()
    if (c,-s)>best[:2] if len(best)>1 else True: best=(c,-s,M,D)
c,s,M,D=best
for _ in range(5):
    pr=[(j,D[:,j].argmin()) for j in range(len(Pn)) if D[:,j].min()<6]
    M=np.linalg.lstsq(np.c_[X[[i for j,i in pr]],np.ones(len(pr))],Y[[j for j,i in pr]],rcond=None)[0]; D=np.linalg.norm((np.c_[X,np.ones(n)]@M)[:,None]-Y[None],axis=2)
print(c,s,M)
for j in range(len(Pn)): i=D[:,j].argmin(); print(Pn[j],Bn[i],round(D[i,j],1),X[i].round(1))
inv=lambda p: np.linalg.solve(M[:2].T,np.array(p)-M[2])
E={'e1 520,238 bump':(508,238),'p1 ring':(546.5,252.5),'p2':(542.5,238),'p3':(576.5,229),'p4':(579.5,242),'p5 big':(605,207.5),'p6':(607.5,224),'p7':(637,213),'p8 big':(640,228),'small s':(618.5,273.5),'q1':(664.5,192),'q2 ring':(703.5,170.5),'q3':(686,159.5),'q4':(724,181),'q5':(720.5,140),'q6 ring':(741.5,148.5),'q7':(729.5,121),'q8 ring':(750.5,130.5),'q9 ring':(772.5,143.5),'q10':(764.5,158),
 'cnr front':(504,243),'cnr f2':(521,272.5),'cnr3':(533,266),'cnr4 ':(578,284.5),'cnr5':(638,282),'cnr6':(627,258),'cnr rear L':(812,149),'cnr rear R':(734,105),'left notch':(580,197),'597,250 dash':(599,252)}
for k,p in E.items(): u,w=inv(p); print(k,'u %.0f w %.0f -> px %.0f %.0f'%(u,w,1233.4+(u-378.5)*S,848+w*S))
