import bpy, numpy as np, math, hd785_tx_case as C, hd785_tx_out as O, hd785_eng_lib as L
H=[h for h in O.mill_case()+O.case_holes() if len(h)==4 and h[2]<60]
S=[]
for h in H:
    a=np.array(h[1],float); x,y,_=L.frame(a); x,y=np.array(x),np.array(y); T=np.arange(1.5,h[3]+0.01,0.5); c=[]
    for k in np.linspace(0,2*np.pi,16,endpoint=False):
        f=C.case_field(np.array(h[0],float)+T[:,None]*a+(h[2]+0.3)*(math.cos(k)*x+math.sin(k)*y))<0; i=np.argmax(f) if f.any() else 0
        c.append(int((~f[i:]).sum()*0.5) if f.any() else -1)
    c=np.array(c)
    if (c>0).any() and not (c>0).all(): print("частичный выход",np.round(h[0],1),"r %.2f L %.0f"%(h[2],h[3]),c.tolist())
    S.append((np.array(h[0],float),a,h[2],h[3]))
for i in range(len(S)):
    for j in range(i):
        A,B=(q[0]+np.linspace(0,q[3],60)[:,None]*q[1] for q in (S[i],S[j])); d=np.linalg.norm(A[:,None]-B[None],axis=2).min()-S[i][2]-S[j][2]
        if d<3 and np.linalg.norm(S[i][0]-S[j][0])>8: print("зазор между отверстиями %.1f"%d,np.round(S[i][0],1),np.round(S[j][0],1))
